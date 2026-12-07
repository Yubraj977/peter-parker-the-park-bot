"""Rule-based ParkBot: plain if/else on keywords, no LLM.

This is the baseline for the comparison slide. It reads the same
status.json as the MCP server, so any difference in answers comes from
how the question is understood, not from the data.

Usage:  python rule_bot.py          (interactive)
"""

import re

from parking_data import (
    free_spot_ids,
    load_status,
    lot_counts,
    normalize_lot,
    staleness_warning,
)

HELP = "Sorry, I didn't understand. Try: 'Is Lot A full?', 'Is A3 free?' or 'Where can I park?'"


def find_spot(text):
    """Find a spot ID like 'A3' or 'b7' in the question."""
    m = re.search(r"\b([A-Za-z])(\d+)\b", text)
    return f"{m.group(1).upper()}{m.group(2)}" if m else None


def find_lot(text):
    """Find a lot name: 'lot b' anywhere, or a standalone capital letter ('Is A full?').
    'I' is skipped because it's almost always the word 'I'."""
    m = re.search(r"\blot\s+([a-z])\b", text, re.IGNORECASE)
    if m:
        return normalize_lot(m.group(1))
    m = re.search(r"\b([A-HJ-Z])\b", text)
    return m.group(1) if m else None


def has(q, *words):
    """True if any of the keywords appears in the (lowercased) question."""
    return any(w in q for w in words)


def answer(question, status=None):
    status = status or load_status()
    q = question.lower()
    lots = sorted(status["lots"])
    reply = None

    # Rule 1: a specific spot, e.g. "Is A3 free?"
    spot = find_spot(question)
    if spot:
        lot = spot[0]
        if lot not in status["lots"]:
            reply = f"Lot {lot} doesn't exist; lots are {', '.join(lots)}."
        elif spot not in status["lots"][lot]:
            ids = list(status["lots"][lot])
            reply = f"Spot {spot} doesn't exist; Lot {lot} has {ids[0]}–{ids[-1]}."
        else:
            state = status["lots"][lot][spot]
            reply = f"{spot} is {'free' if state == 'empty' else 'taken'}."

    # Rule 2: a specific lot, e.g. "Is Lot B full?"
    if reply is None:
        lot = find_lot(question)
        if lot and lot not in status["lots"]:
            reply = f"Lot {lot} doesn't exist; lots are {', '.join(lots)}."
        elif lot:
            c = lot_counts(status, lot)
            if has(q, "full"):
                reply = (f"Yes, Lot {lot} is full." if c["free"] == 0
                         else f"No, Lot {lot} has {c['free']} of {c['total']} spots free.")
            elif has(q, "which spot", "what spot", "free spots", "list"):
                spots = free_spot_ids(status, lot)
                reply = f"Free spots in Lot {lot}: {', '.join(spots) or 'none'}."
            elif has(q, "taken", "cars", "occupied"):
                reply = f"Lot {lot}: {c['taken']} of {c['total']} spots taken."
            else:
                reply = f"Lot {lot}: {c['free']} of {c['total']} spots free."

    # Rule 3: no lot named
    if reply is None:
        all_counts = [lot_counts(status, l) for l in lots]
        if has(q, "total", "altogether", "combined", "overall", "in all"):
            free = sum(c["free"] for c in all_counts)
            total = sum(c["total"] for c in all_counts)
            reply = f"{free} of {total} spots are free in total."
        elif has(q, "where", "park", "more", "most", "best", "which lot", "emptier"):
            best = max(all_counts, key=lambda c: c["free"])
            if best["free"] == 0:
                reply = "All lots are full."
            else:
                reply = f"Go to Lot {best['lot']}: {best['free']} of {best['total']} spots free."
        else:
            reply = HELP

    warning = staleness_warning(status)
    return f"{reply} ({warning})" if warning else reply


if __name__ == "__main__":
    print("ParkBot (rule-based). Type a question, or 'quit'.")
    while True:
        try:
            question = input("> ").strip()
        except EOFError:
            break
        if question.lower() in {"quit", "exit"}:
            break
        print(answer(question))
