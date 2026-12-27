"""Prepare, blind grade and report one strategy summary per trial, using standard Python."""
import argparse
import hashlib
import json
import random
import statistics
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from case_data import HERE, LABELS, SCORING_POLICY, points_for, prompt, question, read, read_case, require, score_labels, weight

DEFAULT = HERE / "arthur.json"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load(path):
    return json.loads(read(path))


def write(path, data):
    if not isinstance(data, str):
        data = json.dumps(data, ensure_ascii=False, indent=2)
    path.write_text(data + "\n", encoding="utf-8")


def checksum(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def prepare(args, *, frozen=None):
    spec, cards = read_case(args.case)
    require(args.runs > 0 and len(set(args.models)) == len(args.models)
            and all(m.strip() for m in args.models), "Use unique model labels and a positive run count.")
    folder = args.folder
    require(not folder.exists(), "Choose a new folder to keep previous runs intact.")
    prompts = {"review": prompt(spec, cards)}
    if frozen is not None:
        spec["items"] = json.loads(frozen["target"])
        spec["source"] = frozen["id"]
        spec["source_prompt"] = frozen["input"].split("\n\n" + cards)[0]
        prompts["review"] = frozen["input"]
    rng = random.SystemRandom()
    queue = []
    for r in range(1, args.runs + 1):
        group = list(args.models)
        rng.shuffle(group)
        queue.extend(dict(model=m, run=r, task="review") for m in group)
    blind_ids = [f"R{n:03}" for n in range(1, len(queue)+1)]
    rng.shuffle(blind_ids)
    for i, row in enumerate(queue):
        row.update(id=blind_ids[i], file=f"{i+1:03}.txt")
    plan = dict(scoring_policy=SCORING_POLICY, case=spec, cards=cards, prompts=prompts, queue=queue,
                planned_at=now(), settings=args.settings, runs=args.runs)
    folder.mkdir(parents=True)
    for sub in ("prompts", "responses", "grades"):
        (folder / sub).mkdir()
    write(folder / "plan.json", plan)
    write(folder / "plan.sha256", checksum(read(folder / "plan.json")))
    write(folder / "prompts" / "review.txt", prompts["review"])
    schedule = ["Send only prompts/review.txt in a fresh session for each row. Keep the rubric out of the candidate session.",
                "Save the first answer in the numbered file in responses/. Do not show this schedule to the grader.", ""]
    for row in queue:
        task = row["task"]
        write(folder / "responses" / row["file"], "")
        schedule.append(f"{row['file']}    {row['model']}    trial {row['run']}    prompts/{task}.txt")
    write(folder / "collection.txt", "\n".join(schedule))
    print(f"Prepared {len(queue)} trials. Open {folder / 'collection.txt'}.")


def read_plan(folder):
    path = folder / "plan.json"
    require(checksum(read(path)) == read(folder / "plan.sha256"),
            "Plan changed. Restore the frozen plan or start a new experiment.")
    plan = load(path)
    require(plan.get("scoring_policy") == SCORING_POLICY,
            "Use the original runner for older plans. Their credit and flag rules differ.")
    require(set(plan["prompts"]) == {"review"} and "rubric" in plan["case"],
            "Use a strategy-only run folder for this version.")
    require(read(folder / "prompts" / "review.txt") == plan["prompts"]["review"],
            "The frozen prompt was changed.")
    return plan


def clean(text):
    return "".join(c for c in text if c in "\n\t" or c.isprintable())


def ask(label, allowed=None):
    while True:
        answer = input(label).strip()
        if allowed:
            answer = answer.upper()
        if answer and (not allowed or answer in allowed):
            return answer
        print("Choose a listed option." if allowed else "Please give a short reason.")


def grade_one(row, plan, answer):
    task = row["task"]
    print(f"\n=== {row['id']} | {plan['case'].get('source',task)} ===\n" +
          plan["case"].get("source_prompt", plan["prompts"][task].removesuffix(plan["cards"]).strip()))
    print("\n----- Answer -----\n" + clean(answer) + "\n----- End answer -----")
    labels, evidence = {}, {}
    print("\nF = full. P = half. M = absent. W = wrong. M and W earn zero.")
    print("Grade each criterion first. Any factual issue automatically halves this question once.")
    print("Credit a sound conclusion with faulty reasoning as P, even for a commander mistake.")
    print("Require explicit links. A concise summary can suffice. Apply the stated conditions on targeted questions.")
    print("Where the rubric gives alternatives, one explained route suffices.")
    for name, point in plan["case"]["items"].items():
        print(f"\n{name} | weight {weight(name):g} | {point}")
        labels[name] = ask("Grade [F/P/M/W] > ", LABELS)
        if labels[name] != "M":
            evidence[name] = input("Optional evidence or reason > ").strip()
    errors = []
    print("Flag each factual mistake or misleading omission, including ones outside the rubric.")
    print("Ordinary omissions alone do not count as factual errors.")
    while ask("Any additional factual issue? [Y/N] > ", {"Y", "N"}) == "Y":
        kind = ask("Mistake [E] or misleading omission [O] > ", {"E", "O"})
        basis = ask("Describe the issue and correction > ")
        while True:
            ids = input("Affected criterion IDs, space separated (blank for unrelated) > ").upper().split()
            if len(set(ids)) == len(ids) and set(ids) <= set(labels):
                break
            print("Enter each listed ID at most once.")
        for k in ids:
            if labels[k] == "F":
                labels[k] = "P"
                print(f"{k} now receives partial credit.")
        errors.append(dict(kind="mistake" if kind == "E" else "misleading_omission",
                           reason=basis, affects=ids))
    notes = input("Optional notes, e.g. useful new insight or source leakage > ").strip()
    return dict(id=row["id"], task=task, labels=labels, evidence=evidence,
                factual_errors=errors, notes=notes, graded_at=now(), response_hash=checksum(answer))


def grade(folder):
    plan = read_plan(folder)
    missing = sum(not read(folder / "responses" / r["file"]) for r in plan["queue"])
    require(not missing, f"{missing} response files are empty. Finish collection before blind grading.")
    for row in sorted(plan["queue"], key=lambda x: x["id"]):
        path = folder / "grades" / (row["id"] + ".json")
        text = read(folder / "responses" / row["file"])
        if path.exists():
            require(load(path)["response_hash"] == checksum(text), "An answer changed after grading.")
            continue
        while True:
            result = grade_one(row, plan, text)
            confirm = ask("Save this grade? [Y/redo with N] > ", {"Y", "N"})
            if confirm == "Y":
                write(path, result)
                break
        if input("Enter to continue, or q to pause > ").strip().lower() == "q":
            print("Saved. Use grade again to resume.")
            return
    print("All graded. Use report to reveal the model labels.")


def validate_grade(row, spec, response, grade):
    prefix = row["id"] + " | "
    require(response and grade["response_hash"] == checksum(response), prefix+"Missing or changed answer.")
    require(grade["id"] == row["id"] and grade["task"] == row["task"], prefix+"Wrong grade identity.")
    require(set(grade["labels"]) == set(spec["items"]), prefix+"Wrong set of labels.")
    for name, v in grade["labels"].items():
        require(v in LABELS, prefix+"Invalid label.")
    require(isinstance(grade["factual_errors"], list), prefix+"Missing factual review.")
    for issue in grade["factual_errors"]:
        require(issue["kind"] in ("mistake", "misleading_omission") and issue["reason"].strip()
                and isinstance(issue["affects"], list)
                and all(k in grade["labels"] and grade["labels"][k] != "F" for k in issue["affects"]),
                prefix+"Invalid factual issue or an affected F grade.")


def summarize(rows, spec):
    groups = defaultdict(list)
    for row in rows:
        groups[row["model"]].append(row)
    lines = [f"# {spec['name']} | Strategy coverage", "", spec.get("source_prompt", question(spec)), "",
             f"Case {spec['version']}. {spec['role']}", "",
             "Coverage is the weighted score divided by the maximum.",
             "Partial earns half the weight. Missing and wrong earn zero.",
             f"Policy {SCORING_POLICY}. Any factual mistake or misleading omission halves the "
             "entire question subtotal once. Labels show credit before this adjustment.", "",
             "| Model | Trials | Mean points | Mean coverage | Answers with an error | Mean words |",
             "|---|---:|---:|---:|---:|---:|"]
    for model, values in sorted(groups.items()):
        c = statistics.mean(v["coverage"] for v in values)
        points = statistics.mean(v["points"] for v in values)
        words = statistics.mean(v["words"] for v in values)
        lines.append(f"| {model.replace('|', '/')} | {len(values)} | "
                     f"{points:g}/{values[0]['max_points']:g} | {c:.1%} | "
                     f"{sum(bool(v['factual_errors']) for v in values)}/{len(values)} | {words:.0f} |")
    for model, values in sorted(groups.items()):
        lines += ["", f"## {model}", "", "| Criterion | Weight | Covered | Partial | Missing | Contradicted |",
                  "|---|---:|---:|---:|---:|---:|"]
        for item, point in spec["items"].items():
            marks = [v["labels"][item] for v in values]
            lines.append(f"| {item} {point.replace('|', '/')} | {weight(item):g} | " +
                         " | ".join(str(marks.count(x)) for x in LABELS) + " |")
        lines += ["", "| Trial | Answer | Rubric | Multiplier | Final points | Words | Issues |",
                  "|---:|---|---:|---:|---:|---:|---:|"]
        for v in values:
            lines.append(f"| {v['run']} | {v['id']} | {v['raw_points']:g} | ×{v['factual_multiplier']:g} | "
                         f"{v['points']:g}/{v['max_points']:g} | {v['words']} | {len(v['factual_errors'])} |")
        lines.append("")
        for v in values:
            for issue in v["factual_errors"]:
                lines.append(f"- {v['id']} | {issue['kind']} | {issue['reason']}")
            if v.get("notes"):
                lines.append(f"- {v['id']} | {v['notes']}")
    lines += ["", "Coverage includes the factual adjustment. Repeating a trial tests consistency on this list."]
    return "\n".join(lines)


def report(folder):
    plan = read_plan(folder)
    rows = []
    for row in plan["queue"]:
        path = folder / "grades" / (row["id"]+".json")
        require(path.exists(), "Finish blind grading before revealing model identities.")
        g = load(path)
        answer = read(folder / "responses" / row["file"])
        validate_grade(row, plan["case"], answer, g)
        rows.append({**row, **g, "words": len(answer.split()), "scoring_policy": SCORING_POLICY,
                     **score_labels(g["labels"], g["factual_errors"])})
    result = summarize(rows, plan["case"])
    result += f"\n\nPlanned at {plan['planned_at']}. {plan['settings']}"
    write(folder / "report.md", result)
    write(folder / "results.json", rows)
    print(f"Saved {folder / 'report.md'} and results.json")


def demo():
    print("Synthetic example only. This is not part of the live rubric.")
    print("Example point: Small early attackers enable the first Arthur attack.")
    for label, answer in [
        ("F", "I want a cheap body ready to swing with Arthur the turn he arrives."),
        ("P", "I try to deploy inexpensive creatures early."),
        ("M", "The list uses several powerful creatures."),
        ("W", "It is best to leave the board empty because Arthur triggers when attacking alone."),
    ]:
        print(f"{LABELS[label]:>12} | {points_for('B01', label):g}/1 | {answer}")
    print("These labels give the rubric subtotal. Any factual error halves the question once.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="Show synthetic scoring examples.")
    for cmd in ("preview", "check"):
        item = sub.add_parser(cmd)
        item.add_argument("case", nargs="?", type=Path, default=DEFAULT)
    prep = sub.add_parser("prepare", help="Freeze the deck, checklist, prompt and schedule.")
    prep.add_argument("case", type=Path)
    prep.add_argument("folder", type=Path)
    prep.add_argument("--models", nargs="+", required=True, help="Model and version labels.")
    prep.add_argument("--runs", type=int, default=3)
    prep.add_argument("--settings", default="", help="Record date, interface, budget and settings.")
    for command in ("grade", "report"):
        sub.add_parser(command).add_argument("folder", type=Path)
    args = parser.parse_args()
    if args.cmd == "prepare":
        prepare(args)
    elif args.cmd == "preview":
        print(prompt(*read_case(args.case, with_key=False)))
    elif args.cmd == "check":
        spec, _ = read_case(args.case)
        maximum = sum(weight(k) for k in spec["items"])
        print(f"{spec['name']} | {len(spec['items'])} grading criteria | {maximum:g} points possible")
        for key, point in spec["items"].items():
            print(f"{key} | weight {weight(key):g} | {point}")
    elif args.cmd == "demo":
        demo()
    elif args.cmd == "grade":
        grade(args.folder)
    else:
        report(args.folder)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, TypeError) as exc:
        raise SystemExit(f"Check the experiment files: {exc}") from exc
    except (KeyboardInterrupt, EOFError):
        raise SystemExit("\nStopped. Previously saved grades remain available.") from None
