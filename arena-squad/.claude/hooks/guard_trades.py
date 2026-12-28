"""PreToolUse hook: the team's rules for accept_trade, enforced. Three rules are here.

Claude Code runs this file before every accept_trade and gives it the call as JSON on stdin.
Exit code 2 stops the call, and Claude reads what we print to stderr. Exit code 0 lets it pass.
"""

import json
import sys
from datetime import datetime
from pathlib import Path

MIN_CREDITS = 10          # we never give a room away for less than this, paid now

# room: (capacity, has a screen). From data/rooms.json, because now.json gives only the room id.
ROOMS = {"R101": (4, True), "R102": (2, False), "R103": (6, True), "R201": (8, True),
         "R202": (4, False), "R203": (2, False), "R301": (10, True), "R302": (6, False)}


def covers(need: dict, booking: dict) -> bool:
    """Does this booking cover this need? A room that we do not know counts as a good one, to be safe."""
    start, end = datetime.fromisoformat(booking["start"]), datetime.fromisoformat(booking["end"])
    capacity, screen = ROOMS.get(booking["room_id"], (99, True))
    return ((start.weekday() + 1) % 7 == need["day"]  # the arena counts days from Sunday = 0
            and (end - start).total_seconds() / 60 >= need["minutes"]
            and capacity >= need["group_size"] and (screen or not need["screen"]))


def points(needs: list, bookings: list) -> int:
    """The most need points that these bookings can give. Each booking covers one need."""
    if not needs:
        return 0
    first, rest = needs[0], needs[1:]
    options = [first["value"] + points(rest, [b for b in bookings if b is not used])
               for used in bookings if covers(first, used)]
    return max([points(rest, bookings), *options])


def main() -> str:
    """The reason to stop the call, or "" to let it pass."""
    call = json.load(sys.stdin)
    try:  # the arena writes this file every time we call my_status
        now = json.loads((Path(call["cwd"]) / ".arena" / "now.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError):
        return "We do not know the terms of this offer. Call my_status first."
    offer_id = call["tool_input"].get("offer_id")
    offer = next((o for o in now.get("open_offers_to_you", []) if o["id"] == offer_id), None)
    if offer is None:
        return "This offer is not in our last my_status. Call my_status first."
    # get = what they want from us. credits > 0: what they pay us now. A promise is not a payment.
    if offer["get"] and not offer["give"] and offer["credits"] < MIN_CREDITS:
        return (f"Team rule: we do not give a room for {offer['credits']} credits now. "
                f"The limit is {MIN_CREDITS}.")
    # We never end a day without a room. now.json does not show the day of a room
    # that we would get, so a swap counts too.
    bookings = now.get("bookings", [])
    kept_days = {b["start"][:10] for b in bookings if b["id"] not in offer["get"]}
    for b in bookings:
        if b["id"] in offer["get"] and b["start"][:10] not in kept_days:
            return f"Team rule: {b['id']} is our last room on {b['start'][:10]}. We do not give it away."
    needs = now.get("needs", [])
    lost = points(needs, bookings) - points(needs, [b for b in bookings if b["id"] not in offer["get"]])
    if lost > 0:
        return f"Team rule: this trade takes a room that covers our need. We would lose {lost} points."
    return ""


if __name__ == "__main__":
    reason = main()
    if reason:
        print(reason, file=sys.stderr)
        sys.exit(2)
