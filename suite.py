"""Construct candidate inputs separately from grading targets and access metadata."""
from collections import defaultdict
from statistics import fmean

from case_data import HERE, SCORING_POLICY, read_case, require, sample
from question_bank import IDS, LEVELS, arthur_bank, names, public_questions

DEFAULT_MODE = "restricted_research"
MODES = ("closed_book", "card_text", DEFAULT_MODE)
ARTHUR = HERE / "arthur.json"
SEPARATOR = "\n\n---\n\nReference appendix · "


def build_samples(mode=DEFAULT_MODE, case="arthur.json", *, prompts_only=False):
    require(mode in MODES, f"Choose one of {', '.join(MODES)}.")
    path = (HERE / case).resolve()
    require(not prompts_only or path == ARTHUR, "Prompt-only mode is for the Arthur suite.")
    spec, cards = read_case(path, with_key=not prompts_only)
    if path == ARTHUR:
        rows = [dict(id=q.id, input=q.text, target=q.target,
                     metadata={"deck": spec["name"], "case_version": spec["version"],
                               "group": q.group, "criterion": q.criterion})
                for q in (public_questions() if prompts_only else arthur_bank())]
    else:
        # A second deck can keep using the independent one-question format.
        rows = [sample(path)]
        rows[0]["metadata"]["group"] = "baseline"
    resources = {}
    if mode != "closed_book":
        import research
        require(names(cards) == research.BASE, "Only Arthur has a card snapshot. Use mode=closed_book for another list.")
        resources["cards.json"] = research.DIGESTS["cards.json"]
        if mode == DEFAULT_MODE:
            # Fail before making a model request if the local corpus is unavailable.
            research.rules()
            research.strategy()
            resources.update(research.DIGESTS)
            research.cards()
        else:
            for row in rows:
                row["input"] += "\n\n---\n\n" + research.appendix(row["id"])
    for row in rows:
        row["metadata"].update(mode=mode, prompts_only=prompts_only, scoring_policy=SCORING_POLICY, references=resources.copy())
    return rows


def base_prompt(text):
    return text.partition(SEPARATOR)[0]


def summarize(scores):
    """Group validated per-sample scores. Never pool points across task families."""
    groups = defaultdict(list)
    for qid, score in scores:
        if qid in ("Q00", "review"):
            family = "baseline"
        elif qid in IDS[1:13]:
            family = LEVELS[(int(qid[1:])-1) % 3]
        elif qid in IDS[13:]:
            family = "swap"
            groups["swap_all_three"].append(float(score["points"] == 3))
        else:
            raise ValueError(f"Unknown prompt {qid}.")
        groups[family + "_coverage"].append(score["coverage"])
        groups["factual_error_rate"].append(score["factual_error"])
        for key in ("raw_coverage", "full_only_coverage", "raw_full_only_coverage"):
            if key in score:
                groups[family + "_" + key].append(score[key])
    return {name: fmean(values) for name, values in groups.items()}
