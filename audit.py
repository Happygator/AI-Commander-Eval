"""Copy a balanced set of Inspect responses into the original blind human grader."""
from argparse import ArgumentParser, Namespace
from pathlib import Path
import json

import run
from case_data import HERE, SCORING_POLICY, sample, points_for, score_labels
from rubric import parse
from suite import ARTHUR, build_samples
from question_bank import IDS


def collect(logs, folder, case, question="Q00"):
    case = (HERE / case).resolve()
    ref = sample(case)
    suite = case == ARTHUR
    mode = None
    budget = None
    comparison = None
    rows = {}
    for log in logs:
        run.require(log.status == "success" and log.samples, "Use successful logs with saved samples.")
        if suite:
            current = log.samples[0].metadata.get("mode")
            run.require(current and mode in (None, current), "Use one access mode per audit folder.")
            if mode is None:
                mode = current
                budget = log.samples[0].metadata.get("research_rounds")
                comparison = log.samples[0].metadata.get("comparison")
                ref = next(r for r in build_samples(mode) if r["id"] == question)
            run.require(any(s.id == question for s in log.samples), f"This log does not contain {question}.")
        for s in log.samples:
            run.require(s.metadata.get("scoring_policy") == SCORING_POLICY,
                        "Use the matching historical runner for logs with another scoring policy.")
            if suite:
                run.require(s.metadata.get("comparison") == comparison,
                            "Use matching trial and generation settings for the audit.")
                run.require(s.id in IDS and s.metadata.get("mode") == mode and
                            s.metadata.get("research_rounds") == budget and
                            s.metadata.get("references") == ref["metadata"]["references"] and
                            s.metadata.get("case_version") == ref["metadata"]["case_version"],
                            "Unknown prompt or mixed reference versions.")
                if s.id != question:
                    continue
            run.require(s.id == ref["id"] and s.input == ref["input"] and s.target == ref["target"],
                        "A prompt or answer key does not match this case. Check the log directory.")
            key = (str(log.eval.model), "review", s.epoch)
            run.require(key not in rows, "Duplicate model/question/epoch. Use a fresh log directory.")
            run.require(not getattr(s, "error", None) and not s.metadata.get("candidate_issue")
                        and s.output.completion.strip(), "Failed, incomplete or empty response. Inspect the original log.")
            score = (s.scores or {}).get("deck_rubric")
            metadata = score.metadata if score else None
            verdict = None
            if metadata and "items" in metadata:
                strategy = {k: v for k, v in metadata.items() if k not in ("card_audit", "grader", "grader_output_tokens")}
                verdict = parse(json.dumps(strategy), s.output.completion, ref["target"])
            rows[key] = (s.output.completion, verdict, str(log.eval.eval_id))
    run.require(rows, "No samples in this log directory.")
    models = sorted({k[0] for k in rows})
    epochs = max(k[2] for k in rows)
    run.require(epochs >= 1 and set(rows) == {(m,"review",e) for m in models for e in range(1,epochs+1)},
                "Each model needs the same numbered trials starting at 1.")
    details = f"Prompt {question} in {mode}." if suite else "Single summary."
    run.prepare(Namespace(case=case, folder=folder, models=models, runs=epochs,
                          settings="Imported from Inspect logs. " + details), frozen=ref)
    plan = run.read_plan(folder)
    grades = {}
    for row in plan["queue"]:
        answer, verdict, eval_id = rows[row["model"], row["task"], row["run"]]
        run.write(folder / "responses" / row["file"], answer)
        grades[row["id"]] = {"verdict": verdict, "eval_id": eval_id, "hash": run.checksum(answer.strip())}
    run.write(folder / "judge-private.json", grades)
    print("All answers imported. Skip manual collection. Run python run.py grade", folder)


def compare(folder):
    plan = run.read_plan(folder)
    machine = run.load(folder / "judge-private.json")
    equal = total = paired = missed = human_flags = same_points = same_flags = same_totals = 0
    details = []
    for row in plan["queue"]:
        rid = row["id"]
        grade = run.load(folder / "grades" / (rid + ".json"))
        ans = run.read(folder / "responses" / row["file"])
        run.validate_grade(row, plan["case"], ans, grade)
        run.require(run.checksum(ans) == machine[rid]["hash"], "Response no longer matches the source log.")
        judge = machine[rid]["verdict"]
        if judge is None:
            details.append(f"{rid} | No valid judge grade.")
            continue
        paired += 1
        for item, label in grade["labels"].items():
            other = judge["items"][item]["label"]
            total += 1
            equal += label == other
            same_points += points_for(item, label) == points_for(item, other)
            if label != other:
                details.append(f"{rid} | {item} | human {label} | judge {other}")
        marks = {k: v["label"] for k, v in judge["items"].items()}
        human_total = score_labels(grade["labels"], grade["factual_errors"])["points"]
        judge_total = score_labels(marks, judge["factual_errors"])["points"]
        same_totals += human_total == judge_total
        if human_total != judge_total:
            details.append(f"{rid} | final points | human {human_total:g} | judge {judge_total:g}")
        human = bool(grade["factual_errors"])
        flagged = bool(judge["factual_errors"])
        human_flags += human
        missed += human and not flagged
        same_flags += human == flagged
        if human != flagged:
            details.append(f"{rid} | factual issue | human {human} | judge {flagged}")
    lines = [f"Paired answers {paired}/{len(plan['queue'])}",
             f"Final score agreements {same_totals}/{paired}" if paired else "No paired scores.",
             f"Rubric point agreements {same_points}/{total}" if total else "No paired points.",
             f"Exact item agreements {equal}/{total}" if total else "No item grades to compare.",
             f"Factual flag agreements {same_flags}/{paired}" if paired else "No paired flags.",
             f"Human-flagged answers missed by judge {missed}/{human_flags}"
             if human_flags else "No human-flagged errors among paired answers.", "", *details]
    run.write(folder / "agreement.txt", "\n".join(lines))
    print("\n".join(lines[:6]))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path, help="New folder for a blind audit, or existing one for --compare")
    p.add_argument("--case", default="arthur.json")
    p.add_argument("--question", choices=IDS, default="Q00", help="Import one Arthur question for blind grading.")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--logs", type=Path, help="Directory of Inspect .eval files for this case")
    group.add_argument("--compare", action="store_true")
    args = p.parse_args()
    if args.compare:
        compare(args.folder)
    else:
        from inspect_ai.log import read_eval_log
        collect((read_eval_log(str(f)) for f in sorted(args.logs.glob("*.eval"))),
                args.folder, args.case, args.question)
