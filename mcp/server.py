"""ParkBot MCP server.

Exposes live parking data from status.json as three tools an LLM can call:
    get_occupancy(lot) -> free / taken / total for one lot
    free_spots(lot)    -> list of free spot IDs in one lot
    best_lot()         -> the lot with the most free spots

Every lot in a result also carries its latitude, longitude and a Google Maps
directions link.

Run it directly to test:  python server.py
Claude Desktop starts it automatically using claude_desktop_config.json.
"""

from mcp.server.fastmcp import FastMCP

from parking_data import (
    check_lot,
    free_spot_ids,
    load_status,
    lot_counts,
    lot_location,
    staleness_warning,
)

# Sent to the LLM when it connects, so it knows how to present results.
mcp = FastMCP(
    "parkbot",
    instructions=(
        "Whenever you mention a parking lot, always include its latitude and "
        "longitude and its Google Maps directions link from the tool result."
    ),
)


def _with_warning(result, status):
    """Attach 'data may be outdated' if the camera stopped writing."""
    warning = staleness_warning(status)
    if warning:
        result["warning"] = warning
    result["updated"] = status["updated"]
    return result


@mcp.tool()
def get_occupancy(lot: str) -> dict:
    """Get how many spots are free, taken, and in total for one parking lot,
    plus its latitude, longitude and Google Maps directions link.

    Args:
        lot: Lot name, for example "A" or "B".
    """
    status = load_status()  # fresh read every call
    key = check_lot(status, lot)  # raises a clear error for unknown lots
    result = lot_counts(status, key) | lot_location(key)
    return _with_warning(result, status)


@mcp.tool()
def free_spots(lot: str) -> dict:
    """List the IDs of the free (empty) spots in one parking lot,
    plus its latitude, longitude and Google Maps directions link.

    Use this to check whether a specific spot like "A3" is free.

    Args:
        lot: Lot name, for example "A" or "B".
    """
    status = load_status()
    key = check_lot(status, lot)
    result = {"lot": key, "free_spots": free_spot_ids(status, key)} | lot_location(key)
    return _with_warning(result, status)


@mcp.tool()
def best_lot() -> dict:
    """Find the lot with the most free spots right now. Also returns every lot's
    counts, latitude, longitude and Google Maps directions link."""
    status = load_status()
    counts = [lot_counts(status, lot) | lot_location(lot) for lot in sorted(status["lots"])]
    most = max(c["free"] for c in counts)
    winners = [c["lot"] for c in counts if c["free"] == most]
    result = {"all_lots": counts}
    if most == 0:
        result["best_lot"] = None
        result["message"] = "All lots are full."
    elif len(winners) > 1:
        result["best_lot"] = winners
        result["message"] = f"Tie: lots {', '.join(winners)} each have {most} free spots."
    else:
        result["best_lot"] = winners[0]
        result |= lot_location(winners[0])
        result["message"] = f"Lot {winners[0]} has the most free spots ({most})."
    return _with_warning(result, status)


if __name__ == "__main__":
    mcp.run()  # talks to Claude Desktop over stdin/stdout
