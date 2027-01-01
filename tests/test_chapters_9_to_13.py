"""Play Chapters IX to XIII on foot, from the road to Qantan to the road to Macafir."""
import random

import pytest
from playing import can_slip_past, cross, hear, settle, use, walk

from game import data, jump
from game.scenes.battle import Battle
from game.state import GameState


@pytest.mark.parametrize("scene_id, start, goal", [
    ("land_of_fire", (1, 6), (38, 6)),
    ("if_losing_is_painful", (1, 6), (38, 6)),
    ("na_deylo", (1, 6), (36, 6)),
    ("the_eruption", (8, 9), (38, 8)),
    ("follow_me", (8, 6), (35, 6)),
    ("the_inn_burns", (8, 7), (42, 8)),
    ("three_figures", (1, 6), (49, 6)),
])
def test_no_scene_can_be_walked_around(app, scene_id, start, goal):
    assert not can_slip_past(scene_id, start, goal)


def test_from_qantan_to_the_road_to_macafir(app, monkeypatch):
    hear(monkeypatch)
    random.seed(0)
    monkeypatch.setattr("game.world.tilemap.TileMap.roll_encounter", lambda *a: None)
    jump.start(app, "the_rooftop")
    ow, state = app.scenes[0], app.state
    jason = state.party[0]
    settle(app, ow)
    assert state.map_id == "qantan_tavern" and [m.id for m in state.others()] == ["collin", "vithia", "katelyn", "eric"]

    walk(app, ow, (7, 9))
    use(app, ow, (17, 4), "up")
    assert "pick_out_something" in state.flags
    assert [m.id for m in state.party] == ["jason", "collin", "eric", "vithia", "katelyn"]
    assert [m.weapon for m in state.party[1:3]] == ["medium_bow", "golden_trident"]
    walk(app, ow, (6, 8))
    use(app, ow, (26, 4), "up")
    assert "darwinia" in state.flags and "Darwinia" not in {n.data["name"] for n in ow.npcs}
    walk(app, ow, (8, 9))
    assert not ow.player.mount
    walk(app, ow, (29, 6))
    assert state.map_id == "hinshawt_road"
    coats = [a.mount.look["sprite"] for a in [ow.player, *ow.followers]]
    assert coats == ["black", "brown", "white", "roan", "brown"]

    walk(app, ow, (38, 6))
    assert "the_stream" in state.flags and state.map_id == "hinshawt_camp"
    assert [m.id for m in state.party] == ["jason"] and not state.others()
    use(app, ow, (9, 6), "up")
    assert "lunch_at_home" in state.flags and ow.player.mount and len(ow.followers) == 4
    walk(app, ow, (23, 6))
    walk(app, ow, (36, 6))
    assert "stars_dancing" in state.flags and state.map_id == "volcano_road" and ow.player.mount
    walk(app, ow, (14, 8))
    assert "into_the_mountain" in state.flags and not ow.player.mount
    use(app, ow, (14, 5), "up")
    assert state.map_id == "volcano_mouth"
    cross(app, ow, "volcano_road")
    assert "ember_queen" in state.flags and ow.player.mount
    walk(app, ow, (38, 8))
    assert "amptavaeen" in state.flags and state.map_id == "ash_field"
    use(app, ow, (23, 9), "up")
    assert "let_you_sleep" in state.flags and state.map_id == "fenitas_room"

    walk(app, ow, (6, 9))
    assert "youre_lost" in state.flags
    walk(app, ow, (8, 9))
    use(app, ow, (35, 6), "up")
    assert "never_regret" in state.flags and state.map_id == "fenitas_room"
    assert [m.id for m in state.party] == ["jason", "vithia"]
    walk(app, ow, (6, 9))
    walk(app, ow, (8, 9))
    use(app, ow, (16, 6), "up")
    assert "feel_the_door" in state.flags and state.map_id == "fenitas"
    assert [m.id for m in state.others()] == ["collin", "eric", "katelyn"] and ow.player.mount

    walk(app, ow, (43, 8))
    assert ow.map.id == "macafir_road"
    assert "ampta" not in jason.spells and not jason.armour
    walk(app, ow, (45, 6))
    assert "they_are_real" in state.flags and state.map_id == "macafir_night"
    assert "ampta" in jason.spells and jason.armour == "fenitas_armour"
    assert [m.id for m in state.others()] == ["collin", "eric", "vithia", "katelyn"]
    ow.after_defeat()
    assert not ow.map.blocked(ow.player.x, ow.player.y)


def test_a_lost_story_battle_leaves_the_party_rested_and_the_story_going_on(app):
    jump.start(app, "three_figures")
    ow = app.scenes[0]
    ow.script.clear()
    ow.run_step({"battle": ["aicra_hunter"], "defeat": "They fell."})
    while not isinstance(app.scenes[-1], Battle):
        app.step(0.1)
    battle = app.scenes[-1]
    battle.actor = battle.party[0]
    battle.open_commands()
    assert not dict(zip(battle.menu.options, battle.menu.enabled, strict=True))["Flee"]
    carried = dict(app.state.items)
    app.state.items = {}  # all used up in the fight
    for m in app.state.party:
        m.hp = 0
    battle.defeat()
    settle(app, ow)
    assert app.state.items == carried != {}
    assert all(m.hp == m.max_hp for m in app.state.party) and app.state.map_id == "macafir_road"


def test_only_those_named_fight_and_nobody_waits_in_reserve(app):
    app.state = jump.state_before("the_mark")
    app.state.set_party(["jason", "collin"])
    app.state.party[0].hp = 0  # he fell in the last fight, and the others won it
    battle = Battle(app, ["vithia"], step={"sparring": ["vithia"], "who": ["jason"], "lessons": [], "end": ["Good."]})
    assert [m.id for m in battle.party] == ["jason"] and not battle.reserve()
    assert battle.party[0].hp == battle.party[0].max_hp


def test_armour_adds_to_the_stats_and_the_save(app):
    state = GameState.new_game()
    jason = state.party[0]
    before = (jason.defn, jason.mdef, jason.atk)
    state.apply({"armour": "fenitas_armour", "equip": "jason"})
    worn = data.load("armour")["fenitas_armour"]["stats"]
    assert (jason.defn, jason.mdef, jason.atk) == (before[0] + worn["defn"], before[1] + worn["mdef"], before[2])
    d = state.to_dict()
    assert GameState.from_dict(d).party[0].armour == "fenitas_armour"
    for m in d["party"]:  # a save from before there was any armour
        m.pop("armour", None)
    assert GameState.from_dict(d).party[0].armour == ""


def test_a_spell_is_learned_once(app):
    state = GameState.new_game()
    for _ in range(2):
        state.apply({"learn": "ampta", "who": "jason"})
    assert state.party[0].spells.count("ampta") == 1
