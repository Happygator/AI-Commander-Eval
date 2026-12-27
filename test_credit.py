"""Scoring, policy and report checks. No live model is needed."""
from contextlib import redirect_stdout
from io import StringIO
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import card_audit
import case_data
import report
import rubric
import run
from question_bank import arthur_bank
from research import CR, REFS
from suite import MODES, build_samples, summarize


def verdict(ids, labels, errors=None):
    return {"items":{k:dict(label=value,quote="" if value=="M" else "example",
                            reason="Test rationale") for k,value in zip(ids,labels,strict=True)},
            "factual_errors": errors or []}


def flag(*ids, kind="mistake"):
    return dict(quote="example", reason="Correction", affects=list(ids), kind=kind)


class CreditTests(unittest.TestCase):
    @unittest.skipUnless(CR.is_file() and (REFS / "cards.json").is_file(),
                         "Run python prepare_references.py --rebuild-cards first")
    def test_prompt_only_matches_scored(self):
        for mode in MODES:
            scored = build_samples(mode)
            public = build_samples(mode, prompts_only=True)
            self.assertEqual([(x["id"],x["input"]) for x in public],
                             [(x["id"],x["input"]) for x in scored])
            self.assertTrue(all(json.loads(r["target"]) for r in scored))
            self.assertTrue(all(not json.loads(r["target"]) for r in public))

    def test_rubric_guidance_reaches_grader(self):
        bank = arthur_bank()
        rubric0 = bank[0].checks
        # Regression checks on wording are distinct from live judge validation.
        self.assertIn("Either of two explanations",rubric0["P01"])
        self.assertIn("The second need not name a partner",rubric0["P01"])
        self.assertIn("need not separately",rubric0["P02"])
        self.assertIn("No named card",rubric0["P06"])
        self.assertIn("break up the engine",rubric0["P06"])
        self.assertIn("is partial",rubric0["P06"])
        self.assertIn("Separate statements",rubric0["P07"])
        self.assertIn("hand buildup goes unmentioned",rubric0["P07"])
        self.assertIn("neither detail is mandatory",rubric0["S01"])
        self.assertIn("comparison",bank[3].target)
        self.assertIn("opponents",bank[4].target)
        self.assertIn("repeated line",bank[6].target)
        self.assertIn("separate statements",bank[9].target.lower())
        self.assertIn("before and after",bank[10].target)
        self.assertIn("generic loss conditions merits P",bank[11].target)
        self.assertIn("earns P and a factual flag",bank[12].target)
        self.assertIn("fundamental misunderstanding",rubric.POLICY)
        self.assertIn("EVERY distinct factual mistake",rubric.POLICY)

    def test_half_everywhere(self):
        for row in arthur_bank():
            marks = dict.fromkeys(row.checks,"P")
            result = case_data.score_labels(marks)
            self.assertEqual(result["coverage"],0.5)
            self.assertEqual(result["points"], 4.25 if row.id=="Q00" else
                             1.5 if row.group=="counterfactual" else 0.5)
        self.assertEqual(case_data.points_for("S04","P"),0.25)
        labels={"Q13a":"F","Q13b":"P","Q13c":"W"}
        self.assertEqual(case_data.score_labels(labels)["points"],1.5)
        m=rubric.metrics(verdict(labels,"FPW"),"example")
        s=summarize([("Q13",m)])
        self.assertEqual(s["swap_coverage"],0.5)
        self.assertAlmostEqual(s["swap_full_only_coverage"],1/3)
        self.assertEqual(s["swap_all_three"],0)
        self.assertIn("Q13b [P] 0.5/1",rubric.explain(verdict(labels,"FPW")))

    def test_independent_factual_flags_and_partial_cap(self):
        ids=["P01","P02","S01","S02","S03"]
        errors=[flag("P01"),flag("S01","P01",kind="misleading_omission"),flag()]
        result=rubric.parse(json.dumps(verdict(ids,"FFFWP",errors)), "example",
                            json.dumps(dict.fromkeys(ids,"criterion")))
        self.assertEqual([item["label"] for item in result["items"].values()], list("PFPWP"))
        m=rubric.metrics(result,"example")
        self.assertEqual(m["raw_points"],2.0)
        self.assertEqual(m["points"],1.0)
        self.assertEqual(m["factual_error"],1)
        self.assertEqual(len(result["factual_errors"]),3)
        self.assertIn("S01 [P] 0.25/0.5",rubric.explain(result))
        self.assertIn("misleading_omission",rubric.explain(result))
        for v in "FPWM":
            obj=verdict(["Q12"],v,[flag()])
            self.assertEqual(rubric.metrics(obj,"example")["points"],
                             {"F":0.5,"P":0.25,"W":0,"M":0}[v])

    def test_one_multiplier_per_answer_across_all_questions(self):
        for q in arthur_bank():
            for label, credit in [("F", 1), ("P", 0.5), ("M", 0), ("W", 0)]:
                for errors in ([], [flag()], [flag(kind="misleading_omission")],
                               [flag(), flag(), flag(kind="misleading_omission")]):
                    with self.subTest(question=q.id, label=label, errors=len(errors)):
                        obj = verdict(q.checks, label * len(q.checks), errors)
                        value = rubric.metrics(obj, "example")
                        maximum = 8.5 if q.id == "Q00" else len(q.checks)
                        factor = 0.5 if errors else 1
                        self.assertEqual(value["max_points"], maximum)
                        self.assertEqual(value["raw_points"], maximum * credit)
                        self.assertEqual(value["factual_multiplier"], factor)
                        self.assertEqual(value["points"], maximum * credit * factor)
                        self.assertEqual(value["coverage"], credit * factor)
                        self.assertEqual(value["full_only_coverage"], factor if label == "F" else 0)

    def test_error_only_changes_its_own_question_before_aggregation(self):
        q13, q14 = arthur_bank()[13:15]
        faulty = rubric.metrics(verdict(q13.checks, "FFF", [flag(), flag()]), "example")
        clean = rubric.metrics(verdict(q14.checks, "FFF"), "example")
        self.assertEqual((faulty["points"], clean["points"]), (1.5, 3))
        rates = summarize([("Q13", faulty), ("Q14", clean)])
        self.assertEqual(rates["swap_coverage"], 0.75)
        self.assertEqual(rates["swap_raw_coverage"], 1)
        self.assertEqual(rates["swap_all_three"], 0.5)
        self.assertEqual(rates["factual_error_rate"], 0.5)
        with self.assertRaises(ValueError):
            case_data.score_labels({"Q12":"F"}, None)

    def test_error_validation(self):
        for err in [flag("Q11"),flag("Q12","Q12"),flag(kind="preference"),
                    dict(flag(),quote="absent"),dict(flag(),reason="")]:
            with self.assertRaises(ValueError):
                rubric.parse(json.dumps(verdict(["Q12"],"P",[err])), "example", '{"Q12":"test"}')
        with self.assertRaises(ValueError):
            rubric.parse('{"items":{},"material_error":null}', "example", '{"Q12":"test"}')

    def test_verified_wrong_claim_always_flags(self):
        claim=dict(card="Test",quote="example",reference="record",verdict="incorrect",
                   wording="hedged",reason="Correction")
        data=verdict(["Q01"],"F")
        data["card_claims"]=[claim]
        obj,audit=card_audit.graded_response(json.dumps(data),"example",'{"Q01":"test"}',{"Test":"record"})
        self.assertEqual(len(obj["factual_errors"]),1)
        self.assertEqual(rubric.metrics(obj,"example")["factual_error"],1)
        self.assertFalse(card_audit.annotate(audit,"card_text",[])[0]["review_flag"])
        self.assertEqual(rubric.metrics(obj,"example")["points"],0.5)

    def test_manual_linked_omission(self):
        row={"id":"R001","task":"review"}
        plan={"case":{"items":{"S01":"Loss","P07":"Winning"}},
              "cards":"deck","prompts":{"review":"question"}}
        inputs=["F","","F","","Y","O","Missing blockers","S01","N",""]
        with patch("builtins.input",side_effect=inputs), redirect_stdout(StringIO()):
            g=run.grade_one(row,plan,"example")
        run.validate_grade(row,plan["case"],"example",g)
        self.assertEqual(g["labels"],{"S01":"P","P07":"F"})
        self.assertEqual(g["factual_errors"][0]["kind"],"misleading_omission")
        result = case_data.score_labels(g["labels"], g["factual_errors"])
        self.assertEqual(result["raw_points"], 1.25)
        self.assertEqual(result["points"], 0.625)

    def test_historical_logs_not_reinterpreted(self):
        log=SimpleNamespace(status="success",samples=[SimpleNamespace(metadata={"case_version":"2.4"})])
        with self.assertRaisesRegex(ValueError,"historical"):
            report.analysis(log)
