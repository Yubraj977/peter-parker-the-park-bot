"""Tests for the MCP tools and the rule bot. Run:  pytest -q"""

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import parking_data
import rule_bot
import server

LOTS = {
    "A": {"A1": "taken", "A2": "empty", "A3": "taken", "A4": "taken",
          "A5": "empty", "A6": "taken", "A7": "taken"},
    "B": {"B1": "empty", "B2": "empty", "B3": "taken", "B4": "empty",
          "B5": "taken", "B6": "empty", "B7": "empty"},
}


@pytest.fixture
def status_file(tmp_path, monkeypatch):
    """Write a status.json in a temp folder and point the code at it."""
    path = tmp_path / "status.json"

    def write(lots=LOTS, age_seconds=0):
        updated = (datetime.now() - timedelta(seconds=age_seconds)).isoformat(timespec="seconds")
        path.write_text(json.dumps({"updated": updated, "lots": lots}))

    monkeypatch.setattr(parking_data, "STATUS_PATH", path)
    write()
    return write


def test_get_occupancy(status_file):
    r = server.get_occupancy("B")
    assert (r["free"], r["taken"], r["total"]) == (5, 2, 7)
    assert "warning" not in r


def test_lot_name_variants(status_file):
    assert server.get_occupancy("lot a")["free"] == 2
    assert server.get_occupancy(" Lot A ")["free"] == 2


def test_free_spots(status_file):
    assert server.free_spots("A")["free_spots"] == ["A2", "A5"]


def test_best_lot(status_file):
    assert server.best_lot()["best_lot"] == "B"


def test_best_lot_tie_and_full(status_file):
    status_file(lots={"A": {"A1": "empty"}, "B": {"B1": "empty"}})
    assert server.best_lot()["best_lot"] == ["A", "B"]
    status_file(lots={"A": {"A1": "taken"}, "B": {"B1": "taken"}})
    assert server.best_lot()["best_lot"] is None


def test_location_in_every_tool(status_file):
    lat, lng = parking_data.LOT_LOCATIONS["B"]
    link = f"https://www.google.com/maps/dir/?api=1&destination={lat},{lng}"
    for r in (server.get_occupancy("B"), server.free_spots("B"), server.best_lot()):
        assert (r["latitude"], r["longitude"], r["directions"]) == (lat, lng, link)
    assert all("latitude" in c for c in server.best_lot()["all_lots"])


def test_unknown_lot(status_file):
    with pytest.raises(ValueError, match="Lot C doesn't exist; lots are A, B"):
        server.get_occupancy("C")


def test_fresh_read_every_call(status_file):
    assert server.get_occupancy("A")["free"] == 2
    status_file(lots={**LOTS, "A": {k: "empty" for k in LOTS["A"]}})
    assert server.get_occupancy("A")["free"] == 7  # no caching


def test_stale_warning(status_file):
    status_file(age_seconds=120)
    assert "outdated" in server.get_occupancy("A")["warning"]
    status_file(age_seconds=30)
    assert "warning" not in server.get_occupancy("A")


def test_rule_bot(status_file):
    assert rule_bot.answer("Is Lot B full?") == "No, Lot B has 5 of 7 spots free."
    assert rule_bot.answer("Is A3 free?") == "A3 is taken."
    assert rule_bot.answer("Where can I park?") == "Go to Lot B: 5 of 7 spots free."
    assert rule_bot.answer("How many spots are free in total?") == "7 of 14 spots are free in total."
    assert rule_bot.answer("Lot C?") == "Lot C doesn't exist; lots are A, B."
