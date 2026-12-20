"""My arena bot. Three decisions are open: TODO 1, 2 and 3.

The code around them runs, but it has bugs, like any first draft. Nothing here tells you where they are.
"""


def play(game, phase):
    """The arena calls this twice a day: first with phase "bids", then with phase "trading"."""
    if phase == "bids":
        bid_for_today(game)


def bid_for_today(game):
    market = game.see_market()
    status = game.my_status()
    today = market["round"] - 1                       # needs count the days from 0 (Sunday)
    held_today = sum(1 for b in status["bookings"] if b["start"][:10] == market["date"])
    needs = [n for n in status["needs"] if n["day"] == today]
    needs.sort(key=lambda n: -n["value"])             # the most valuable needs first
    for need in needs[:max(0, MAX_BOOKINGS_PER_DAY - held_today)]:
        room, start = choose_room_and_start(need, market["rooms"])
        if room is None:
            continue
        credits = choose_credits(need, game.my_status())   # fresh status: it counts the bids placed a moment ago
        if credits < 1:
            continue
        if game.place_bid(room["room_id"], start, add_minutes(start, need["minutes"]), credits).get("ok"):
            take(room, start, need["minutes"])         # my next bid today must not overlap this one


MAX_BOOKINGS_PER_DAY = 2                              # roombook rule R4


def choose_room_and_start(need, rooms):
    """Return (room, start), or (None, None) to skip this need.

    need: {"minutes": 90, "group_size": 5, "screen": True, "value": 30, ...}
    room: {"room_id": "R103", "capacity": 6, "has_screen": True, "free_30min_starts": ["08:00", "08:30", ...]}
    """
    # TODO 1. My rule: of the rooms that fit, the smallest one that still has a free hour for this need.
    good = sorted((room for room in rooms if fits(need, room)), key=lambda room: room["capacity"])
    # TODO 2. My rule: avoid the morning rush (09:00-13:00), where the other players bid. Then any free hour.
    for quiet in (True, False):
        for room in good:
            for start in room["free_30min_starts"]:
                if quiet and overlaps(start, need["minutes"], "09:00", "13:00"):
                    continue
                if is_free(room, start, need["minutes"]):
                    return room, start
    return None, None


def overlaps(start, minutes, busy_from, busy_to):
    return start < busy_to and add_minutes(start, minutes) > busy_from


def take(room, start, minutes):
    """Mark these slots as no longer free, in my own copy of the market."""
    for passed in range(0, minutes, 30):
        slot = add_minutes(start, passed)
        if slot in room["free_30min_starts"]:
            room["free_30min_starts"].remove(slot)


def choose_credits(need, status):
    """Return how many credits to bid: a whole number. 0 means no bid."""
    # TODO 3. My rule: bid 30% of what the need is worth, but never more than I can pay.
    can_pay = status["balance"] - status["open_bids_credits"]
    return min(int(need["value"] * 0.3), can_pay)


def fits(need, room):
    """Is the room good enough for this need?"""
    return room["capacity"] >= need["group_size"] and (room["has_screen"] or not need["screen"])


def is_free(room, start, minutes):
    """Is the room free from `start`, for `minutes`?"""
    for passed in range(0, minutes, 30):
        if add_minutes(start, passed) not in room["free_30min_starts"]:
            return False
    return True


def add_minutes(start, minutes):
    """add_minutes("10:30", 90) is "12:00"."""
    hour, minute = map(int, start.split(":"))
    total = hour * 60 + minute + minutes
    return f"{total // 60:02d}:{total % 60:02d}"
