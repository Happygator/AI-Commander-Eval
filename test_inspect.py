"""End-to-end checks using Inspect's mock provider. No paid calls."""
import io
import json
import os
from contextlib import redirect_stdout
from importlib.util import find_spec
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from card_audit import annotate, lookup_history
from question_bank import IDS, arthur_bank
from research import CR, REFS
from suite import MODES, build_samples

WRONG = "Arthur looks at the top ten cards."
CLAIM = {"card": "Arthur, Marigold Knight", "quote": WRONG, "verdict": "incorrect",
         "wording": "asserted", "reference": "look at the top six cards",
         "reason": "The number is six."}


@unittest.skipUnless(find_spec("inspect_ai"), "Install Inspect for the mock-provider tests")
@unittest.skipUnless(CR.is_file() and (REFS / "cards.json").is_file(),
                     "Run python prepare_references.py --rebuild-cards first")
class NativeSuite(unittest.TestCase):
    def test_command_line_grading_finds_local_modules(self):
        from inspect_ai.log import read_eval_log

        # -P matches the installed inspect command, which leaves the project
        # folder off sys.path. In-process tests cannot catch a late import.
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        with tempfile.TemporaryDirectory() as folder:
            done = subprocess.run(
                [sys.executable, "-P", "-m", "inspect_ai", "eval", "commander.py",
                 "--model", "mockllm/model", "--model-role", "grader=mockllm/model",
                 "-T", "mode=closed_book", "--sample-id", "Q03",
                 "--display", "none", "--log-dir", folder],
                cwd=Path(__file__).parent, env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=120)
            self.assertEqual(done.returncode, 0, done.stderr[-1500:])
            log = read_eval_log(str(next(Path(folder).glob("*.eval"))))
            self.assertEqual(log.status, "success", str(log.error)[:1500])
            # The mock judge returns no JSON, so reaching this reason proves grading ran.
            self.assertEqual(log.samples[0].scores["deck_rubric"].reason, "grader_failed")

    def test_comparison_shares_research_budget_and_separates_same_model_judge(self):
        from inspect_ai import eval as inspect_eval
        from inspect_ai.log import read_eval_log
        from inspect_ai.model import get_model, ModelOutput, ModelUsage
        from audit import collect
        from commander import review
        from report import analysis, render

        def respond(input, tools, tool_choice, config):
            self.assertEqual(config.reasoning_effort, "max")
            self.assertFalse(config.cache)
            if input[0].role == "system":
                self.assertFalse(tools)
                self.assertEqual(config.max_tokens, 64_000)
                row = json.loads(input[-1].text)
                self.assertEqual(set(row), {"question", "rubric", "submitted_answer", "card_reference"})
                payload = {"items": {k: {"label": "M", "quote": "", "reason": "Missing."}
                                     for k in row["rubric"]}, "factual_errors": [], "card_claims": []}
                output = ModelOutput.from_content("mockllm/both", json.dumps(payload))
                used = 31
            elif len(input) == 1:
                self.assertTrue(tools)
                self.assertEqual(config.max_tokens, 64_000)
                output = ModelOutput.for_tool_call("mockllm/both", "lookup_card", {"name": "Plains"})
                used = 17
            else:
                self.assertFalse(tools)
                self.assertEqual(config.max_tokens, 64_000 - 17)
                output = ModelOutput.from_content("mockllm/both", "No strategy given.")
                used = 23
            output.usage = ModelUsage(input_tokens=100, output_tokens=used, reasoning_tokens=5,
                                      total_tokens=100 + used)
            return output

        with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
            model = get_model("mockllm/both", memoize=False, custom_outputs=respond)
            logs = inspect_eval(review(comparison=True, research_rounds=1), model=model,
                                model_roles={"grader": model}, limit=1, log_dir=folder, display="none")
            self.assertEqual(logs[0].status, "success", str(logs[0].error)[:1500])
            log = read_eval_log(str(next(Path(folder).glob("*.eval"))))
            result = analysis(log)
            self.assertEqual(result["graded"], 3)
            self.assertEqual([r["epoch"] for r in result["samples"]], [1, 2, 3])
            for row in result["samples"]:
                self.assertEqual((row["candidate_output_tokens"], row["grader_output_tokens"]), (40, 31))
            text = render(result)
            self.assertIn("same-model grading", text)
            self.assertIn("51 of 54 planned grades missing", text)
            with redirect_stdout(io.StringIO()):
                collect([log], Path(folder) / "audit", "arthur.json")

    def test_comparison_does_not_score_truncations(self):
        from inspect_ai import eval as inspect_eval
        from inspect_ai.log import read_eval_log
        from inspect_ai.model import get_model, ModelOutput
        from commander import review
        from report import analysis, render

        questions = {q.text: q.id for q in arthur_bank()}
        graded = []

        def candidate(input, tools, tool_choice, config):
            self.assertFalse(tools)
            self.assertEqual((config.reasoning_effort, config.max_tokens), ("max", 64_000))
            qid = questions[input[0].text]
            return ModelOutput.from_content("mockllm/player", qid, "max_tokens" if qid == "Q00" else "stop")

        def judge(input, tools, tool_choice, config):
            row = json.loads(input[-1].text)
            qid = row["submitted_answer"]
            graded.append(qid)
            payload = {"items": {k: {"label": "M", "quote": "", "reason": "Missing."}
                                 for k in row["rubric"]}, "factual_errors": [], "card_claims": []}
            return ModelOutput.from_content("mockllm/judge", json.dumps(payload),
                                            "max_tokens" if qid == "Q01" else "stop")

        with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
            logs = inspect_eval(review(mode="closed_book", comparison=True),
                                model=get_model("mockllm/player", memoize=False, custom_outputs=candidate),
                                model_roles={"grader": get_model("mockllm/judge", memoize=False, custom_outputs=judge)},
                                limit=3, log_dir=folder, display="none")
            self.assertEqual(logs[0].status, "success", str(logs[0].error)[:1500])
            self.assertCountEqual(graded, ["Q01", "Q02"] * 3)
            result = analysis(read_eval_log(str(next(Path(folder).glob("*.eval")))))
            self.assertEqual(result["graded"], 3)
            self.assertNotIn("baseline_coverage", result["rates"])
            text = render(result)
            self.assertIn("Q00 | candidate_max_tokens", text)
            self.assertIn("Q01 | grader_max_tokens", text)

    def test_research_budget_and_repeated_epochs(self):
        from inspect_ai import eval as inspect_eval
        from inspect_ai.model import get_model, ModelOutput
        from commander import review
        from report import analysis

        def user_model(input, tools, tool_choice, config):
            if len(input) == 1:
                return ModelOutput.for_tool_call("mockllm/player", "lookup_card", {"name":"Plains"})
            self.assertFalse(tools)
            return ModelOutput.from_content("mockllm/player", WRONG)

        def grader(input, tools, tool_choice, config):
            row = json.loads(input[-1].text)
            obj = {"items": {k: {"label":"F", "quote":WRONG, "reason":"Synthetic positive fixture."}
                             for k in row["rubric"]}, "factual_errors":[], "card_claims":[CLAIM]}
            return ModelOutput.from_content("mockllm/grader", json.dumps(obj))

        with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
            logs = inspect_eval(review(research_rounds=1),
                                model=get_model("mockllm/player", memoize=False, custom_outputs=user_model),
                                model_roles={"grader":get_model("mockllm/grader", memoize=False, custom_outputs=grader)},
                                epochs=2, limit=1, log_dir=folder, display="none")
            self.assertEqual(logs[0].status, "success", str(logs[0].error)[:1500])
            report = analysis(logs[0])
            self.assertEqual((report["flagged"],report["graded"]), (0,2))
            self.assertEqual(report["rates"]["baseline_raw_coverage"],1)
            self.assertEqual(report["rates"]["baseline_coverage"],0.5)
            self.assertEqual(report["rates"]["factual_error_rate"], 1)
            self.assertTrue(all(s["research_limit_reached"] for s in report["samples"]))

    def test_partial_credit_in_saved_inspect_log(self):
        from inspect_ai import eval as inspect_eval
        from inspect_ai.model import get_model, ModelOutput
        from inspect_ai.log import read_eval_log
        from commander import review
        from report import analysis, render

        answer = "The strategic point is right but my supporting claim is false."
        def grade(input, tools, tool_choice, config):
            keys = json.loads(input[-1].text)["rubric"]
            # Deliberately inconsistent F. The linked error caps only this check.
            verdict = {k: {"label": "F" if k == "S01" else "P",
                           "quote": answer, "reason": "Illustrative fixture."} for k in keys}
            issue = {"kind": "mistake", "quote": answer, "reason": "Correction.", "affects": ["S01"]}
            payload = {"items": verdict, "factual_errors": [issue], "card_claims": []}
            return ModelOutput.from_content("mockllm/grader", json.dumps(payload))

        with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
            player=get_model("mockllm/player", memoize=False, custom_outputs=[
                ModelOutput.from_content("mockllm/player", answer)])
            judge=get_model("mockllm/grader", memoize=False, custom_outputs=grade)
            logs=inspect_eval(review(mode="closed_book"), model=player, model_roles={"grader":judge},
                              limit=1, log_dir=folder, display="none")
            self.assertEqual(logs[0].status, "success", str(logs[0].error)[:600])
            log=read_eval_log(str(next(Path(folder).glob("*.eval"))))
            score=log.samples[0].scores["deck_rubric"]
            self.assertEqual(score.value["raw_points"],4.25)
            self.assertEqual(score.value["points"],2.125)
            self.assertEqual(score.value["factual_multiplier"],0.5)
            self.assertIn("S01 [P] 0.25/0.5",score.explanation)
            parsed=analysis(log)
            self.assertEqual(parsed["rates"]["baseline_coverage"],0.25)
            self.assertEqual(parsed["rates"]["baseline_raw_coverage"],0.5)
            self.assertEqual(parsed["rates"]["baseline_full_only_coverage"],0)
            self.assertEqual(parsed["rates"]["factual_error_rate"],1)
            self.assertIn("Q00 2.125/8.5",render(parsed))
            self.assertIn("4.25 × 0.5 = 2.125/8.5",render(parsed))
            self.assertEqual(parsed["samples"][0]["factual_errors"][0]["affects"],["S01"])

    def test_all_modes_and_grader(self):
        from inspect_ai import eval as inspect_eval
        from inspect_ai.model import get_model, ModelOutput
        from inspect_ai.log import read_eval_log
        from commander import review
        question_ids = {q.text: q.id for q in arthur_bank()}
        for mode in MODES:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
                seen, graded = set(), set()
                inputs = {s["input"]: s["id"] for s in build_samples(mode)}

                def candidate(input, tools, tool_choice, config):
                    self.assertEqual(input[0].role, "user")
                    qid = inputs[input[0].text]
                    seen.add(qid)
                    names = set(t.name for t in tools)
                    if mode == "restricted_research":
                        self.assertEqual(names, {"lookup_card", "search_rules", "search_strategy"})
                        self.assertIn(input[0].text, question_ids)
                        if qid == "Q01":
                            actions = [("lookup_card", {"name": "Arthur"}),
                                       ("search_strategy", {"query": "mana curve"}),
                                       ("search_rules", {"query": "508.4"})]
                            count = sum(m.role == "tool" for m in input)
                            if count < 3:
                                return ModelOutput.for_tool_call("mockllm/player", *actions[count])
                            self.assertIn("CR 508.4", input[-1].text)
                        elif qid == "Q13" and len(input) == 1:
                            return ModelOutput.for_tool_call("mockllm/player", "lookup_card", {"name":"King T'Challa"})
                    else:
                        self.assertFalse(names)
                        self.assertEqual(len(input), 1)
                    return ModelOutput.from_content("mockllm/player", WRONG)

                def grader(input, tools, tool_choice, config):
                    self.assertFalse(tools)
                    data = json.loads(input[-1].text)
                    qid = question_ids[data["question"]]
                    graded.add(qid)
                    self.assertEqual(set(data), {"rubric", "question", "submitted_answer", "card_reference"})
                    self.assertIn(CLAIM["reference"], data["card_reference"][CLAIM["card"]])
                    self.assertEqual(data["submitted_answer"], WRONG)
                    result = {"items": {k: {"quote": "", "reason": "Missing", "label": "M"}
                                        for k in data["rubric"]},
                              "factual_errors": [{"kind":"mistake","affects":[],"quote": WRONG, "reason": "Arthur looks at six cards."}],
                              "card_claims": [CLAIM]}
                    return ModelOutput.from_content("mockllm/grader", json.dumps(result))

                task = review() if mode == "restricted_research" else review(mode=mode)
                logs = inspect_eval(task, model=get_model("mockllm/player", memoize=False, custom_outputs=candidate),
                    model_roles={"grader": get_model("mockllm/grader", memoize=False, custom_outputs=grader)},
                    log_dir=folder, display="none", max_samples=3)
                self.assertEqual(logs[0].status, "success", str(logs[0].error)[:1500])
                self.assertEqual(seen, set(IDS))
                self.assertEqual(graded, set(IDS))
                log = read_eval_log(str(next(Path(folder).glob("*.eval"))))
                self.assertEqual(len(log.samples), 18)
                self.assertEqual(log.results.scores[0].metrics["factual_error_rate"].value, 1)
                from report import analysis, render
                from audit import collect
                import run
                result = analysis(log)
                self.assertEqual((result["audited"], result["graded"]), (18, 18))
                self.assertEqual(result["flagged"], 17 if mode == "restricted_research" else 0)
                self.assertIn("Card swaps 0/15", render(result))
                self.assertIn("Q00 0/8.5", render(result))
                with redirect_stdout(io.StringIO()):
                    for qid in ("Q00", "Q11", "Q13"):
                        dest = Path(folder) / ("audit_" + qid)
                        collect([log], dest, "arthur.json", qid)
                        plan = run.read_plan(dest)
                        self.assertEqual(plan["case"]["source"], qid)
                        self.assertEqual(plan["case"]["items"], arthur_bank()[int(qid[1:])].checks)
                for s in log.samples:
                    score = s.scores["deck_rubric"]
                    self.assertEqual(score.value["max_points"], 8.5 if s.id == "Q00" else 1 if int(s.id[1:]) < 13 else 3)
                    self.assertEqual(score.value["points"], 0)
                    calls = lookup_history(s.id, s.messages)
                    facts = annotate(score.metadata["card_audit"], mode, calls)
                    self.assertEqual(facts[0]["review_flag"], mode == "restricted_research" and s.id != "Q01")
                    if mode == "restricted_research" and s.id == "Q01":
                        self.assertEqual(len(calls), 3)
                        self.assertEqual(facts[0]["exposure"], "looked_up")
                    if mode == "restricted_research" and s.id == "Q13":
                        self.assertEqual(facts[0]["exposure"], "other_cards_only")
