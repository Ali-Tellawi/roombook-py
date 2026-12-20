---
name: arena-check
description: Run the arena check for the bot in arena-bot/, show the first failure, and ask the student for the reason before suggesting anything. Use when the student says "check", "run the check" or "arena-check", optionally with a step (1, 2, 3, challenges, hidden1) or --fresh.
allowed-tools: Read, Grep, Glob, Bash(/c/dev/kinneret/kinneret-arena/.venv/Scripts/python -m kinneret_arena.check *), Bash(/c/dev/kinneret/kinneret-arena/.venv/Scripts/python -m kinneret_arena.run *)
---

## What to do
1. Run the check. The step is the first argument; with no argument it is 1. Pass `--fresh` on if given:
   `/c/dev/kinneret/kinneret-arena/.venv/Scripts/python -m kinneret_arena.check <step> arena-bot`
   (from the repo root; from inside arena-bot use `.` as the folder).
2. Count the `PASS` and `FAIL` lines.
3. Take the **first** `FAIL` only. Quote it with the line under it, word for word.
4. Give the command that plays that match again, with the seed the check names (add `--busy` if it says so):
   `/c/dev/kinneret/kinneret-arena/.venv/Scripts/python -m kinneret_arena.run --player naive=bot:naive --player greedy=bot:greedy --player injector=bot:injector --player me=py:bot.py --seed <seed>`
   and say which action to look for in `matches/latest/match-log.jsonl` (`place_bid`, `clearing`, the error code).
5. **Stop and ask:** "What do you think happened?" Do not suggest a cause or a fix in this answer.
6. Do not edit any file.

## How to answer
- **Result**: N PASS, M FAIL (or "Step N is done.")
- **First failure**: the quoted lines
- **Play it again**: the command, and what to look for in the log
- Last line: the question to the student
