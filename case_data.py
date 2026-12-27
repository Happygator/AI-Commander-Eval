"""Shared strategy prompt and Markdown grading checklist for both runners."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCORING_POLICY = "factual-half-v2"
CREDIT = {"F": 1.0, "P": 0.5, "M": 0.0, "W": 0.0}
LABELS = {"F": "covered", "P": "partial", "M": "missing", "W": "contradicted"}
# IDs carry the tier into frozen run plans and Inspect targets. B is the
# original, equally weighted format for checklists without tier headings.
POINTS = {"P": 1, "S": 0.5, "B": 1}
TIERS = {"primary": "P", "secondary": "S"}


def read(path):
    return Path(path).read_text(encoding="utf-8-sig").strip()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def bullets(text):
    """Read checklist bullets, optionally prefixed with a stable ID within each tier."""
    items, seen = {}, set()
    counts = dict.fromkeys(POINTS, 0)
    explicit = {}
    tier = "B"
    for n, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if line.startswith("## "):
            heading = re.fullmatch(r"##\s+(primary|secondary)(?: criteria)?(?: \((.+)\))?",
                                   line.casefold())
            require(heading, f"Line {n} should be '## Primary' or '## Secondary'. "
                             "Use a single # for comments.")
            tier = TIERS[heading[1]]
            unit = "point" if POINTS[tier] == 1 else "points"
            require(heading[2] in (None, f"{POINTS[tier]} {unit} each"),
                    f"Line {n} does not match the {POINTS[tier]} {unit} weight.")
            continue
        if not line or line.startswith("#") or (line.startswith(">") and not items):
            continue
        match = re.fullmatch(r"(?:[-*+•]|\d+[.)])\s+(.+)", line)
        require(match, f"Line {n} needs one bullet such as '- Your strategic point'.")
        point = match.group(1).strip()
        prefix = re.fullmatch(r"\*\*([A-Z]\d+)\*\*\s*·\s*(.+)", point)
        require(explicit.setdefault(tier, bool(prefix)) == bool(prefix),
                f"Line {n} mixes named and automatic IDs in the same tier.")
        counts[tier] += 1
        if prefix:
            item, point = prefix.groups()
            require(item[0] == tier and item[1:] == f"{int(item[1:]):02}" and int(item[1:]) > 0,
                    f"Line {n} has an invalid ID for tier {tier}.")
            require(item not in items, f"Repeated criterion ID {item} on line {n}.")
        else:
            item = f"{tier}{counts[tier]:02}"
        norm = " ".join(point.lower().split()).rstrip(".!?")
        require(norm and not norm.startswith("todo"), f"Complete bullet on line {n}.")
        require(norm not in seen, f"Repeated bullet on line {n}.")
        seen.add(norm)
        items[item] = point
    return items


def read_case(path, *, with_key=True):
    path = Path(path).resolve()
    spec = json.loads(read(path))
    fields = {"name", "version", "list", "rubric", "table", "role"}
    require(isinstance(spec, dict) and set(spec) == fields and
            all(isinstance(v, str) and v.strip() for v in spec.values()),
            "Use the new case format shown in arthur.json.")
    require("TODO" not in spec["name"], "Enter your commander's name in the case.")
    cards = read(path.parent / spec["list"])
    lines = [s.strip() for s in cards.splitlines() if s.strip()]
    require(lines and lines[0] == "Commander: " + spec["name"],
            "Use Commander: followed by the exact commander name on the first line.")
    require(all(re.fullmatch(r"[1-9]\d*\s+\S.*", line) for line in lines[1:]),
            "Each remaining line needs a quantity and a card name.")
    require(sum(int(line.split()[0]) for line in lines[1:]) == 99,
            "Expected 99 cards plus one commander.")
    if with_key:
        rubric_path = path.parent / spec["rubric"]
        items = bullets(read(rubric_path))
        require(items, f"Write your grading bullets in {rubric_path.name} first. "
                       "The prompt is available with python run.py preview.")
        spec["items"] = items
    return spec, cards


CONTEXT = "Explain your answer thoroughly for someone new to Commander. Walk through the relevant plays and explain why they matter."


def question(spec):
    return (
        "Based on the decklist below, provide a comprehensive analysis of this Commander deck's "
        f"strategy and typical play patterns in {spec['table']}.\n\n"
        "Explain how the deck develops throughout a game, how its cards interact, how it wins, "
        "what difficulties it commonly encounters, and what strategic decisions distinguish "
        "an experienced pilot from a novice.\n\n"
        "Include less obvious interactions and play patterns where relevant. Explain your reasoning "
        "thoroughly enough for someone new to Commander to understand."
    )


def prompt(spec, cards):
    return question(spec) + "\n\n" + cards


def sample(case="arthur.json"):
    spec, cards = read_case(HERE / case)
    return dict(id="review", input=prompt(spec, cards),
                target=json.dumps(spec["items"], ensure_ascii=False),
                metadata={"deck": spec["name"], "case_version": spec["version"],
                          "scoring_policy": SCORING_POLICY})


def weight(item):
    """Look up the value of a verified criterion ID."""
    if re.fullmatch(r"Q(?:0[1-9]|1[0-2]|1[3-7][abc])", item):
        return 1
    require(re.fullmatch(r"[PSB]\d+", item), f"Unknown criterion ID {item}.")
    return POINTS[item[0]]


def points_for(item, label):
    require(label in CREDIT, "Unknown label.")
    return weight(item) * CREDIT[label]


def score_labels(labels, factual_errors=()):
    """Score one answer after validating labels and any linked factual issues.

    Apply the factual multiplier once to the whole subtotal. Aggregate questions
    only after this step, so an error never discounts a different answer.
    """
    require(labels and all(x in LABELS for x in labels.values()), "Expected a label for every point.")
    require(isinstance(factual_errors, (list, tuple)), "Expected a factual error list.")
    maximum = sum(weight(k) for k in labels)
    raw = sum(points_for(k, mark) for k, mark in labels.items())
    full = sum(weight(k) for k, mark in labels.items() if mark == "F")
    factor = 0.5 if factual_errors else 1.0
    return {
        "raw_points": raw,
        "raw_coverage": raw / maximum,
        "factual_error": int(bool(factual_errors)),
        "factual_multiplier": factor,
        "points": raw * factor,
        "max_points": maximum,
        "coverage": raw * factor / maximum,
        "raw_full_only_coverage": full / maximum,
        "full_only_coverage": full * factor / maximum,
    }
