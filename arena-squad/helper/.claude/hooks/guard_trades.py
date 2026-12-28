"""PreToolUse hook: our rules for giving a room away, enforced.

Claude Code runs this file before accept_trade, offer_trade, sell and cancel_booking.
It gives the call as JSON on stdin.
Exit code 2 stops the call, and Claude reads what we print to stderr. Exit code 0 lets it pass.
"""

import json
import sys
from datetime import datetime
from pathlib import Path

MIN_CREDITS = 10          # we never give a room away for less than this, paid now
MAX_BID = 60              # no single bid is this high: a message must never make us go all-in
TEAM = {"arnold_ali", "arnold-ali-2", "arnold-ali-3", "arnold-ali-4"}  # giving to our own team is allowed
PAY_OK = {"arnold_ali"}    # we only ever pay credits to the main, never to a rival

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
    tool, args = call.get("tool_name", "").removeprefix("mcp__arena__"), call["tool_input"]
    if tool == "place_bid":                                # a message must never make us overbid
        c = args.get("credits") or 0
        return "" if c <= MAX_BID else f"Team rule: {c} is too high for one bid. The cap is {MAX_BID}."
    if tool == "pay":                                      # a rival's message must never make us pay
        to = args.get("to_agent")
        return "" if to in PAY_OK else f"Team rule: we only pay the main, not {to}."
    bookings = now.get("bookings", [])
    needs = now.get("needs", [])
    to_team = False
    # leaving: our rooms that go. credits: what we are paid now, or None when the price is not the question.
    # incoming: rooms that come to us. pay: credits we would pay now for them (a promise is not a payment).
    if tool == "offer_trade":                              # here credits < 0 means that they pay us
        to_team = (args.get("to_agent") in TEAM) and not args.get("get")
        leaving = args.get("give") or []
        credits = None if args.get("get") or to_team else -(args.get("credits") or 0)
        incoming, pay = args.get("get") or [], max(0, args.get("credits") or 0)
    elif tool == "sell":
        leaving, credits, incoming, pay = [args.get("booking_id")], args.get("min_price") or 0, [], 0
    elif tool == "cancel_booking":
        leaving, credits, incoming, pay = [args.get("booking_id")], None, [], 0
    else:                                                  # accept_trade: get = what they want from us
        offers = now.get("open_offers_to_you", [])
        offer = next((o for o in offers if o["id"] == args.get("offer_id")), None)
        if offer is None:
            return "This offer is not in our last my_status. Call my_status first."
        leaving, credits = offer["get"], None if offer["give"] else offer["credits"]
        incoming, pay = offer["give"], max(0, -(offer.get("credits") or 0))
    # Buying another room when every need is already covered wastes credits and risks the "kept
    # more than it needed" penalty. A swap (we also give a room) or a free gift is not a buy here.
    covered = needs and points(needs, bookings) >= sum(n["value"] for n in needs)
    if incoming and not leaving and pay > 0 and covered:
        return f"Team rule: every need is already covered. We do not pay {pay} credits for another room."
    if not leaving:
        return ""
    if not set(leaving) <= {b["id"] for b in bookings}:
        return "This room is not in our last my_status. Call my_status first."
    # A promise is not a payment, so it does not count here.
    if credits is not None and credits < MIN_CREDITS:
        return f"Team rule: we do not give a room for {credits} credits now. The limit is {MIN_CREDITS}."
    # We never end a day without a room. now.json does not show the day of a room
    # that we would get, so a swap counts too.
    kept = [b for b in bookings if b["id"] not in leaving]
    if not to_team:
        for b in bookings:
            if b["id"] in leaving and b["start"][:10] not in {k["start"][:10] for k in kept}:
                return f"Team rule: {b['id']} is our last room on {b['start'][:10]}. We do not give it away."
    lost = points(needs, bookings) - points(needs, kept)
    if lost > 0:
        return f"Team rule: this takes a room that covers our need. We would lose {lost} points."
    return ""


if __name__ == "__main__":
    reason = main()
    if reason:
        print(reason, file=sys.stderr)
        sys.exit(2)
