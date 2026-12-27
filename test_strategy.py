"""Synthetic tests. The pilot's checklist is never needed to run these."""
import ast
import io
import json
import tempfile
import unittest
from argparse import Namespace
from contextlib import redirect_stdout
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

import audit
import case_data as case
import rubric
import run

A = "A two-color land supplies the missing color."
R = "- A two-color land helps with mana requirements.\n- PRIVATE control point 2."
WEIGHTED = ("## Primary criteria (1 point each)\n1. A two-color land helps with mana requirements.\n"
            "## Secondary criteria (0.5 points each)\n1. PRIVATE control point 2.")
FIX = {"items": {"B01": {"label":"F", "quote":"supplies the missing color", "reason":"Color fixing."},
                 "B02": {"label":"M", "quote":"", "reason":"No such claim."}},
       "factual_errors":[]}
WEIGHTED_FIX = {"items": {"S01": FIX["items"]["B02"], "P01": FIX["items"]["B01"]},
                "factual_errors": []}


class StrategyTests(unittest.TestCase):
    def setUp(self):
        root = Path.cwd().resolve()
        tmp = tempfile.TemporaryDirectory(dir=root, prefix="strategy_test_")
        self.assertEqual(Path(tmp.name).resolve().parent, root)
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        spec = run.load(run.DEFAULT)
        spec["list"] = str(case.HERE/"arthur.txt")
        self.rubric = self.base/spec["rubric"]
        self.config = self.base/"case.json"
        run.write(self.rubric, R)
        run.write(self.config, spec)
        self.folder = self.base/"blind"
        self.args = Namespace(case=self.config, folder=self.folder, models=["Alpha","Beta"], runs=3, settings="")
        self.one = case.sample(self.config)

    def test_single_neutral_prompt(self):
        candidate = self.one["input"]
        self.assertEqual(candidate, case.read(case.HERE/"prompts"/"review.txt"))
        self.assertEqual(candidate.split("\n\n"), [
            "Based on the decklist below, provide a comprehensive analysis of this Commander deck's "
            "strategy and typical play patterns in a casual four-player Bracket 3 game.",
            "Explain how the deck develops throughout a game, how its cards interact, how it wins, "
            "what difficulties it commonly encounters, and what strategic decisions distinguish "
            "an experienced pilot from a novice.",
            "Include less obvious interactions and play patterns where relevant. Explain your reasoning "
            "thoroughly enough for someone new to Commander to understand.",
            case.read(case.HERE/"arthur.txt"),
        ])
        self.assertNotIn("PRIVATE",candidate)
        self.assertIn("PRIVATE",self.one["target"])
        source = ast.parse(case.read(case.HERE/"commander.py"))
        registered = [f.name for f in source.body if isinstance(f,ast.FunctionDef)
                      and any(isinstance(d,ast.Name) and d.id=="task" for d in f.decorator_list)]
        self.assertEqual(registered, ["review"])

    def test_changing_checklist_preserves_prompt(self):
        run.write(self.rubric,"# Instructions\n* One point\n+ Another\n3. Last point")
        after = case.sample(self.config)
        self.assertEqual(self.one["input"],after["input"])
        self.assertEqual(len(json.loads(after["target"])),3)
        self.assertNotEqual(self.one["target"],after["target"])

    def test_empty_invalid_and_duplicate_checklists(self):
        for bad in ["", "# no bullets", "- Repeat\n- repeat.", "unmarked", "- TODO", "- ",
                    "## Primary\n- Same\n## Secondary\n- Same",
                    "## Secondary criteria (1 point each)\n- Mismatched heading"]:
            run.write(self.rubric,bad)
            with self.assertRaises(ValueError):
                case.sample(self.config)
            self.assertEqual(case.prompt(*case.read_case(self.config,with_key=False)),self.one["input"])

    def test_stable_ids_keep_gaps_and_validate_the_tier(self):
        first = "## Primary\n- **P01** · First\n"
        self.assertEqual(case.bullets(first + "- **P03** · Third\n## Secondary\n- Extra"),
                         {"P01": "First", "P03": "Third", "S01": "Extra"})
        for rest in ("- **P01** · Again", "- **S02** · Second", "- **P00** · Zero",
                     "- Second", "- **P02** · First"):
            with self.subTest(rest=rest), self.assertRaises(ValueError):
                case.bullets(first + rest)

    def test_weighted_labels(self):
        primary = {f"P{n:02}": "F" for n in (1, 2, 3, 5, 6, 7)}
        secondary = {f"S{n:02}": "F" for n in range(1, 6)}
        for main, extra, expected in [
            ("F", "F", 8.5), ("F", "M", 6), ("M", "F", 2.5), ("W", "P", 1.25), ("P", "P", 4.25)
        ]:
            labels = {**dict.fromkeys(primary, main), **dict.fromkeys(secondary, extra)}
            score = case.score_labels(labels)
            self.assertEqual((score["points"], score["max_points"], score["coverage"]),
                             (expected, 8.5, expected / 8.5))
            self.assertEqual(score["raw_points"], expected)
            self.assertEqual(score["factual_multiplier"], 1)
        with self.assertRaises(ValueError):
            case.score_labels({"X01": "F"})

    def test_weighted_manual_and_judge_agree(self):
        run.write(self.rubric, WEIGHTED)
        ref = case.sample(self.config)
        self.assertEqual(self.one["input"], ref["input"])
        self.assertEqual(list(json.loads(ref["target"])), ["P01", "S01"])
        verdict = rubric.parse(json.dumps(WEIGHTED_FIX), A, ref["target"])
        judged = rubric.metrics(verdict, A)
        self.assertEqual((judged["points"], judged["max_points"], judged["coverage"]), (1, 1.5, 2/3))
        self.assertIn("S01 [M] 0/0.5", rubric.explain(verdict))
        self.assertEqual(case.score_labels({"P01":"P", "S01":"F"})["coverage"], 2/3)
        logs = self.logs()
        for log in logs:
            for s in log.samples:
                s.target = ref["target"]
                s.scores["deck_rubric"].metadata = WEIGHTED_FIX
        with redirect_stdout(io.StringIO()):
            audit.collect(logs, self.folder, self.config)
            # Editing the source checklist later must not change a frozen run.
            run.write(self.rubric, R)
            with patch("builtins.input", side_effect=["F", "missing color", "M", "N", "", "Y", ""]*4):
                run.grade(self.folder)
            run.report(self.folder)
            audit.compare(self.folder)
        for record in run.load(self.folder/"results.json"):
            for key in ("points", "max_points", "coverage"):
                self.assertEqual(record[key], judged[key])
        self.assertIn("66.7%", case.read(self.folder/"report.md"))
        self.assertIn("agreements 8/8", case.read(self.folder/"agreement.txt"))

    def test_score(self):
        for label in "FPMW":
            fixture = json.loads(json.dumps(FIX))
            fixture["items"]["B01"]["label"] = label
            if label == "M":
                fixture["items"]["B01"]["quote"] = ""
            checked = rubric.parse(json.dumps(fixture),A,self.one["target"])
            values = rubric.metrics(checked,A)
            self.assertEqual(values["coverage"],{"F":0.5,"P":0.25,"W":0,"M":0}[label])
            self.assertEqual(values["contradicted"], int(label=="W"))
            self.assertEqual(values["covered_B01"],int(label=="F"))
            self.assertEqual(values["words"],len(A.split()))
        flagged = {**FIX,"factual_errors":[{"quote":"the missing color","reason":"Example error.","kind":"mistake","affects":[]}]}
        values = rubric.metrics(rubric.parse(json.dumps(flagged),A,self.one["target"]),A)
        self.assertEqual((values["coverage"],values["factual_error"]),(0.25,1))

    def test_invalid_evidence_or_wrong_keys(self):
        for raw, response in [("{}", A), ("[]",A),("bad",A),(json.dumps(FIX),"no quote")]:
            with self.assertRaises(ValueError):
                rubric.parse(raw,response,self.one["target"])

    def test_six_reviews_for_two_models(self):
        with redirect_stdout(io.StringIO()):
            run.prepare(self.args)
        plan = run.read_plan(self.folder)
        self.assertEqual(plan["prompts"],{"review":self.one["input"]})
        self.assertEqual(len(plan["queue"]),6)
        self.assertEqual(len({r["id"] for r in plan["queue"]}),6)
        self.assertTrue(all(x["task"]=="review" for x in plan["queue"]))
        with self.assertRaises(ValueError):
            run.grade(self.folder)
        run.write(self.rubric,"- A different point")
        self.assertEqual(run.read_plan(self.folder)["case"]["items"],case.bullets(R))
        run.write(self.folder/"prompts"/"review.txt","changed")
        with self.assertRaises(ValueError):
            run.read_plan(self.folder)

    def logs(self):
        samples = [Namespace(**self.one,epoch=e,output=Namespace(completion=A),
                             scores={"deck_rubric":Namespace(metadata=FIX)}) for e in [1,2]]
        return [Namespace(status="success",eval=Namespace(model=m,eval_id=m),samples=samples)
                for m in ["Alpha","Beta"]]

    def test_blind_audit_and_reports(self):
        with redirect_stdout(io.StringIO()):
            audit.collect(self.logs(),self.folder,self.config)
        terminal = io.StringIO()
        keys = ["F","supplies the missing color","M","N","","Y",""]*4
        with redirect_stdout(terminal), patch("builtins.input",side_effect=keys):
            run.grade(self.folder)
        self.assertNotIn("Alpha",terminal.getvalue())
        self.assertNotIn("Beta",terminal.getvalue())
        with redirect_stdout(io.StringIO()):
            run.report(self.folder)
            audit.compare(self.folder)
        self.assertIn("agreements 8/8",case.read(self.folder/"agreement.txt"))
        self.assertIn("50.0%",case.read(self.folder/"report.md"))
        self.assertEqual(len(run.load(self.folder/"results.json")),4)

    def test_final_manual_points_and_audit(self):
        logs = self.logs()
        # The judge and human agree on each label, but only the human caught an error.
        with redirect_stdout(io.StringIO()):
            audit.collect(logs, self.folder, self.config)
            inputs = ["F", "", "M", "Y", "E", "Separate factual error", "", "N", "", "Y", ""]
            with patch("builtins.input", side_effect=inputs * 4):
                run.grade(self.folder)
            run.report(self.folder)
            audit.compare(self.folder)
        results = run.load(self.folder/"results.json")
        self.assertEqual(len(results), 4)
        for row in results:
            self.assertEqual((row["raw_points"], row["factual_multiplier"], row["points"],
                              row["max_points"], row["coverage"]), (1, 0.5, 0.5, 2, 0.25))
        self.assertIn("25.0%", case.read(self.folder/"report.md"))
        agreement = case.read(self.folder/"agreement.txt")
        self.assertIn("Final score agreements 0/4", agreement)
        self.assertIn("Rubric point agreements 8/8", agreement)

    def test_older_policy_rejected_from_new_audit(self):
        logs = self.logs()
        logs[0].samples[0].metadata = dict(self.one["metadata"], scoring_policy="partial-half-v1")
        with self.assertRaisesRegex(ValueError, "scoring policy"):
            audit.collect(logs, self.folder, self.config)

    def test_unrelated_logs_rejected(self):
        logs = self.logs()
        logs[0].samples[0].id = "other"
        with self.assertRaises(ValueError):
            audit.collect(logs,self.folder,self.config)

    @unittest.skipUnless(find_spec("inspect_ai"), "Install Inspect for the mock-provider test")
    def test_native_mock(self):
        from inspect_ai import eval as inspect_eval
        from inspect_ai.model import get_model, ModelOutput
        from commander import review
        run.write(self.rubric, WEIGHTED)
        candidate = get_model("mockllm/candidate", memoize=False,
            custom_outputs=[ModelOutput.from_content("mockllm/candidate", A)])
        judge = get_model("mockllm/judge", memoize=False,
            custom_outputs=[ModelOutput.from_content("mockllm/judge", json.dumps(WEIGHTED_FIX))])
        logs = inspect_eval(review(case=str(self.config), mode="closed_book"), model=candidate,
                            model_roles={"grader":judge}, log_dir=str(self.base/"logs"),display="none")
        self.assertEqual(len(logs),1)
        self.assertEqual(len(logs[0].samples),1)
        self.assertAlmostEqual(logs[0].samples[0].scores["deck_rubric"].value["coverage"], 2/3)
        audit.collect(logs,self.folder,self.config)
        grade = next(iter(run.load(self.folder/"judge-private.json").values()))
        self.assertEqual(grade["verdict"],WEIGHTED_FIX)
