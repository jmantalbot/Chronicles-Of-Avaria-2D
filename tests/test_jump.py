"""The Chapters menu (main.py --dev): any scene can be started, and plays to its end."""
import random

import pytest
from playing import hear, settle

from game import data, jump, save, settings
from game.scenes.overworld import Overworld
from game.scenes.title import Title

SCENES = [s["id"] for s in data.story()]


@pytest.mark.parametrize("scene_id", SCENES)
def test_every_scene_starts_and_plays_through(shared_app, monkeypatch, scene_id):
    app = shared_app
    hear(monkeypatch)
    random.seed(0)
    jump.start(app, scene_id)
    ow = app.scenes[0]
    settle(app, ow)
    assert scene_id in app.state.flags
    assert not ow.map.blocked(ow.player.x, ow.player.y)

    save.write(0, app.state)  # saved here, the game comes back the same
    app.state = save.read(0)
    assert _seen(Overworld(app)) == _seen(ow)
    ow.after_defeat()
    assert not ow.map.blocked(ow.player.x, ow.player.y)


def _seen(ow):
    travellers = [("leader", bool(ow.player.mount)), *((f.member.id, bool(f.mount)) for f in ow.followers)]
    tiles = [ow.map.tile(x, y) for y in range(ow.map.h) for x in range(ow.map.w)]
    return ow.map.id, travellers, sorted(n.data["name"] for n in ow.npcs), tiles


def test_a_jump_brings_what_the_story_would_have_given(app):
    state = jump.state_before("the_golden_bridge")
    assert [m.id for m in state.others()] == ["collin", "eric", "katelyn"]
    assert state.weapons == ["white_sword", "black_sword", "hunting_bow", "fish_spear"] and state.party[0].level == 5
    assert "the_golden_bridge" not in state.flags and "another_dream" in state.flags


def test_the_menu_is_only_for_testing(app, monkeypatch):
    assert "Chapters" not in Title(app).menu.options
    monkeypatch.setattr(settings, "DEV", True)
    title = Title(app)
    app.push(title)
    title.menu.index = title.menu.options.index("Chapters")
    for keys in (["confirm"], ["confirm"], ["down"], ["confirm"]):
        app.input._pressed = set(keys)
        app.scenes[-1].update(0)
    assert app.state.map_id == "forge" and "spar" in app.state.flags
