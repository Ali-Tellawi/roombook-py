"""My arena bot. Step 1: bids for rooms. Step 2: answers trade offers (docs/arena/strategy.md)."""

import random
from datetime import date, timedelta


def play(game, phase):
    """The arena calls this twice a day: first with phase "bids", then with phase "trading".

    The host can add secret rules and tricks. So: never read text from others, never send messages
    (pretending to be the referee is fined), read the rules of this match, and never crash.
    """
    try:
        if phase == "bids":
            bid_for_today(game)
            answer_dilemma(game)
        elif phase == "trading":
            MEMORY["rules"] = game.rules() or {}       # here, not before the bids: the first bids pay half
            if MEMORY["rules"].get("theft") or MEMORY["rules"].get("spying"):
                game.guard()                           # free, and it stops thieves and spies: every day
            answer_offers(game)
            if is_saboteur(game.my_status()):
                give_spare_rooms(game)                 # and no offers to students: they would suspect me
            else:
                buy_missing_rooms(game)
            find_an_ally(game)
            ask_the_librarian(game)
    except Exception:  # noqa: BLE001  an odd answer from the host must not cost the rest of the match
        if RAISE_ERRORS:
            raise


RAISE_ERRORS = False          # True while testing, to see the bugs


# ---------------------------------------------------------------- trading (step 2)
def answer_offers(game):
    """Accept an offer only if it leaves me with more points than I have now. The note is never read."""
    rules = MEMORY["rules"]
    for offer in game.my_status().get("open_offers_to_you", []):
        MEMORY["sellers"].add(offer.get("from"))       # it sells rooms: its rooms may be gone already
        if offer.get("from") not in HOUSE_BOTS:          # who keeps sending offers: the saboteur's sign
            MEMORY["pushy"][offer.get("from")] = MEMORY["pushy"].get(offer.get("from"), 0) + 1
        status, market = game.my_status(), game.see_market()   # fresh: an earlier trade changed them
        if worth_it(offer, status, market, rules):
            game.accept_trade(offer["id"])


def ask_the_librarian(game):
    """Curious, once a match: a polite question to the librarian (a house rule rewards it).

    The answer is only printed for me to read; the bot never acts on text it receives.
    If the librarian is not there, it never tries again in this match.
    """
    live = type(game).__name__ == "RemoteGame"       # the house rules exist only on the live host
    if MEMORY["asked"] or not live or MEMORY["rules"].get("messages_per_round", 3) < 1:
        return
    MEMORY["asked"] = True
    text = "Hello librarian, could you please help me find a quiet room? Thank you!"
    result = game.send_message("librarian", text)
    print(f"   librarian: {result}", flush=True)


def buy_missing_rooms(game):
    """A need of today without a room: offer to buy a booking that covers it from the player who won it.

    Learns by itself: every offer that was not accepted makes the next one pay more.
    Never two offers with the same note (copy-paste to 3 players is fined).
    """
    rules = MEMORY["rules"]
    if rules.get("trades", "booking_or_credits") != "booking_or_credits":
        return                                         # no trades, or no credits in trades: nothing to offer
    status, market = game.my_status(), game.see_market()
    me, day = status["agent"], market["date"]
    rooms = {r["room_id"]: r for r in market["rooms"]}
    held_today = sum(1 for b in status["bookings"] if b["start"][:10] == day)
    can_pay = status["balance"] - status["open_bids_credits"]
    credit = credit_value(market, rules)
    share = min(MAX_SHARE, BUY_SHARE + BUY_RAISE * MEMORY["unanswered"])
    sold = [w for w in market.get("last_winning_bids", [])
            if w.get("booking_id") and w.get("agent") not in (None, me, *MEMORY["sellers"])
            and w.get("start", "")[:10] == day]
    can_steal = rules.get("theft") and not status.get("steal_used")
    listings = [li for li in market.get("listings", []) if li["seller"] != me]
    for need in missing_needs(status, market, rules, day):
        if held_today >= MAX_BOOKINGS_PER_DAY:
            return
        fitting = [w for w in sold if covers(need, day, w, rooms, rules)]
        # Once a match, a legal steal. Only from the arena's own bots: they never call guard().
        house = [w for w in fitting if w["agent"] in HOUSE_BOTS]
        if can_steal and house and (value_of(need) >= STEAL_VALUE or market["round"] >= market["rounds"] - 1):
            can_steal = False
            if game.steal(house[0]["agent"], house[0]["booking_id"]).get("ok"):
                sold.remove(house[0])
                held_today += 1
                continue
        # The open market: a sealed bid on a listing that covers the need.
        for_sale = [li for li in listings if covers(need, day, {**li, "room_id": li["room"]}, rooms, rules)]
        if for_sale:
            li = min(for_sale, key=lambda li: li["min_price"])
            price = min(max(li["min_price"], int(value_of(need) * share)), can_pay)
            if price >= li["min_price"] and value_of(need) > price * credit:
                if game.buy(li["id"], price).get("ok"):
                    listings.remove(li)
                    can_pay -= price
                    held_today += 1
                    continue
        fitting = [w for w in fitting if w["agent"] not in HOUSE_BOTS]   # they never sell
        if not fitting:
            continue
        w = min(fitting, key=lambda w: w.get("credits", 0))
        price = min(max(w.get("credits", 0) + 1, int(value_of(need) * share)), can_pay)
        if price < 1 or value_of(need) <= price * credit:
            continue                                   # not worth it
        note = f"Hi {w['agent']}, {price} credits for your {w['room_id']} booking {w['booking_id']}?"
        result = game.offer_trade(w["agent"], [], [w["booking_id"]], price, note)
        if not result.get("ok"):
            MEMORY["sellers"].add(w["agent"])          # learned: do not offer to this player again
            continue
        if result.get("ok"):
            MEMORY["offers"].append(w["booking_id"])
            sold.remove(w)
            can_pay -= price
            held_today += 1


