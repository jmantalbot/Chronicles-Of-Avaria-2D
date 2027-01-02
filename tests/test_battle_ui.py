"""The battle windows: everything they say must fit."""
import pytest

from game import data
from game.engine import ui
from game.scenes.battle import W


@pytest.mark.parametrize("kind", ["skills", "eldera", "bonds"])
def test_every_move_is_described_beside_its_menu(kind):
    moves = data.load(kind).values()
    width = max(ui.text_width(f"{m['name']}  {m['cost']} MP") for m in moves) + 44
    for m in moves:
        assert len(ui.wrap(m["desc"], W - 56 - width)) <= 3, m["name"]
