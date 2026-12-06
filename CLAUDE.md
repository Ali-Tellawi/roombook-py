# CLAUDE.md

roombook: a CLI for booking study rooms at the Kinneret library. It is the practice repo for a Claude workshop. It uses only the standard library at runtime, and its user-facing strings are in Hebrew.

## Environment (Windows 11)
- Python **3.13.14** in `.venv` at the repo root. Activate it before running anything:
  - Git Bash: `source .venv/Scripts/activate`
  - PowerShell: `.\.venv\Scripts\Activate.ps1`
- Install: `pip install -e ".[dev]"`
- Test: `python -m pytest -q` (not bare `pytest`)
- Lint: `ruff check .` (auto-fix with `ruff check . --fix`). Config is in `pyproject.toml`: line length 110, rules E/F/I/B/UP.
- Run the CLI: `roombook <cmd>` or `python -m roombook.cli <cmd>`
- Keep `.sh` files on LF line endings (`.gitattributes` enforces this).
- CI (`.github/workflows/ci.yml`) runs `ruff check .` and `pytest -q` on Ubuntu with Python 3.12. Don't use 3.13-only features. `requires-python` is `>=3.11`.

## Architecture
Layers: `CLI → BookingService → rules (pure functions)`, and `BookingService → store → data/*.json`.
- `src/roombook/cli.py`: argparse only. Parses input, prints output, and maps error codes to Hebrew messages (`MESSAGES`). No business logic.
- `src/roombook/service.py`: `BookingService` (create/cancel/list/free_slots). It raises `BookingError(codes)` and `UnknownRoom`.
- `src/roombook/rules.py`: rules R1–R5 as pure functions (`opening_hours`, `overlaps`, `validate_booking`). `validate_booking` returns a list of error codes, and an empty list means the booking is valid.
- `src/roombook/store.py`: `JsonStore` (files) and `MemoryStore` (tests). Both have the same interface: `load_rooms`, `load_bookings`, `save_bookings`.
- `src/roombook/models.py`: the `Room` dataclass (frozen) and the `Booking` dataclass (`to_dict`/`from_dict`, ISO minute timestamps). A cancelled booking has `cancelled=True` and is never deleted.

## Key files
- `docs/specs/0000-booking-rules.md`: the source of truth for rules R1–R5. When the code and the spec disagree, the spec wins.
- `docs/adr/0001-json-file-storage.md`: the reasoning behind the JSON storage.
- `docs/issues/`: workshop tasks. Some bugs are intentional exercises, for example 001 (back-to-back bookings are rejected). Don't fix an issue unless you're asked to.
- `tests/conftest.py`: the `service` fixture (backed by `MemoryStore`), the `booking(...)` helper, and fixed dates (`SUNDAY`, `FRIDAY`, `SATURDAY`, all in December 2026).

## Rules
- **Never edit `data/*.json` by hand.** Change them only through the CLI or the tests (ADR 0001).
- Tests use `MemoryStore` and never touch the filesystem.
- Keep business logic in `rules.py` and `service.py`, not in `cli.py`. Any new rule gets a new error code plus a Hebrew message in `cli.MESSAGES`.
- Times are local naive datetimes (Israel), with no time-zone handling.
- Before you finish, run `python -m pytest -q` and `ruff check .` and make sure both pass.
