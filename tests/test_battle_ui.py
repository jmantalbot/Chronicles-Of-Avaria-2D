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


def test_the_commands_stand_side_by_side(app):
    menu = ui.Menu(["Fight", "Defend", "Skills", "Item", "Flee"], rows=3)
    for key, index in (("right", 3), ("down", 4), ("left", 1), ("left", 1), ("right", 4), ("right", 4), ("down", 0)):
        app.input._pressed = {key}
        menu.update(app.input)
        assert menu.index == index
    app.input.consume()
