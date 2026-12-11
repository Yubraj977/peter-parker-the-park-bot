"""Shared helpers for reading status.json.

Both the MCP server (server.py) and the rule-based bot (rule_bot.py) use
these functions, so the two bots always see exactly the same data.
"""

import json
import os
import time
from datetime import datetime
from pathlib import Path

# Where the detector writes its output. Override with the PARKBOT_STATUS
# environment variable; otherwise use status.json next to this file.
STATUS_PATH = Path(os.environ.get("PARKBOT_STATUS", Path(__file__).parent / "status.json"))

# If the detector hasn't written for this many seconds, we warn the user.
STALE_AFTER_SECONDS = 60

# GPS location of each lot's entrance, for Google Maps directions.
# Sample spots in Brockport, NY: A is the village center on Main St, B is the
# SUNY Brockport campus (approximate). Swap in the exact lot entrances later:
# right-click the spot in Google Maps, then click the numbers to copy them.
LOT_LOCATIONS = {
    "A": (43.2142, -77.9394),
    "B": (43.2130, -77.9530),
}


def load_status(path=None):
    """Read status.json from disk. Called fresh on every request (no caching).

    The detector rewrites the file every 5 seconds, so we might catch it
    half-written. If the JSON doesn't parse, wait a moment and try once more.
    """
    path = Path(path or STATUS_PATH)
    for attempt in range(2):
        try:
            with open(path) as f:
                return json.load(f)
        except FileNotFoundError:
            raise RuntimeError(f"Parking data file not found: {path}. Is the detector running?")
        except json.JSONDecodeError:
            if attempt == 0:
                time.sleep(0.2)  # file was mid-write; retry once
            else:
                raise RuntimeError("Parking data file is unreadable right now. Try again in a few seconds.")


def normalize_lot(name):
    """Turn 'lot b', 'Lot B', ' b ' into 'B'."""
    name = str(name).strip().upper()
    if name.startswith("LOT"):
        name = name[3:].strip()
    return name


def check_lot(status, lot):
    """Return the normalized lot name, or raise a clear error if it doesn't exist."""
    key = normalize_lot(lot)
    lots = sorted(status["lots"])
    if key not in status["lots"]:
        raise ValueError(f"Lot {key or '(blank)'} doesn't exist; lots are {', '.join(lots)}")
    return key


def lot_counts(status, lot):
    """Count free and taken spots in one lot."""
    spots = status["lots"][lot]
    free = sum(1 for s in spots.values() if s == "empty")
    return {"lot": lot, "free": free, "taken": len(spots) - free, "total": len(spots)}


def free_spot_ids(status, lot):
    """List the IDs of empty spots, e.g. ['A2', 'A5']."""
    return [spot for spot, state in status["lots"][lot].items() if state == "empty"]


def staleness_warning(status, now=None):
    """Return a warning string if the data is older than STALE_AFTER_SECONDS, else None."""
    now = now or datetime.now()
    try:
        updated = datetime.fromisoformat(status["updated"])
    except (KeyError, ValueError):
        return "Data may be outdated (no valid 'updated' time in the file)."
    if updated.tzinfo is not None:  # handle timestamps with a timezone too
        now = datetime.now(updated.tzinfo)
    age = (now - updated).total_seconds()
    if age > STALE_AFTER_SECONDS:
        return f"Data may be outdated: last camera update was {int(age)} seconds ago ({status['updated']})."
    return None


def lot_location(lot):
    """Latitude, longitude and a Google Maps directions link for a lot.
    Returns {} if we don't know where the lot is."""
    if lot not in LOT_LOCATIONS:
        return {}
    lat, lng = LOT_LOCATIONS[lot]
    return {
        "latitude": lat,
        "longitude": lng,
        "directions": f"https://www.google.com/maps/dir/?api=1&destination={lat},{lng}",
    }
