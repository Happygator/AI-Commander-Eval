"""Summarize Inspect logs without combining modes, models, or different experiments."""
import argparse
from collections import Counter
import json
from pathlib import Path

from card_audit import annotate, lookup_history
from case_data import SCORING_POLICY, require, score_labels
from question_bank import IDS, TRACKS
from suite import MODES, summarize


def analysis(log):
    require(log.status == "success" and log.samples, "Expected a successful Arthur log with samples.")
    first = log.samples[0].metadata
    require(first.get("scoring_policy") == SCORING_POLICY,
            "Use the matching historical runner for old logs. Do not rescore old labels under a different policy.")
    mode = first["mode"]
    require(mode in MODES, "Unknown access mode.")
    comparison = first.get("comparison")
    rows, scored = {}, []
    for s in log.samples:
        require(s.id in IDS and (s.epoch, s.id) not in rows, "Unknown or duplicate Arthur sample.")
        require(all(s.metadata[k] == first[k] for k in ("mode", "references", "case_version", "scoring_policy")),
                "Mixed access conditions or versions in one log.")
        require(s.metadata.get("comparison") == comparison
                and s.metadata.get("research_rounds") == first.get("research_rounds"),
                "Mixed trial or generation settings in one log.")
        score = (s.scores or {}).get("deck_rubric")
        meta = (score.metadata or {}) if score else {}
        labels = {k: detail["label"] for k, detail in meta.get("items", {}).items()}
        result = None
        if labels:
            require(set(labels) == set(json.loads(s.target)), "Mismatched grade.")
            result = score_labels(labels, meta["factual_errors"])
            scored.append((s.id, result))
        calls = lookup_history(s.id, s.messages)
        audit = meta.get("card_audit", {"error": "No card audit available."})
        exhausted = s.metadata.get("research_limit_reached", False)
        status = getattr(score, "reason", None) or "unscored"
        if s.metadata.get("candidate_issue"):
            status = "candidate_" + s.metadata["candidate_issue"]
        rows[s.epoch, s.id] = {
            "epoch": s.epoch, "id": s.id, "strategy": result, "labels": labels,
            "status": "scored" if result else str(status),
            "candidate_output_tokens": s.metadata.get("candidate_output_tokens"),
            "grader_output_tokens": meta.get("grader_output_tokens"), "grader": meta.get("grader"),
            "calls": calls, "audit_error": audit.get("error"),
            "factual_errors": meta.get("factual_errors"),
            "research_limit_reached": exhausted,
            "claims": annotate(audit, mode, calls, exhausted=exhausted),
        }
    ordered = [rows[k] for k in sorted(rows)]
    graders = {r["grader"] for r in ordered if r["grader"]}
    require(len(graders) <= 1, "Mixed graders in one log.")
    facts = [claim for row in ordered for claim in row["claims"]]
    by_access = {}
    for f in facts:
        bucket = by_access.setdefault(f["exposure"], {"asserted_decidable": 0, "asserted_wrong": 0,
                                                      "hedged_decidable": 0, "hedged_wrong": 0, "unclear": 0})
        if f["verdict"] == "unclear":
            bucket["unclear"] += 1
        else:
            bucket[f["wording"] + "_decidable"] += 1
            bucket[f["wording"] + "_wrong"] += int(f["verdict"] == "incorrect")
    return {"model": str(log.eval.model), "mode": mode, "id": str(log.eval.eval_id),
            "case_version": first["case_version"], "scoring_policy": first["scoring_policy"], "references": first["references"],
            "research_rounds": first.get("research_rounds"), "comparison": comparison,
            "grader": next(iter(graders), None),
            "graded": len(scored), "rates": summarize(scored),
            "audited": sum(row["audit_error"] is None for row in ordered),
            "by_access": by_access, "flagged": sum(f["review_flag"] for f in facts),
            "samples": ordered}


