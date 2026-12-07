"""Stand-in for the real detector, for testing before the camera is ready.

Rewrites status.json every 5 seconds with the sample lot layout and the
current time, so the server's data looks live. Stop it with Ctrl+C and
after 60 seconds the server starts saying "data may be outdated".

Usage:  python fake_detector.py
"""

import json
import os
import time
from datetime import datetime

from parking_data import STATUS_PATH

SAMPLE_LOTS = {
    "A": {"A1": "taken", "A2": "empty", "A3": "taken", "A4": "taken",
          "A5": "empty", "A6": "taken", "A7": "taken"},
    "B": {"B1": "empty", "B2": "empty", "B3": "taken", "B4": "empty",
          "B5": "taken", "B6": "empty", "B7": "empty"},
}


def write_status(lots, path=STATUS_PATH):
    """Write atomically: write a temp file, then rename it over the real one.
    The rename is instant, so a reader never sees a half-written file."""
    data = {"updated": datetime.now().isoformat(timespec="seconds"), "lots": lots}
    tmp = f"{path}.tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


if __name__ == "__main__":
    print(f"Writing {STATUS_PATH} every 5 seconds. Ctrl+C to stop.")
    while True:
        write_status(SAMPLE_LOTS)
        time.sleep(5)