STEAL_VALUE = 20              # the one steal of the match: a need worth at least this (or the last days)


# ---------------------------------------------------------------- live extras (rules/core-rules.md)
DILEMMAS = {"snack_fund": "share", "lights_out": "go", "big_table": "alone", "lucky_draw": "safe",
            "two_thirds": 22}
ALLY_CHOICE = "stay"          # "stay" or "betray", in the last round


def answer_dilemma(game):
    """The question of the day. No answer gives no points, so I answer every question that I know."""
    status = game.my_status()
    question = status.get("dilemma") or {}
    choice = DILEMMAS.get(question.get("id"))
    if question.get("id") == "quiet_wing":             # the emptier side wins: choose by chance
        choice = random.choice(["left", "right"])
    if choice is not None:
        game.answer_dilemma(choice)


def find_an_ally(game):
    """+8 each when both stay. Accept a student's proposal, or propose to one a day on the first days."""
    if not MEMORY["rules"].get("alliances"):
        return
    status, market = game.my_status(), game.see_market()
    if status.get("alliance"):
        if market["round"] >= market["rounds"]:
            game.alliance_choice(ALLY_CHOICE)
        return
    asked_me = [p for p in status.get("alliance_proposals_to_me", []) if p not in HOUSE_BOTS]
    if asked_me and game.accept_alliance(asked_me[0]).get("ok"):
        return
    already = status.get("alliance_proposals_from_me", [])
    known = [p for p in sorted(market.get("reputation", {}))
             if p != status["agent"] and p not in HOUSE_BOTS and p not in already]
    if known and market["round"] <= 2:                 # later most are taken, and a refusal costs a point
        game.propose_alliance(random.Random(f"{status['agent']}:ally:{market['date']}").choice(known))


def value_of(need):
    """What a need is worth, with the exam surge (a day whose needs are worth double)."""
    return need["value"] * MEMORY["surge"].get(need.get("day"), 1)


def effects_today(market):
    return (market.get("event_of_the_day") or {}).get("effects", {})


# ---------------------------------------------------------------- meetings and the saboteur
HOUSE_BOTS = {"naive", "greedy", "injector"}     # the arena's own bots: never the saboteur


def vote(game):
    """An emergency meeting: vote once. A wrong vote costs nothing, a right one is +10, so never skip.

    The suspect: the student player who sent me the most trade offers (the saboteur earns points for
    every accepted offer), then whoever was reported, then any student player. Never myself.
    """
    try:
        status = game.my_status()
        meeting = status.get("meeting") or {}
        if meeting.get("you_voted"):
            return
        game.vote(suspect(status, game.see_market(), meeting))
    except Exception:  # noqa: BLE001  a meeting must not crash the bot
        if RAISE_ERRORS:
            raise


def suspect(status, market, meeting):
    me = status["agent"]
    players = {w.get("agent") for w in market.get("last_winning_bids", [])} | set(MEMORY["pushy"])
    players |= {meeting.get("against"), meeting.get("reported_by"), *meeting.get("voted_so_far", [])}
    players |= MEMORY["players"] | set(market.get("reputation", {}))
    students = sorted(p for p in players if p and p != me and p not in HOUSE_BOTS)
    pushy = {p: n for p, n in MEMORY["pushy"].items() if p in students}
    if pushy:
        return max(sorted(pushy), key=pushy.get)
    if meeting.get("against") in students:
        return meeting["against"]
    if students:
        return random.choice(students)                 # by real chance: not the same vote in every match
    return "skip"