def render(result):
    samples = result["samples"]
    lines = [f"{result['model']} | {result['mode']} | Arthur {result['case_version']} | {result['id']}",
             f"Policy {result['scoring_policy']}. Labels show rubric credit. "
             "One or more factual errors halve that question's subtotal once.",
             f"Graded {result['graded']}/{len(samples)} responses. Card audits available for "
             f"{result['audited']}/{len(samples)} responses."]
    if settings := result.get("comparison"):
        trials = settings["trials"]
        expected = {(trial, qid) for trial in range(1, trials + 1) for qid in IDS}
        graded = {(s["epoch"], s["id"]) for s in samples if s["status"] == "scored"}
        lines.append(f"Comparison | {trials} trials | {settings['reasoning_effort']} reasoning | "
                     f"{settings['max_tokens']:,} output tokens per answer and per judgment")
        if result["grader"]:
            label = " (same-model grading)" if result["model"] == result["grader"] else ""
            lines.append(f"Judge {result['grader']}{label}")
        for role in ("candidate", "grader"):
            counts = [s[role + "_output_tokens"] for s in samples if s[role + "_output_tokens"] is not None]
            lines.append(f"Reported {role} output tokens {sum(counts):,} across {len(counts)} samples.")
        if graded != expected:
            lines.append(f"Incomplete comparison. {len(expected - graded)} of {len(expected)} planned grades missing, "
                         f"{len(graded - expected)} extra. Rates below cover scored responses only.")
        for row in samples:
            if row["status"] != "scored":
                lines.append(f"  Trial {row['epoch']} {row['id']} | {row['status']}")
    lines += [f"  {label}  {value:.1%}" for label, value in result["rates"].items()]
    for epoch in sorted({s["epoch"] for s in samples}):
        rows = {s["id"]: s for s in samples if s["epoch"] == epoch}
        def mark(qid, key):
            return rows.get(qid, {}).get("labels", {}).get(key, "-")
        def points(qid):
            row = rows.get(qid, {}).get("strategy")
            return f"{row['points']:g}/{row['max_points']:g}" if row else "-"
        lines += ["", f"Trial {epoch}   Q00 {points('Q00')}   Questions present {len(rows)}/18",
                  "Criterion   Q00  Broad  Focused  Direct"]
        for criterion, ids in TRACKS.items():
            a, b, c = (mark(i, i) for i in ids)
            lines.append(f"{criterion:<12}{mark('Q00', criterion):<5}{a:<7}{b:<9}{c}")
        lines.append("  ".join(f"{q} {points(q)}" for q in IDS[13:]))
        diagnostic = [rows[q]["strategy"]["points"] for q in IDS[1:13]
                      if q in rows and rows[q]["strategy"]]
        if len(diagnostic) == 12:
            lines.append(f"Targeted questions {sum(diagnostic):g}/12")
        swaps = [r["strategy"]["points"] for k, r in rows.items() if k in IDS[13:] and r["strategy"]]
        if len(swaps) == 5:
            lines.append(f"Card swaps {sum(swaps):g}/15")
        for qid, row in rows.items():
            score = row["strategy"]
            if score and score["factual_error"]:
                lines.append(f"  {qid} factual adjustment  {score['raw_points']:g} × "
                             f"{score['factual_multiplier']:g} = {points(qid)}")
    calls = [call for row in samples for call in row["calls"]]
    lines += ["", f"Tool calls {dict(Counter(c['tool'] for c in calls))}",
              f"Card entries returned {sum(bool(c['returned_card']) for c in calls)}"]
    if result["mode"] == "restricted_research":
        lines.append(f"Reached the research limit on {sum(s['research_limit_reached'] for s in samples)} responses.")
    if result["audited"]:
        lines += ["", "Incorrect claims / claims with a definite verdict"]
        for name, b in result["by_access"].items():
            lines.append(f"  {name}    asserted {b['asserted_wrong']}/{b['asserted_decidable']}    "
                         f"hedged {b['hedged_wrong']}/{b['hedged_decidable']}    unclear {b['unclear']}")
        if result["mode"] == "restricted_research":
            lines.append(f"Flagged for review {result['flagged']} unqualified errors without a matching lookup.")
    else:
        lines.append("No validated factual audits. No card error rate can be inferred.")
    for s in samples:
        for issue in s["factual_errors"] or []:
            scope = ", ".join(issue["affects"]) or "no linked criterion"
            lines += [f"  Trial {s['epoch']} {s['id']} | {issue['kind']} | {scope}",
                      f"  {issue['quote']}", f"  {issue['reason']}"]
        for claim in s["claims"]:
            if claim["verdict"] == "incorrect":
                marker = "REVIEW " if claim["review_flag"] else ""
                lines += [f"  {marker}Trial {s['epoch']} {s['id']} | {claim['card']} | "
                          f"{claim['wording']} | {claim['exposure']}", f"  {claim['quote']}",
                          f"  {claim['reason']}", f"  Reference — {claim['reference']}"]
    return "\n".join(lines)


def main():
    from inspect_ai.log import read_eval_log
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="Arthur .eval file or directory of .eval files.")
    parser.add_argument("--json", type=Path, help="Save all checks, tool queries and factual claims privately.")
    args = parser.parse_args()
    logs = sorted(args.path.glob("*.eval")) if args.path.is_dir() else [args.path]
    require(logs, "No .eval logs in that folder.")
    results = [analysis(read_eval_log(str(path))) for path in logs]
    print("\n\n".join(render(r) for r in results))
    if args.json:
        with args.json.open("x", encoding="utf-8") as out:
            json.dump(results, out, ensure_ascii=False, indent=2)
            out.write("\n")


if __name__ == "__main__":
    main()
