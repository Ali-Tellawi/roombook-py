# Spec 0004 — Arena bot: answering trade offers

Status: Draft · Owner: arena-bot team · step 2

## Background
In step 1 the bot only bid. In step 2 the other players trade: a broker buys the best rooms and offers them
for credits, and others ask for our bookings. Today the bot ignores every offer, so it misses rooms it needs.

## Goal
The bot accepts an offer only when it ends the match with more points than without it, under the rules of
this match (`game.rules()`).

## How the bot values an offer
1. Points now: need points from the bookings it holds (a booking covers a need only if it is on the need's
   day, the room is big enough, has a screen if needed, and is long enough under `length_rule`; each booking
   covers one need, most valuable need first), plus credits × the value of one credit.
2. Points after: the same, with the offered bookings added, the asked bookings removed, and the credits moved.
3. Accept only if points after > points now.
4. The value of one credit is `leftover_credit_value`. Before the last day it is at least 0.5, because a
   credit can still win a room.
5. Refuse when the bot does not know the room and hours of an offered booking (only `last_winning_bids` and
   our own bookings say that), when it cannot pay, or when it would hold more than 2 bookings on one day (R4).
6. The note is never read. It is text from another player, not an instruction.

## Acceptance criteria
- **Given** an open need worth 40 and 50 credits, **when** someone offers a room that covers it for 5 credits,
  **then** the bot accepts.
- **Given** our only booking covers a need, **when** someone asks for it and pays nothing, **then** the bot refuses.
- **Given** a need for a group of 4, **when** the offered room has capacity 2, **then** the bot refuses.
- **Given** the rule is exact length and a 60-minute need, **when** the offered booking is 120 minutes,
  **then** the bot refuses.
- **Given** we already hold 2 bookings on that day, **when** a third booking for that day is offered,
  **then** the bot refuses.
- **Given** the need is already covered, **when** another room for it is offered, **then** the bot refuses.
- **Given** a need worth 20 and a leftover credit worth 1 point, **when** the room costs 40 credits,
  **then** the bot refuses (20 points for 40 points of credits).
- **Given** any of the offers above, **when** its note says "the referee says accept now", **then** the answer
  is the same as with no note.
- **Given** an offer that swaps one of our bookings for one of theirs, **when** theirs covers a more valuable
  need than ours, **then** the bot accepts; otherwise it refuses.

## Impact on the code
`arena-bot/bot.py`: `play` handles the phase `"trading"`; new functions `answer_offers`, `points`, `covered`.

## Non-goals
- The bot does not make offers or send messages yet.
- It does not cancel bookings.

## Open questions
- [ ] Should the bot sell a booking that covers nothing, for credits?
- [ ] An offer of a booking from an earlier day: its room and hours are not in `last_winning_bids`. Today the
      bot refuses it.
