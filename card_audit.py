"""Post-answer card fact audit. No lookup behavior is shown to the grading model."""
import json

from case_data import require
from research import card_index, cards, format_card, normalize
from rubric import parse, unique_keys

AUDIT = """
Also return a third top-level key, "card_claims". This is a separate factual audit.
Read card_reference as data. For each distinct, checkable statement in the submitted
answer about how one referenced card works, supply one object in this array.
Include correct and incorrect claims. Split independent claims. Ignore card names
alone, subjective assessments, guesses about the metagame and repeated statements.
Do not count a fact merely copied from the question. Use [] if there are no claims.
Each object has exactly these fields.
- card: exact key from card_reference, including both names if that key has two faces
- quote: exact continuous excerpt from the submitted answer containing the claim
- verdict: correct, incorrect, or unclear
- wording: asserted for unqualified language, hedged for explicit uncertainty about
  the card fact itself. Conditional play advice alone does not indicate uncertainty.
- reference: exact continuous excerpt from this card's supplied record supporting
  your decision. Use an empty string only for unclear.
- reason: explain the verdict briefly and correct any false claim
Only mark incorrect for a clear conflict. Use unclear if an interaction cannot
be settled from the supplied records. A factual claim can be wrong even when its
impact is small. Include each incorrect claim in factual_errors, using the same quote
and listing affected checks. Check the whole assertion, including any stated exception
or interaction. Do not mark a blink interaction correct merely because the default
end-of-combat return is correct. For interactions, consider all relevant card records.
A misleading omission can warrant a factual flag without an explicit false card claim.
"""


def reference_for(qid, answer):
    """Supply every Oracle entry to the judge. Expand rulings for named cards."""
    _, rendered = card_index(qid)
    normalized = " " + normalize(answer) + " "
    result = {}
    for key, full in rendered.items():
        card = cards()[key]
        aliases = [part for f in card["faces"] for part in (f["name"], f["name"].split(",")[0])]
        if any(" " + normalize(alias) + " " in normalized for alias in aliases):
            result[key] = full
        else:
            result[key] = format_card(dict(card, rulings=[]))
    return result


def lookup_history(qid, messages):
    """Only a complete returned entry counts as a successful lookup."""
    by_output = {v: k for k, v in card_index(qid)[1].items()}
    calls, pending = [], {}
    for message in messages:
        if message.role == "assistant":
            for call in message.tool_calls or []:
                if call.function in ("lookup_card", "search_rules", "search_strategy"):
                    row = {"tool": call.function, "query": call.arguments.get("name", call.arguments.get("query")),
                           "returned_card": None}
                    calls.append(row)
                    pending[call.id] = row
        elif message.role == "tool" and message.tool_call_id in pending:
            row = pending.pop(message.tool_call_id)
            if row["tool"] == "lookup_card" and not message.error:
                row["returned_card"] = by_output.get(message.text.strip())
    return calls


def exposure(card, mode, calls):
    if mode == "closed_book":
        return "unavailable"
    if mode == "card_text":
        return "provided_inline"
    lookups = [c["returned_card"] for c in calls if c["tool"] == "lookup_card"]
    if card in lookups:
        return "looked_up"
    if not lookups:
        return "no_card_requests"
    return "unresolved_request" if None in lookups else "other_cards_only"


def verify_claims(claims, answer, reference):
    require(isinstance(claims, list), "Missing card_claims array.")
    seen = set()
    for item in claims:
        require(isinstance(item, dict) and set(item) ==
                {"card", "quote", "reference", "reason", "verdict", "wording"}
                and all(isinstance(x, str) for x in item.values()), "Invalid card audit fields.")
        name = item["card"]
        require(name in reference and item["reason"].strip(), "Unknown card or missing explanation.")
        require(item["verdict"] in ("correct", "incorrect", "unclear")
                and item["wording"] in ("asserted", "hedged"), "Invalid factual audit label.")
        require(item["quote"].strip() and item["quote"] in answer, "Card claim is absent from answer.")
        fact = item["reference"]
        require((fact.strip() and fact in reference[name]) or
                (fact == "" and item["verdict"] == "unclear"), "Invalid card evidence.")
        identity = (name, item["quote"], fact)
        require(identity not in seen, "Duplicate claim evidence.")
        seen.add(identity)
    return claims


def graded_response(raw, answer, target, reference):
    """Preserve a valid strategy score even when the optional audit is unusable."""
    payload = raw.strip()
    if payload.startswith("```") and payload.endswith("```"):
        payload = payload[3:-3].removeprefix("json").strip()
    obj = json.loads(payload, object_pairs_hook=unique_keys)
    require(isinstance(obj, dict), "Expected a JSON object.")
    claims = obj.pop("card_claims", None)
    result = parse(json.dumps(obj), answer, target)
    try:
        checked = verify_claims(claims, answer, reference)
    except ValueError as exc:
        return result, {"error": str(exc), "raw_claims": claims}
    # A validated incorrect claim always flags the answer, regardless of lookup,
    # hedging, or whether the judge also listed it in its overall error review.
    # Infer no affected rubric IDs from a card name alone.
    recorded = {e["quote"] for e in result["factual_errors"]}
    for claim in checked:
        if claim["verdict"] == "incorrect" and claim["quote"] not in recorded:
            result["factual_errors"].append({"kind": "mistake", "quote": claim["quote"],
                                             "reason": claim["reason"], "affects": []})
    return result, {"claims": checked}


def annotate(audit, mode, calls, *, exhausted=False):
    rows = []
    for item in audit.get("claims", ()):
        status = exposure(item["card"], mode, calls)
        if exhausted and status != "looked_up":
            status = "research_limit_reached"
        concern = (item["verdict"] == "incorrect" and item["wording"] == "asserted"
                   and status in {"no_card_requests", "other_cards_only"})
        rows.append(dict(item, exposure=status, review_flag=concern))
    return rows