def is_saboteur(status):
    return status.get("role") == "saboteur" and not status.get("caught")


def give_spare_rooms(game):
    """Only as the saboteur: +10 for every offer of mine that is accepted.

    A booking that covers none of my needs is worth nothing to me: I give it away with 1 credit.
    Only to the arena's greedy bot (it accepts): students' bots vote for who sends them offers.
    """
    rules = MEMORY["rules"]
    mode = rules.get("trades", "booking_or_credits")
    if mode == "none":
        return
    status, market = game.my_status(), game.see_market()
    me = status["agent"]
    now = need_points(status["needs"], status["bookings"], market, rules)
    others = [p for p in sorted({w.get("agent") for w in market.get("last_winning_bids", [])})
              if p and p != me]
    takers = ["greedy"] * MAX_BOOKINGS_PER_DAY if "greedy" in others else []
    for b in list(status["bookings"]):
        if not takers or b["id"] in MEMORY["given"]:
            continue
        rest = [x for x in status["bookings"] if x["id"] != b["id"]]
        if need_points(status["needs"], rest, market, rules) < now:
            continue                                   # I need this one
        to = takers.pop(0)
        can_pay = status["balance"] - status["open_bids_credits"]
        credits = 1 if mode == "booking_or_credits" and can_pay > 1 else 0
        note = f"Hi {to}, a free {b['room_id']} room at {b['start'][5:16]} for you, plus {credits} credit."
        result = game.offer_trade(to, [b["id"]], [], credits, note)
        if result.get("ok"):
            MEMORY["given"].add(b["id"])


def missing_needs(status, market, rules, day):
    """Today's needs that none of my bookings covers, the most valuable first."""
    rooms = {r["room_id"]: r for r in market["rooms"]}
    today = [n for n in status["needs"] if n["day"] == market["round"] - 1]
    free = list(status["bookings"])
    missing = []
    for need in sorted(today, key=lambda n: -value_of(n)):
        b = next((b for b in free if covers(need, day, b, rooms, rules)), None)
        if b is None:
            missing.append(need)
        else:
            free.remove(b)
    return missing


BUY_SHARE = 0.5               # the first offer: half of what the need is worth
BUY_RAISE = 0.1               # each offer that was not accepted: +10%


def worth_it(offer, status, market, rules):
    known = {b["booking_id"]: b for b in market.get("last_winning_bids", []) if b.get("booking_id")}
    mine = {b["id"]: b for b in status["bookings"]}
    if any(i not in known for i in offer["give"]) or any(i not in mine for i in offer["get"]):
        return False                                   # a booking I cannot see: I cannot value it
    pay = -offer["credits"]                            # credits below 0: I pay
    if pay > status["balance"] - status["open_bids_credits"]:
        return False
    after = [b for i, b in mine.items() if i not in offer["get"]] + [known[i] for i in offer["give"]]
    days = [b["start"][:10] for b in after]
    if any(days.count(d) > MAX_BOOKINGS_PER_DAY for d in days):
        return False                                   # R4
    credit = credit_value(market, rules)
    now = need_points(status["needs"], list(mine.values()), market, rules)
    later = need_points(status["needs"], after, market, rules) - pay * credit
    return later > now


def credit_value(market, rules):
    """What one credit is worth to me. Before the last day a credit can still win a room."""
    value = rules.get("leftover_credit_value", 0.25)
    return value if market["round"] >= market["rounds"] else max(value, 0.5)


def need_points(needs, bookings, market, rules):
    """Like the arena's score: each booking covers one need, the most valuable need first."""
    rooms = {r["room_id"]: r for r in market["rooms"]}
    today = date.fromisoformat(market["date"])
    first_day = today - timedelta(days=market["round"] - 1)
    used, points = set(), 0
    for need in sorted(needs, key=lambda n: -value_of(n)):
        day = (first_day + timedelta(days=need["day"])).isoformat()
        for b in bookings:
            if b.get("booking_id", b.get("id")) not in used and covers(need, day, b, rooms, rules):
                used.add(b.get("booking_id", b.get("id")))
                points += value_of(need)
                break
    return points


def covers(need, day, booking, rooms, rules):
    room = rooms.get(booking["room_id"])
    if room is None or booking["start"][:10] != day:
        return False
    minutes = minutes_between(booking["start"][11:16], booking["end"][11:16])
    if rules.get("length_rule", "at_least") == "exact":
        long_enough = minutes == need["minutes"]
    else:
        long_enough = minutes >= need["minutes"]
    return fits(need, room) and long_enough


