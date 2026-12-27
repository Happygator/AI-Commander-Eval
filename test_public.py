"""Check the candidate view and scored inputs without using model credentials."""
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from unittest.mock import patch

from case_data import HERE, read
from preview import export
from question_bank import IDS
from suite import build_samples


class PublicTests(unittest.TestCase):
    def test_preview_and_export_are_key_free(self):
        # The packaged snapshot must work even without reading the answer key.
        with patch("suite.arthur_bank", side_effect=AssertionError("grading key accessed")):
            public = build_samples("closed_book", prompts_only=True)
            self.assertEqual(tuple(x["id"] for x in public), IDS)
            self.assertEqual(public[0]["input"], read(HERE/"prompts/review.txt"))
            with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
                path = Path(folder)/"plain.zip"
                export(path)
                with ZipFile(path) as archive:
                    self.assertEqual(archive.namelist(), [i+".txt" for i in IDS])
                    for row in public:
                        text = row["input"]
                        self.assertEqual(json.loads(row["target"]), {})
                        self.assertEqual(archive.read(row["id"]+".txt").decode(), text+"\n")
                        self.assertIn("new to Commander", text)
                        self.assertTrue(text.endswith(read(HERE/"arthur.txt")))
                        for forbidden in ("Grading note", "Example answer", "factual_errors",
                                          "Full credit", "lookup_card", "Farseek", "review flag"):
                            self.assertNotIn(forbidden, text)

    def test_scored_and_unscored_inputs_match_without_downloads(self):
        scored = build_samples("closed_book")
        unscored = build_samples("closed_book", prompts_only=True)
        self.assertEqual(len(scored), 18)
        for a, b in zip(scored, unscored, strict=True):
            self.assertEqual((a["id"], a["input"]), (b["id"], b["input"]))
            self.assertTrue(json.loads(a["target"]))
            self.assertEqual(json.loads(b["target"]), {})

    def test_scored_task_checks_card_setup_before_a_model_call(self):
        from commander import review
        with patch("research.cards", side_effect=FileNotFoundError("missing cards")):
            with self.assertRaisesRegex(FileNotFoundError, "missing cards"):
                review(mode="closed_book")
            self.assertFalse(review(mode="closed_book", prompts_only=True).scorer)

    def test_default_is_restricted_research(self):
        from suite import DEFAULT_MODE
        self.assertEqual(DEFAULT_MODE, "restricted_research")
        with self.assertRaises(ValueError):
            build_samples("web", prompts_only=True)

    def test_comparison_settings_leave_pilot_and_prompts_unchanged(self):
        from commander import review
        pilot = review(mode="closed_book", prompts_only=True)
        comparison = review(mode="closed_book", prompts_only=True, comparison=True)
        self.assertIsNone(pilot.epochs)
        self.assertIsNone(pilot.config.max_tokens)
        self.assertEqual(comparison.epochs, 3)
        self.assertEqual(comparison.config.max_tokens, 64_000)
        self.assertEqual(comparison.config.reasoning_effort, "max")
        for a, b in zip(pilot.dataset, comparison.dataset, strict=True):
            self.assertEqual((a.input, a.target), (b.input, b.target))
            self.assertNotIn("comparison", a.metadata)
            self.assertEqual(b.metadata["comparison"]["trials"], 3)

    def test_budget_boundary_depends_on_whether_another_turn_is_needed(self):
        from inspect_ai.model import ModelOutput, ModelUsage
        from commander import output_issue
        pending = ModelOutput.for_tool_call("mockllm/player", "lookup_card", {"name": "Plains"})
        final = ModelOutput.from_content("mockllm/player", "Done.")
        self.assertEqual(output_issue(pending, 100), "missing_usage")
        pending.usage = final.usage = ModelUsage(output_tokens=100)
        self.assertEqual(output_issue(pending, 100), "max_tokens")
        self.assertIsNone(output_issue(final, 100))
        self.assertEqual(output_issue(final, 99), "max_tokens")
        clipped = ModelOutput.from_content("mockllm/player", "Partial", "model_length")
        self.assertEqual(output_issue(clipped, 100), "model_length")

    def test_prompt_only_task_has_no_criteria_or_grader(self):
        from commander import review
        task = review(mode="closed_book", prompts_only=True)
        self.assertFalse(task.scorer)
        self.assertEqual(len(task.dataset), 18)
        for sample in task.dataset:
            self.assertEqual(json.loads(sample.target), {})
            self.assertEqual(sample.metadata["criterion"], "")
            self.assertEqual(sample.metadata["references"], {})
