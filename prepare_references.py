"""Maintainer utility. Fetch a pinned public rules file or rebuild the fixed card extract."""
import argparse
import gzip
import hashlib
import io
import json
import urllib.request
from pathlib import Path

from case_data import HERE, read, require
from question_bank import SWAPS, names

REFS = HERE / "references"
CR_PATH = REFS / "MagicCompRules-20261106.txt"
CARD_PATH = REFS / "cards.json"
SOURCES = {
    "cr": ("https://media.wizards.com/2026/downloads/MagicCompRules%2020261106.txt",
           "524f5195a1e5f54bb13c735edf399ac717a4458e2713f398d1a3e6877186b829"),
    "oracle_cards": ("https://data.scryfall.io/oracle-cards/oracle-cards-20261223100210.jsonl.gz",
                     "635baea38e72069397a7a281e4f9e946b64ff2215aef3ca2cee6f004c96536f9"),
    "rulings": ("https://data.scryfall.io/rulings/rulings-20261223100033.jsonl.gz",
                "bcb95a7fcfeadde490ad739be3be61bb17db06da2b7f947927b01c59e203ba25"),
}


def pinned_blob(key, source_dir):
    url, expected = SOURCES[key]
    if source_dir:
        data = (source_dir / key).read_bytes()
    else:
        request = urllib.request.Request(url, headers={
            "User-Agent": "mtg-commander-eval/0.6.1 (reference preparation)",
            "Accept": "*/*", "Accept-Encoding": "identity"})
        with urllib.request.urlopen(request, timeout=120) as response:
            data = response.read()
    require(hashlib.sha256(data).hexdigest() == expected, f"{key} failed its snapshot checksum.")
    return data


def records(name, source_dir):
    with gzip.open(io.BytesIO(pinned_blob(name, source_dir))) as stream:
        for line in stream:
            yield json.loads(line)


def extract_cards(source_dir):
    wanted = names(read(HERE / "arthur.txt")) + sum(SWAPS.values(), ())
    aliases = {name.replace(" / ", " // "): name for name in wanted}
    result = {}
    fields = ("name", "mana_cost", "type_line", "oracle_text", "power", "toughness",
              "loyalty", "defense", "color_indicator")
    for card in records("oracle_cards", source_dir):
        if card["layout"] in ("art_series", "token", "double_faced_token", "emblem"):
            continue
        alias = aliases.get(card["name"])
        if card["name"].startswith("King T'Challa // "):
            alias = "King T'Challa"
        if not alias:
            continue
        require(alias not in result, f"Ambiguous card {alias}.")
        faces = card.get("card_faces", [card])
        result[alias] = {
            "oracle_id": card["oracle_id"], "name": card["name"], "layout": card["layout"],
            "mana_value": card["cmc"], "color_identity": card["color_identity"],
            "faces": [{k: face[k] for k in fields if k in face} for face in faces],
            "rulings": [],
        }
    require(set(wanted) == set(result), f"Missing {set(wanted) - set(result)}.")
    by_id = {card["oracle_id"]: card for card in result.values()}
    for ruling in records("rulings", source_dir):
        if ruling["oracle_id"] in by_id:
            by_id[ruling["oracle_id"]]["rulings"].append(
                [ruling["published_at"], ruling["source"], ruling["comment"]])
    for card in result.values():
        card["rulings"].sort()
    return {k: result[k] for k in wanted}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, help="Offline raw inputs named cr, oracle_cards, rulings.")
    parser.add_argument("--rebuild-cards", action="store_true", help="Also build the local card subset from the pinned Scryfall files.")
    args = parser.parse_args()
    REFS.mkdir(exist_ok=True)
    if CR_PATH.is_file() and hashlib.sha256(CR_PATH.read_bytes()).hexdigest() == SOURCES["cr"][1]:
        print("Rules snapshot verified.")
    else:
        CR_PATH.write_bytes(pinned_blob("cr", args.source_dir))
        print("Installed verified rules snapshot.")
    if args.rebuild_cards:
        data = extract_cards(args.source_dir)
        from research import DIGESTS
        encoded = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        require(hashlib.sha256(encoded).hexdigest() == DIGESTS["cards.json"],
                "Rebuilt cards do not match the frozen snapshot.")
        CARD_PATH.write_bytes(encoded)
        print(f"{len(data)} card records, {sum(len(x['rulings']) for x in data.values())} rulings.")


if __name__ == "__main__":
    main()