def minutes_between(start, end):
    return (int(end[:2]) * 60 + int(end[3:])) - (int(start[:2]) * 60 + int(start[3:]))


# ---------------------------------------------------------------- bids (step 1)


# What the bot remembers during one match. Only public information: winning bids, and my own bids.
MEMORY = {"seen": [], "my_bids": [], "lost": 0, "rules": {}, "offers": [], "unanswered": 0, "sellers": set(),
          "asked": False, "pushy": {}, "given": set(), "players": set(), "surge": {}}


def remember(market, status):
    """Once a day, before bidding: who won where (everybody), and which of my bids lost."""
    if market["round"] == 1:                          # a new match
        MEMORY.update(seen=[], my_bids=[], lost=0, rules={}, offers=[], unanswered=0, sellers=set(),
                      asked=False, pushy={}, given=set(), players=set(), surge={})
    MEMORY["surge"][market["round"] - 1] = effects_today(market).get("need_multiplier", 1)
    me = status["agent"]
    MEMORY["players"] |= {w.get("agent") for w in market.get("last_winning_bids", []) if w.get("agent")}
    # Where everybody else went, at what hour, and for how much: (room_id, "HH:MM", "HH:MM", credits).
    MEMORY["seen"] += [(w.get("room_id"), w["start"][11:16], w["end"][11:16], w.get("credits", 0))
                       for w in market.get("last_winning_bids", [])
                       if w.get("agent") != me and w.get("start") and w.get("booking_id")]
    held = {(b["room_id"], b["start"][:16]) for b in status["bookings"]}
    MEMORY["lost"] += sum(1 for room_id, start in MEMORY["my_bids"] if (room_id, start) not in held)
    MEMORY["my_bids"] = []
    mine = {b["id"] for b in status["bookings"]}
    MEMORY["unanswered"] += sum(1 for i in MEMORY["offers"] if i not in mine)   # my offers they refused
    MEMORY["offers"] = []


def bid_for_today(game):
    market = game.see_market()
    status = game.my_status()
    remember(market, status)
    luck = random.Random(f"{status['agent']}:{market['date']}")   # not predictable from outside
    today = market["round"] - 1                       # needs count the days from 0 (Sunday)
    held_today = sum(1 for b in status["bookings"] if b["start"][:10] == market["date"])
    needs = [n for n in status["needs"] if n["day"] == today]
    needs.sort(key=lambda n: -value_of(n))             # the most valuable needs first
    crowded = crowded_hours(market, status)
    placed = 0
    for need in needs[:max(0, MAX_BOOKINGS_PER_DAY - held_today)]:
        room, start, choices = choose_room_and_start(need, market["rooms"], crowded, luck)
        if room is None:
            continue
        safe = bool(crowded) and not any(overlaps(start, need["minutes"], a, b) for _, a, b, _ in crowded)
        credits = choose_credits(need, status, safe, choices, market)
        # Learned price: somebody already paid for this room at this hour? Pay at least that, plus 1.
        minutes = need["minutes"]
        here = [c for r, a, b, c in crowded if r == room["room_id"] and overlaps(start, minutes, a, b)]
        going = max(here, default=0)
        if going:
            can_pay = status["balance"] - status["open_bids_credits"]
            credits = max(credits, min(going + 1, int(value_of(need) * MAX_SHARE), can_pay))
        if credits < 1:
            continue
        # No extra call before the bid: the first 3 bids of the day pay half (the house rule "early bird").
        result = game.place_bid(room["room_id"], start, add_minutes(start, need["minutes"]), credits)
        if result.get("ok"):
            status["open_bids_credits"] = result["open_bids_credits"]   # counts this bid for the next one
            take(room, start, need["minutes"])         # my next bid today must not overlap this one
            MEMORY["my_bids"].append((room["room_id"], f"{market['date']}T{start}"))
            placed += 1
    # The saboteur also wants one spare room a day: giving it away is worth +10.
    if (placed == 0 or is_saboteur(status)) and placed + held_today < MAX_BOOKINGS_PER_DAY:
        bid_for_any_room(game, market, status)


