"""Read-only retrieval. Every query is evaluated over a fixed in-memory index."""
from collections import Counter, defaultdict
from functools import cache
from hashlib import sha256
from math import log
import json
import re
import unicodedata

from case_data import HERE, read, require
from question_bank import SWAPS, names

REFS = HERE / "references"
CR = REFS / "MagicCompRules-20261106.txt"
DIGESTS = {
    "cards.json": "95b805e4c988cd4b3ccbfd8bb845682fd56eb06e0099c64375ba057940dc298a",
    "strategy.md": "74fab1df908ccc69f4b78d427e1858ad3777be6bc9319412b348b3450a92597a",
    CR.name: "524f5195a1e5f54bb13c735edf399ac717a4458e2713f398d1a3e6877186b829",
}
SNAPSHOT = "Scryfall 2026-12-23"
BASE = names(read(HERE / "arthur.txt"))


def verified(path):
    if not path.is_file() and path in (CR, REFS / "cards.json"):
        raise FileNotFoundError(
            "Local reference data missing. Run python prepare_references.py --rebuild-cards "
            "or use closed_book with prompts_only=true for a no-download preview."
        )
    raw = path.read_bytes()
    data = raw if path == CR else raw.replace(b"\r\n", b"\n")
    require(sha256(data).hexdigest() == DIGESTS[path.name], f"Reference checksum mismatch for {path.name}.")
    return data.decode("utf-8-sig").replace("\r\n", "\n")


def normalize(text):
    text = unicodedata.normalize("NFKD", text.casefold().replace("’", "'"))
    return " ".join(re.findall(r"[a-z0-9]+", "".join(c for c in text if not unicodedata.combining(c))))


def format_card(record):
    header = [record["name"], record["layout"], f"MV {record['mana_value']:g}",
              "identity " + ("".join(record["color_identity"]) or "colorless")]
    lines = [" | ".join(header)]
    for face in record["faces"]:
        bits = [face["name"]] if len(record["faces"]) > 1 else []
        bits += [face.get("mana_cost", ""), face["type_line"]]
        if "power" in face:
            bits.append(face["power"] + "/" + face["toughness"])
        for key in ("loyalty", "defense", "color_indicator"):
            if key in face:
                bits.append(f"{key} {face[key]}")
        lines += [" ".join(filter(None, bits)), face.get("oracle_text", "")]
    lines += [f"Ruling {date} ({source}) {text}" for date, source, text in record["rulings"]]
    return "\n".join(lines).strip()


@cache
def cards():
    records = json.loads(verified(REFS / "cards.json"))
    require(set(records) == set(BASE + sum(SWAPS.values(), ())), "Deck and reference pool differ.")
    return records


@cache
def card_index(qid):
    scope = BASE + SWAPS.get(qid, ())
    records = cards()
    exact = {normalize(k): k for k in scope}
    for k in scope:
        record = records[k]
        for alias in [record["name"], *(face["name"] for face in record["faces"])]:
            exact.setdefault(normalize(alias), k)
    return exact, {k: format_card(records[k]) for k in scope}


def card_lookup(qid, name):
    exact, entries = card_index(qid)
    if not isinstance(name, str) or len(name) > 200:
        return "Use a card name from this question."
    key = normalize(name)
    if key in exact:
        return entries[exact[key]]
    matches = {v for alias, v in exact.items() if len(key) >= 3 and alias.startswith(key + " ")}
    if len(matches) == 1:
        return entries[matches.pop()]
    if matches:
        return "Use a full name. Matches include " + ", ".join(sorted(matches)[:6]) + "."
    return "No such card in the list or this question's additions."


@cache
def appendix(qid):
    data = "\n\n".join(card_index(qid)[1].values())
    return (f"Reference appendix · {SNAPSHOT} · Oracle text and rulings\n"
            "Entries cover the original list and any proposed additions in this question.\n\n" + data)


STOP = set("a an and are as at be by can do does for from how i if in into is it of on or that the their "
           "then they this to when which who with would what you your".split())


def terms(text):
    return [w for w in normalize(text).split() if w not in STOP]


class Index:
    """Deterministic word search with BM25 ranking, phrase bonus and rule IDs."""
    def __init__(self, documents):
        self.documents = documents
        self.postings = defaultdict(list)
        self.lengths = {}
        self.phrases = {}
        for key, (title, text) in documents.items():
            self.phrases[key] = normalize(title + " " + text)
            words = terms((title + " ") * 2 + text)
            self.lengths[key] = len(words)
            for word, amount in Counter(words).items():
                self.postings[word].append((key, amount))
        self.average = sum(self.lengths.values()) / len(documents)

    def search(self, query):
        if not isinstance(query, str) or not query.strip() or len(query) > 300:
            return "Use 1 to 300 characters of keywords or a rule number."
        phrase = normalize(query)
        words = set(terms(query))
        scores = defaultdict(float)
        for word in sorted(words):
            postings = self.postings.get(word, ())
            factor = log((len(self.documents) + 1) / (len(postings) + 0.5))
            for key, amount in postings:
                penalty = 1.2 * (0.25 + 0.75 * self.lengths[key] / self.average)
                scores[key] += factor * amount * 2.2 / (amount + penalty)
        for key in scores:
            if len(words) >= 2 and phrase in self.phrases[key]:
                scores[key] += 8
        for code in re.findall(r"\b\d{3}(?:\.\d+[a-z]*)?\b", query.lower()):
            if code in self.documents:
                scores[code] += 1000
            elif "." not in code:
                for key in self.documents:
                    if key.startswith(code + "."):
                        scores[key] += 100
        top = sorted(scores, key=lambda k: -scores[k])[:5]
        if not top:
            return "No match in this local collection. Try different rules terms or strategy keywords."
        return "\n\n".join(self.documents[key][0] + "\n" + self.documents[key][1] for key in top)


@cache
def rules():
    text = verified(CR)
    docs = {}
    section = ""
    for line in text.splitlines():
        if re.match(r"^\d{3}\. ", line):
            section = line
        match = re.match(r"^(\d{3}\.\d+[a-z]*)\.? (.+)", line)
        if match:
            key = match[1]
            require(key not in docs, f"Duplicate rule {key}.")
            docs[key] = (f"CR {key} · {section}", match[2])
    require(len(docs) == 3183, "Unexpected number of rules.")
    return Index(docs)


@cache
def strategy():
    blocks = verified(REFS / "strategy.md").split("\n## ")[1:]
    docs = {}
    for block in blocks:
        header, body = block.split("\n\n", 1)
        docs[header] = ("Strategy · " + header, body.strip())
    require(len(docs) == 20, "Unexpected strategy reference count.")
    return Index(docs)
