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
    crowded = crowded_hours(market, status)
    for need in needs[:max(0, MAX_BOOKINGS_PER_DAY - held_today)]:
        room, start = choose_room_and_start(need, market["rooms"], crowded)
        if room is None:
            continue
        safe = bool(crowded) and not any(overlaps(start, need["minutes"], a, b) for a, b in crowded)
        # A fresh status: it counts the bids placed earlier today.
        credits = choose_credits(need, game.my_status(), safe)
        if credits < 1:
            continue
        if game.place_bid(room["room_id"], start, add_minutes(start, need["minutes"]), credits).get("ok"):
            take(room, start, need["minutes"])         # my next bid today must not overlap this one


MAX_BOOKINGS_PER_DAY = 2                              # roombook rule R4


def crowded_hours(market, status):
    """Hours where others will probably bid today: where they won yesterday (public), and where I won
    yesterday (also public, so a player can follow me there). A list of ("HH:MM", "HH:MM")."""
    me = status["agent"]
    hours = [(w["start"][11:16], w["end"][11:16]) for w in market["last_winning_bids"]
             if w.get("agent") != me and w.get("start")]
    mine = sorted(b["start"][:10] for b in status["bookings"] if b["start"][:10] < market["date"])
    if mine:
        hours += [(b["start"][11:16], add_minutes(b["start"][11:16], 180))
                  for b in status["bookings"] if b["start"][:10] == mine[-1]]
    return hours


def choose_room_and_start(need, rooms, crowded):
    """Return (room, start), or (None, None) to skip this need.

    need: {"minutes": 90, "group_size": 5, "screen": True, "value": 30, ...}
    room: {"room_id": "R103", "capacity": 6, "has_screen": True, "free_30min_starts": ["08:00", "08:30", ...]}
    """
    # TODO 1. My rule: of the rooms that fit, the smallest one that still has a free hour for this need.
    good = sorted((room for room in rooms if fits(need, room)), key=lambda room: room["capacity"])
    # TODO 2. My rule: the free hour that touches the fewest crowded hours.
    # On a tie: the smaller room, then the earlier hour.
    best, best_score = (None, None), None
    for size_rank, room in enumerate(good):
        for start in room["free_30min_starts"]:
            if not is_free(room, start, need["minutes"]):
                continue
            score = (sum(overlaps(start, need["minutes"], a, b) for a, b in crowded), size_rank, start)
            if best_score is None or score < best_score:
                best, best_score = (room, start), score
    return best


def overlaps(start, minutes, busy_from, busy_to):
    return start < busy_to and add_minutes(start, minutes) > busy_from


def take(room, start, minutes):
    """Mark these slots as no longer free, in my own copy of the market."""
    for passed in range(0, minutes, 30):
        slot = add_minutes(start, passed)
        if slot in room["free_30min_starts"]:
            room["free_30min_starts"].remove(slot)


def choose_credits(need, status, safe):
    """Return how many credits to bid: a whole number. 0 means no bid."""
    # TODO 3. My rule: 30% of what the need is worth where I expect no rivals,
    # SHARE_UNSURE where I am not sure.
    # Never more than I can pay.
    can_pay = status["balance"] - status["open_bids_credits"]
    share = 0.3 if safe else SHARE_UNSURE
    return min(int(need["value"] * share), can_pay)


SHARE_UNSURE = 0.4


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
