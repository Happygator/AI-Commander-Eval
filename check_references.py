"""Optional offline checks. Run after preparing the two reference snapshots."""
import unittest
from unittest.mock import patch

from case_data import HERE, read
from question_bank import IDS, SWAPS, public_questions
from research import BASE, card_lookup, cards, rules, strategy
from suite import base_prompt, build_samples


class ReferenceTests(unittest.TestCase):
    def test_modes_match(self):
        plain = public_questions()
        for mode in ("closed_book", "card_text", "restricted_research"):
            samples = build_samples(mode, prompts_only=True)
            self.assertEqual(tuple(s["id"] for s in samples), IDS)
            self.assertEqual([base_prompt(s["input"]) for s in samples], [q.text for q in plain])
            self.assertTrue(all(s["target"] == "{}" for s in samples))
            self.assertTrue(all(("Reference appendix" in s["input"]) == (mode == "card_text")
                                for s in samples))

    def test_scoped_cards_and_rulings(self):
        self.assertEqual((len(BASE),len(cards())), (95,105))
        for qid, additions in SWAPS.items():
            for name in additions:
                self.assertTrue(card_lookup("Q00", name).startswith("No such card"))
                self.assertIn(name, card_lookup(qid, name))
        self.assertIn("Hope Enduring", card_lookup("Q13", "King T’Challa"))
        self.assertIn("Hapless", card_lookup("Q13", "Everett K. Ross, Hapless Attache"))
        self.assertIn("Emeritus", card_lookup("Q01","Emeritus of Truce"))
        self.assertNotIn("Emeritus", card_lookup("Q01","Swords to Plowshares"))
        self.assertIn("Ruling ",card_lookup("Q15", "Arthur"))
        self.assertIn("Mage", card_lookup("Q15", "Reflector Mage"))

    def test_local_search(self):
        with patch("socket.socket.connect", side_effect=AssertionError("Unexpected network access")):
            self.assertIn("CR 101.1 ",rules().search("101.1"))
            self.assertIn("CR 100.1 ",rules().search("100.1"))
            self.assertIn("CR 704.5aa ",rules().search("704.5aa"))
            self.assertIn("Mana curve and ramp",strategy().search("mana curve"))
            self.assertIn("No such card",card_lookup("Q00", "../../arthur-answer-key.md"))
            for index in (rules(),strategy()):
                self.assertIn("No match", index.search("zzzzimpossiblequery"))
                self.assertNotIn("Full credit",index.search("../../arthur.rubric.md"))
                self.assertNotIn("Grading note",index.search("https://github.com/"))
        self.assertNotIn("Arthur",read(HERE / "references/strategy.md"))
