"""The battle windows: everything they say must fit."""
from game import data
from game.engine import ui
from game.scenes.battle import W


def test_every_skill_is_described_beside_its_menu():
    skills = data.skills().values()
    width = max(ui.text_width(f"{s['name']}  {s['cost']} MP") for s in skills) + 44
    for s in skills:
        assert len(ui.wrap(s["desc"], W - 56 - width)) <= 3, s["name"]
