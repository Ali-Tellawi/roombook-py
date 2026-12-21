"""Challenge 5: a rival that knows how bot.py plays, and uses it.

bot.py picks the smallest room and the latest free hour. The rival makes the same choices for its own needs,
but always pays 1 credit: in a quiet week nobody else bids on those late hours, so every credit that bot.py
pays above 1 is a quarter point lost. On an equal bid the rival also wins, because it plays first.
"""

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("arena_bot_copy_for_rival", Path(__file__).with_name("bot.py"))
_bot = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_bot)

_bot.SHARE_SAFE = 0          # 0 means the minimum: 1 credit
_bot.SHARE_UNSURE = 0
_bot.SHARE_SCARCE = 0


def play(game, phase):
    _bot.play(game, phase)
