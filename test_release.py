"""Release checks work from a plain source archive, with no Git or model calls."""
import unittest

from case_data import HERE
from check_public_files import PUBLIC_KEYS, check
from question_bank import IDS, arthur_bank, public_questions


class ReleaseTests(unittest.TestCase):
    def test_both_grading_files_are_required(self):
        check(PUBLIC_KEYS)
        for key in PUBLIC_KEYS:
            self.assertTrue((HERE / key).is_file())
            with self.assertRaisesRegex(ValueError, "Missing"):
                check(PUBLIC_KEYS - {key})

    def test_only_the_approved_keys_are_public(self):
        for name in ("second.rubric.md", "held-out-answer-key.md", "copy/arthur.rubric.md",
                     "test/arthur-answer-key.md", "logs/run.eval", "grades/review.json",
                     ".env", ".env.local", "references/cards.json", "references/MagicCompRules.txt",
                     "audit-Q00/judge-private.json", "runs/summary.md", "a/private/notes.md"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "Review"):
                check(PUBLIC_KEYS | {name})

    def test_criteria_stay_out_of_question_text(self):
        scored = arthur_bank()
        self.assertEqual(tuple(q.id for q in scored), IDS)
        for q, candidate in zip(scored, public_questions(), strict=True):
            with self.subTest(question=q.id):
                self.assertEqual(q.text, candidate.text)
                self.assertFalse(candidate.checks)
                for criterion in q.checks.values():
                    self.assertNotIn(criterion, candidate.text)