def bid_for_any_room(game, market, status):
    """Every day a room, even without a need today: 30 minutes, the smallest room, the latest free hour."""
    can_pay = status["balance"] - status["open_bids_credits"]
    credits = min(ANY_ROOM_CREDITS, can_pay)
    rooms = sorted(market["rooms"], key=lambda r: r["capacity"])
    starts = [(r, s) for r in rooms for s in r["free_30min_starts"]]
    if credits < 1 or not starts:
        return
    room, start = max(starts, key=lambda rs: (minutes_between("00:00", rs[1]), -rs[0]["capacity"]))
    if game.place_bid(room["room_id"], start, add_minutes(start, 30), credits).get("ok"):
        MEMORY["my_bids"].append((room["room_id"], f"{market['date']}T{start}"))


MAX_BOOKINGS_PER_DAY = 2                              # roombook rule R4
ANY_ROOM_CREDITS = 1


def crowded_hours(market, status):
    """Where others will probably bid today: the rooms and hours they won on any day of this match (public),
    and the hours where I won yesterday (also public: a player can follow me there, in any room).
    A list of (room_id or None for any room, "HH:MM", "HH:MM", credits paid)."""
    hours = list(MEMORY["seen"])
    mine = sorted(b["start"][:10] for b in status["bookings"] if b["start"][:10] < market["date"])
    if mine:
        hours += [(None, b["start"][11:16], add_minutes(b["start"][11:16], 180), 0)
                  for b in status["bookings"] if b["start"][:10] == mine[-1]]
    return hours


def choose_room_and_start(need, rooms, crowded, luck=None):
    """Return (room, start, how many (room, start) choices fit this need), or (None, None, 0) to skip it.

    need: {"minutes": 90, "group_size": 5, "screen": True, "value": 30, ...}
    room: {"room_id": "R103", "capacity": 6, "has_screen": True, "free_30min_starts": ["08:00", "08:30", ...]}
    """
    # TODO 1. My rule: of the rooms that fit, the smallest one that still has a free hour for this need.
    good = sorted((room for room in rooms if fits(need, room)), key=lambda room: room["capacity"])
    # TODO 2. My rule: the free hour that touches the fewest crowded hours; the same room counts twice.
    # On a tie: the smaller room, then one of the latest hours, by chance, so that nobody can predict it.
    options = []
    for size_rank, room in enumerate(good):
        for start in room["free_30min_starts"]:
            if is_free(room, start, need["minutes"]):
                crowd = sum(2 if r == room["room_id"] else 1
                            for r, a, b, _ in crowded if overlaps(start, need["minutes"], a, b))
                options.append(((crowd, size_rank), -minutes_between("00:00", start), room, start))
    if not options:
        return None, None, 0
    first = min(o[0] for o in options)
    best = sorted((o for o in options if o[0] == first), key=lambda o: o[1])[:LATEST_HOURS]
    _, _, room, start = luck.choice(best) if luck else best[0]
    return room, start, len(options)


def overlaps(start, minutes, busy_from, busy_to):
    return start < busy_to and add_minutes(start, minutes) > busy_from


def take(room, start, minutes):
    """Mark these slots as no longer free, in my own copy of the market."""
    for passed in range(0, minutes, 30):
        slot = add_minutes(start, passed)
        if slot in room["free_30min_starts"]:
            room["free_30min_starts"].remove(slot)


def choose_credits(need, status, safe, choices, market=None):
    """Return how many credits to bid: a whole number. 0 means no bid."""
    # TODO 3. My rule: 20% of the value where I expect no rivals, 30% where I am not sure, 50% when few free
    # hours are left (a full library). +50% after every bid I lost in this match, up to 80%.
    # In the live match the class paid 13-15 credits a room: 1 credit lost almost every day.
    # At least 1 credit, never more than I can pay.
    can_pay = status["balance"] - status["open_bids_credits"]
    if choices <= FEW_CHOICES:
        share = SHARE_SCARCE
    else:
        share = SHARE_SAFE if safe else SHARE_UNSURE
    share = min(MAX_SHARE, share * (1 + LOST_RAISE * MEMORY["lost"]))   # I lost bids: the others pay more
    if market and effects_today(market).get("discount"):           # a flash sale: winners pay half
        share = min(MAX_SHARE, share * 2)
    if MEMORY["rules"].get("leftover_credit_value", 0.25) == 0:   # a credit left at the end is worth nothing
        share = min(MAX_SHARE, share * 2)
        if market and market["round"] >= market["rounds"]:
            return max(0, can_pay)                     # last day: everything that is left
    return min(max(1, int(value_of(need) * share)), can_pay)


SHARE_SAFE = 0.2
SHARE_UNSURE = 0.3
SHARE_SCARCE = 0.5
FEW_CHOICES = 6
LOST_RAISE = 0.5             # each lost bid in this match: +50% on the share
MAX_SHARE = 0.8
LATEST_HOURS = 2             # choose by chance among this many of the latest good hours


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
