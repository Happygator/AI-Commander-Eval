"""Compile independent prompts from the editable pilot key and the decklist."""
import json
import re
from dataclasses import dataclass

from case_data import CONTEXT, HERE, question, prompt, read, read_case, require

TRACKS = {"P02": ("Q01", "Q02", "Q03"), "P06": ("Q04", "Q05", "Q06"),
          "P07": ("Q07", "Q08", "Q09"), "S01": ("Q10", "Q11", "Q12")}
LEVELS = ("broad", "focused", "direct")
SWAPS = {
    "Q13": ("King T'Challa", "Everett K. Ross, Hapless Attaché", "Monk Gyatso"),
    "Q14": ("Duplicant", "Meteor Golem"),
    "Q15": ("Invoke the Divine",),
    "Q16": ("Cloudblazer", "Sphinx of Uthuun"),
    "Q17": ("Teleportation Circle", "Conjurer's Closet"),
}
IDS = tuple(f"Q{n:02}" for n in range(18))


@dataclass(frozen=True)
class Question:
    id: str
    text: str
    checks: dict[str, str]
    group: str
    criterion: str = ""

    @property
    def target(self):
        return json.dumps(self.checks, ensure_ascii=False)


def names(cards):
    return tuple(line.split(" ", 1)[1] for line in cards.splitlines() if line.strip())


def quote(block):
    """Only the first contiguous Markdown blockquote is candidate text."""
    passage = re.search(r"(?m)^> .*(?:\n>.*)*", block)
    require(passage, "Missing quoted question in the answer key.")
    return "\n".join(line[1:].lstrip(" ") for line in passage[0].splitlines())


def compile_questions(key, spec, cards):
    sections = re.split(r"(?m)^#{2,4} ", key)
    intro = next(s for s in sections if s.startswith("Progressive prompting\n"))
    context = quote(intro)
    require(context == f"Use the Commander decklist below. Assume {spec['table']}. {CONTEXT}",
            "The key and case must agree about the table.")
    blocks = [s for s in sections if re.match(r"Q\d\d · ", s)]
    require(tuple(b[:3] for b in blocks) == IDS, "Expected each of Q00 through Q17 once, in order.")
    require(quote(blocks[0]) + "\n\n" + cards == prompt(spec, cards), "Q00 differs from the case.")
    require(TRACKS.keys() <= spec["items"].keys(), "A diagnostic criterion is missing from Q00.")
    bank = [Question("Q00", prompt(spec, cards), spec["items"], "baseline")]
    track_for = {}
    for criterion, ids in TRACKS.items():
        header, = [s for s in sections if s.startswith(criterion + " · ")]
        for qid, level in zip(ids, LEVELS, strict=True):
            track_for[qid] = (criterion, level, header)
    for block in blocks[1:]:
        qid = block[:3]
        ask = quote(block)
        require(block.count("**Example answer.**") == 1 and
                block.index("**Example answer.**") > block.index("> "),
                f"Check the example for {qid}.")
        text = "\n\n".join((context, ask, cards))
        note = block.partition("**Grading note.**")[2].strip()
        if qid in SWAPS:
            require(all(name in ask for name in SWAPS[qid]), f"Update card references for {qid}.")
            section = block.split("**Three checks, one point each**", 1)[1].split("**Grading note.**")[0]
            checks = re.findall(r"(?m)^- (.+)$", section)
            require(len(checks) == 3 and note, f"Expected three checks and a note for {qid}.")
            items = {qid + suffix: check + " Guidance for this swap. " + note
                     for suffix, check in zip("abc", checks, strict=True)}
            bank.append(Question(qid, text, items, "counterfactual"))
        else:
            criterion, level, header = track_for[qid]
            require(block.splitlines()[0].casefold().endswith(level), f"Wrong prompt level on {qid}.")
            # A question can replace the shared grading criteria as a pair.
            markers = ("**Full credit.** ", "**Common near miss.** ")
            source = block if any(marker in block for marker in markers) else header
            require(all(source.count(marker) == 1 for marker in markers),
                    f"Expected one full-credit rule and one near miss for {qid}.")
            base = " ".join(source.split(marker, 1)[1].split("\n\n")[0] for marker in markers)
            example = block.split("**Example answer.** ", 1)[1].split("\n\n")[0]
            expectation = (base + (" " + note if note else "") +
                           " One valid illustration follows. Equivalent reasoning is acceptable. " + example)
            bank.append(Question(qid, text, {qid: expectation}, level, criterion))
    return bank


def arthur_bank():
    spec, cards = read_case(HERE / "arthur.json")
    return compile_questions(read(HERE / "arthur-answer-key.md"), spec, cards)


PUBLIC = HERE / "prompts" / "questions.json"


def public_questions():
    """Only candidate text. Reading a preview never requires the answer key."""
    spec, cards = read_case(HERE / "arthur.json", with_key=False)
    texts = json.loads(read(PUBLIC))
    require(tuple(texts) == IDS and texts["Q00"] == question(spec),
            "Check the prompt snapshot or regenerate it from the answer key.")
    return [Question(qid, text + "\n\n" + cards, {},
                     "baseline" if qid == "Q00" else "counterfactual" if qid in SWAPS
                     else LEVELS[(int(qid[1:])-1) % 3]) for qid,text in texts.items()]


def sync_prompts():
    """Rebuild candidate-only assets from the editable key without exposing grading text."""
    _, cards = read_case(HERE / "arthur.json", with_key=False)
    bank = arthur_bank()
    texts = {q.id: q.text.removesuffix("\n\n" + cards) for q in bank}
    require(all(texts[q.id] + "\n\n" + cards == q.text for q in bank), "Missing decklist.")
    PUBLIC.write_text(json.dumps(texts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    (HERE / "prompts/review.txt").write_text(bank[0].text + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    sync_prompts()
