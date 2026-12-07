# Repo map: roombook

A CLI for booking study rooms at the Kinneret library. Standard library only at runtime.

## Folders
| Path | What's there |
| --- | --- |
| `src/roombook/` | The code: `cli.py` → `service.py` → `rules.py`, and `service.py` → `store.py` → `data/*.json`. `models.py` holds `Room` and `Booking`. |
| `tests/` | pytest. `conftest.py` gives a `service` fixture on `MemoryStore` and fixed dates (Dec 2026). |
| `data/` | `rooms.json`, `bookings.json`. Changed only through the CLI or tests (ADR 0001). |
| `docs/specs/` | Spec 0000: rules R1–R5. The source of truth. |
| `docs/adr/` | ADR 0001: why JSON files. |
| `docs/issues/` | Workshop bugs: 001 back-to-back, 002 Friday hours. |
| `docs/arena/` | Workshop rule sets. |
| `checkpoints/` | Patches for catching up in the workshop. |
| `notes/` | Our own notes (this file). |

## What happens on `roombook book ...` until the booking is saved
1. `pyproject.toml:12` maps the `roombook` command to `roombook.cli:main`.
2. `src/roombook/cli.py:50` `main()` parses the args (`build_parser`, line 22). Line 52 creates `BookingService(JsonStore("data"))`.
3. `src/roombook/cli.py:64-71` the `book` branch turns `--start`/`--end` into `datetime` and calls `svc.create_booking(...)`.
4. `src/roombook/service.py:37` `create_booking()`:
   - line 45 `self.room(room_id)` finds the room, or raises `UnknownRoom` (line 30).
   - line 46 `store.load_bookings()` reads `data/bookings.json` (`store.py:36`).
   - lines 47-54 build a `Booking` with an 8-character id from `uuid4`.
   - line 55 `validate_booking(...)` (`rules.py:45`) checks R1–R5 and returns a list of error codes.
   - lines 56-57: any error raises `BookingError(codes)`.
   - lines 58-59 append the booking and call `store.save_bookings(existing)`.
5. `src/roombook/store.py:42` `save_bookings()` turns each booking into a dict (`models.py:36` `to_dict`) and rewrites the whole `data/bookings.json` (line 46).
6. Back in `cli.py:72` it prints `Booked: <id> | ...`. On `BookingError`, `cli.py:75-78` prints each code with its message from `MESSAGES` and exits with code 2.

## Claim checked against the code
Claim: "back-to-back bookings (10:00–11:00, then 11:00–12:00) are allowed" (spec R3).
`rules.py:32` `overlaps()` uses half-open ranges (`a_start < b_end and b_start < a_end`). Running
`validate_booking` on that pair returns `[]`, so the claim holds in the current code.

## Where the code doesn't match the docs
- **R1, Friday hours (issue 002):** `rules.py:25-29` `opening_hours()` closes only on Saturday and returns 08:00–22:00
  for every other day. The spec says Friday closes at 14:00. A Friday 15:00–16:00 booking validates with no errors.
- **CLAUDE.md says the user-facing strings are in Hebrew**, but `cli.MESSAGES` (`cli.py:12-19`) and every other printed string are in English.
- **CLAUDE.md says tests never touch the filesystem**, but `tests/test_service.py:74` and `:85` write to `tmp_path` with `JsonStore`.
