"""Deterministic regression tests, independent of model providers."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import card_audit
from case_data import HERE, read, score_labels
from question_bank import IDS, SWAPS, arthur_bank, compile_questions
from research import BASE, CR, REFS, card_lookup, cards, rules, strategy
from suite import MODES, base_prompt, build_samples, summarize


class SuiteTests(unittest.TestCase):
    def test_approved_loss_criterion(self):
        bank = arthur_bank()
        for text in (bank[0].checks["S01"], bank[11].checks["Q11"]):
            self.assertIn("longer game", text)
            self.assertIn("little reliable lifegain", text)
            self.assertIn("blockers", text)
            self.assertIn("lethal", text)
        self.assertIn("One complete explanation is sufficient", bank[0].checks["S01"])
        self.assertEqual(score_labels({"S01": "F"})["points"], 0.5)
        self.assertEqual(score_labels({"S01": "P"})["points"], 0.25)
        for question in bank:
            self.assertNotIn("little reliable lifegain", question.text)
            self.assertNotIn("Approved", question.text)
        version = json.loads(read(HERE / "arthur.json"))["version"]
        for file in ("arthur.rubric.md", "arthur-answer-key.md"):
            header = read(HERE / file).splitlines()[:3]
            self.assertIn(f"Arthur {version}", " ".join(header))
            self.assertIn("December 26, 2026", " ".join(header))

    def test_examples_require_a_strategic_application(self):
        bank = arthur_bank()
        for i, criterion, cue, boundary in (
            (5, "P06", "which creatures you try to keep in play", "A correct line alone earns P"),
            (6, "P06", "how might they adapt", "A correct comparison alone earns P"),
            (9, "P07", "what you cast first", "A correct diagnosis alone earns P"),
        ):
            with self.subTest(question=i):
                question = bank[i]
                self.assertEqual(question.criterion, criterion)
                followup = question.text.split("\n\nCommander: ", 1)[0].split("\n\n")[-1]
                self.assertIn(cue, followup)
                self.assertTrue(followup.endswith("?"))
                self.assertEqual(list(question.checks), [question.id])
                self.assertIn(boundary, question.checks[question.id])
                self.assertNotIn(boundary, question.text)
                self.assertEqual(score_labels({question.id: "F"})["points"], 1)
                self.assertEqual(score_labels({question.id: "P"})["points"], 0.5)

    def test_scenarios_stand_on_their_own(self):
        bank = arthur_bank()
        for i, last_words, removed in (
            (3, "Arthur’s first attack?", "other opening hands"),
            (4, "what this means for the opponent’s plan.", "less effective against another option"),
            (8, "ending the game soon with this list?", "recognize a winning opportunity"),
            (11, "how an opponent could finish you off.", "correct loss sequence alone"),
            (12, "Which line keeps you alive and what do you give up?", "correct comparison alone"),
        ):
            with self.subTest(question=i):
                q = bank[i]
                prompt = q.text.partition("\n\nCommander: ")[0]
                self.assertTrue(prompt.endswith(last_words))
                self.assertNotIn("at least one other deck", prompt)
                self.assertNotIn(removed.casefold(), q.target.casefold())
                self.assertEqual(list(q.checks), [q.id])
                self.assertEqual(score_labels({q.id: "P"})["points"], 0.5)
        self.assertIn("A comparison with another deck is optional", bank[4].target)
        self.assertIn("over several turns", bank[4].text)

    @unittest.skipUnless(CR.is_file() and (REFS / "cards.json").is_file(),
                         "Run python prepare_references.py --rebuild-cards first")
    def test_restricted_is_optional_research(self):
        default, closed, text = build_samples(), build_samples("closed_book"), build_samples("card_text")
        self.assertEqual(tuple(r["id"] for r in default), IDS)
        self.assertEqual(default[0]["input"], read(HERE / "prompts/review.txt"))
        self.assertEqual(len({q["input"] for q in default}), 18)
        for a, b, c in zip(default, closed, text, strict=True):
            self.assertEqual(a["metadata"]["mode"], "restricted_research")
            self.assertEqual(a["input"], b["input"])
            self.assertEqual(base_prompt(c["input"]), b["input"])
            self.assertEqual(a["target"], b["target"])
            self.assertEqual(a["target"], c["target"])
            self.assertNotIn("look at the top six cards", a["input"])
            self.assertIn("look at the top six cards", c["input"])
            self.assertIn("Ruling ", c["input"])
            for sample in (a,b,c):
                self.assertNotIn("Grading note", sample["input"])
                self.assertNotIn("Example answer", sample["input"])
                self.assertNotIn("Full credit", sample["input"])
                self.assertNotIn("pilot review", sample["input"])
                self.assertNotIn("github.com", sample["input"])
                self.assertNotIn("farseek.ai", sample["input"])
        with self.assertRaises(ValueError):
            build_samples("web")

    def test_diagnostic_alignment_and_weights(self):
        bank = arthur_bank()
        zero = bank[0].checks
        self.assertEqual(list(zero), ["P01", "P02", "P03", "P05", "P06", "P07",
                                      "S01", "S02", "S03", "S04", "S05"])
        self.assertEqual(score_labels(dict.fromkeys(zero, "F"))["points"], 8.5)
        self.assertIn("Phelia", zero["P03"])
        self.assertIn("Optional example", zero["P03"])
        self.assertIn("Keep a temporary threat", zero["P05"])
        self.assertIn("Keep creature decks", zero["P06"])
        self.assertEqual(score_labels({"P07":"F", "S01":"F"})["points"], 1.5)
        self.assertIn("one of those creatures per turn", zero["P07"])
        self.assertIn("lose", zero["S01"])
        for q in bank[7:10]:
            self.assertEqual(q.criterion, "P07")
        for q in bank[10:13]:
            self.assertEqual(q.criterion, "S01")
            self.assertIn("lose", q.target)
            self.assertNotIn("copy Arthur", q.target)
        for q in bank[1:]:
            self.assertEqual(score_labels(dict.fromkeys(q.checks,"F"))["points"], 1 if q.id not in SWAPS else 3)
            self.assertEqual(score_labels(dict.fromkeys(q.checks,"P"))["points"], 0.5 * len(q.checks))
        self.assertEqual(sum(len(q.checks) for q in bank[13:]), 15)

    def test_closing_speed_and_mana_loss_are_scoped_to_each_question(self):
        bank = arthur_bank()
        speed = bank[8].checks["Q08"]
        self.assertIn("all three opponents", speed)
        self.assertIn("No mana analysis", speed)
        self.assertIn("Award P", speed)
        self.assertNotIn("one expensive creature per turn", speed)
        self.assertNotIn("just one constraint", speed)
        for i in (7, 9):
            self.assertIn("one expensive creature per turn", bank[i].target)
            self.assertNotIn("No mana analysis", bank[i].target)
        for text in (bank[0].checks["S01"], bank[10].checks["Q10"]):
            self.assertIn("mana for only one blocker", text)
            self.assertIn("The mana limit alone does not explain a loss", text)
        for i in (11, 12):
            self.assertNotIn("mana for only one blocker", bank[i].target)

    def test_question_specific_criteria_must_be_complete(self):
        from case_data import read_case
        spec, cards = read_case(HERE / "arthur.json")
        before, after = read(HERE / "arthur-answer-key.md").split("#### Q08", 1)
        for marker in ("**Full credit.** ", "**Common near miss.** "):
            with self.subTest(marker=marker), self.assertRaisesRegex(ValueError, "Q08"):
                compile_questions(before + "#### Q08" + after.replace(marker, "", 1), spec, cards)

    def test_adjudications_reach_only_the_intended_grading_targets(self):
        bank = arthur_bank()
        guidance = {
            "Q04": ("explicit denial", "left exile", "plan works independently of the token"),
            "Q11": ("separate hypothetical ending", "only Arthur available to block",
                    "still-tapped Arthur"),
        }
        for qid, phrases in guidance.items():
            for phrase in phrases:
                with self.subTest(question=qid, phrase=phrase):
                    self.assertEqual([q.id for q in bank if phrase in q.target], [qid])
                    self.assertFalse(any(phrase in q.text for q in bank))

    @unittest.skipUnless(CR.is_file() and (REFS / "cards.json").is_file(),
                         "Run python prepare_references.py --rebuild-cards first")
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

    @unittest.skipUnless(CR.is_file() and (REFS / "cards.json").is_file(),
                         "Run python prepare_references.py --rebuild-cards first")
    def test_local_search(self):
        with patch("socket.socket.connect", side_effect=AssertionError("Unexpected network access")):
            self.assertIn("CR 508.4 ",rules().search("put onto the battlefield attacking"))
            self.assertIn("CR 400.7 ",rules().search("400.7"))
            self.assertIn("CR 704.5aa ",rules().search("704.5aa"))
            self.assertIn("Mana curve and ramp",strategy().search("mana curve"))
            self.assertIn("No such card",card_lookup("Q00", "../../arthur-answer-key.md"))
            for index in (rules(),strategy()):
                self.assertIn("No match", index.search("zzzzimpossiblequery"))
                self.assertNotIn("Full credit",index.search("../../arthur.rubric.md"))
                self.assertNotIn("Grading note",index.search("https://github.com/"))
        self.assertNotIn("Arthur",read(HERE / "references/strategy.md"))

    def test_separate_coverage_rates(self):
        def s(x,maximum):
            return {"coverage":x/maximum, "points":x, "factual_error":0}
        rates = summarize([("Q00",s(8.5,8.5)),("Q01",s(0,1)),("Q04",s(1,1)),
                           ("Q02",s(0,1)),("Q03",s(1,1)),("Q13",s(1,3)),("Q17",s(3,3))])
        self.assertEqual(rates["baseline_coverage"],1)
        self.assertEqual(rates["broad_coverage"],0.5)
        self.assertEqual(rates["focused_coverage"],0)
        self.assertEqual(rates["direct_coverage"],1)
        self.assertAlmostEqual(rates["swap_coverage"],2/3)
        self.assertEqual(rates["swap_all_three"],0.5)

    def test_no_penalty_or_flag_for_not_looking_up(self):
        record = {"card":"Arthur, Marigold Knight","wording":"asserted","verdict":"incorrect"}
        def flag(item=record, mode="restricted_research", calls=(), exhausted=False):
            return card_audit.annotate({"claims":[item]}, mode, calls, exhausted=exhausted)[0]["review_flag"]
        self.assertTrue(flag())
        self.assertFalse(flag(exhausted=True))
        self.assertFalse(flag(dict(record, wording="hedged")))
        self.assertFalse(flag(dict(record, verdict="correct")))
        self.assertFalse(flag(dict(record, verdict="unclear")))
        self.assertFalse(flag(mode="card_text"))
        self.assertFalse(flag(mode="closed_book"))
        self.assertFalse(flag(calls=[{"tool":"lookup_card","returned_card":None}]))
        self.assertFalse(flag(calls=[{"tool":"lookup_card","returned_card":record["card"]}]))
        self.assertTrue(flag(calls=[{"tool":"lookup_card","returned_card":"Plains"}]))

    def test_bad_card_annotation_preserves_valid_strategy(self):
        answer = "A good attack."
        data = {"items":{"Q10":{"label":"M","quote":"","reason":"No loss described."}},
                "factual_errors":[], "card_claims":[{"quote":"Fabrication."}]}
        checked, audit = card_audit.graded_response(json.dumps(data),answer,'{"Q10":"Loss"}',{})
        self.assertIn("error",audit)
        self.assertEqual(checked["items"]["Q10"]["label"], "M")
        with self.assertRaises(ValueError):
            card_audit.graded_response(json.dumps(data),answer,'{"Q11":"Loss"}',{})
