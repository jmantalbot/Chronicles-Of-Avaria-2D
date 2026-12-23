"""Chapters XIV to XIX, played: the Lingua Eldera, the two caves, and Macafir."""
import pytest
from playing import can_slip_past, hear, settle, use, walk

from game import data, jump
from game.scenes.dialogue import Dialogue
from game.state import GameState
from game.world.tilemap import TileMap


@pytest.fixture
def paths(app):
    """Where to stand to choose each of the Eight Paths."""
    return {s["text"].split(".")[0]: (s["pos"][0], 3) for s in data.map_data("eight_paths")["signs"]}


def played(app, monkeypatch, scene):
    monkeypatch.setattr(TileMap, "roll_encounter", lambda *a: None)
    hear(monkeypatch)
    jump.start(app, scene)
    ow = app.scenes[0]
    settle(app, ow)
    return ow, app.state


@pytest.mark.parametrize("scene, start, goal", [
    ("sword_and_fire", (2, 5), (38, 5)), ("city_of_macafir", (1, 7), (20, 7)),
    ("back_at_camp", (3, 6), (30, 5)), ("not_the_same_without_you", (27, 6), (57, 5)),
    ("repent_guard", (7, 18), (7, 12)),
])
def test_nobody_slips_past_a_scene(app, scene, start, goal):
    assert not can_slip_past(scene, start, goal)


def test_the_lingua_eldera(app, monkeypatch):
    ow, state = played(app, monkeypatch, "the_lingua_eldera")
    assert "flooded" in state.flags and "ircta" in state.party[0].spells
    assert "flood" in {t for row in ow.map.grid for t in row}
    walk(app, ow, (22, 7))
    use(app, ow, (23, 7), "up")
    assert "wet_blankets" in state.flags and state.map_id == "metaia_road"
    assert "flood" not in {t for row in TileMap("stream_camp", state.met).grid for t in row}
    assert [m.id for m in state.others()] == ["collin", "eric", "vithia", "katelyn"]
    walk(app, ow, (26, 5))
    assert "sword_and_fire" in state.flags and state.map_id == "cliff_wall"
    assert "jump_off" in state.flags and ow.player.flying


def test_the_cave_on_the_cliffs(app, monkeypatch, paths):
    ow, state = played(app, monkeypatch, "jump_off")
    walk(app, ow, (12, 20))
    assert "an_inch_above" in state.flags
    walk(app, ow, (27, 13))
    assert state.map_id == "eight_paths" and "eight_paths_found" in state.flags and not ow.player.flying
    use(app, ow, paths["Fida"], "up")
    assert "faith_begins" in state.flags
    use(app, ow, (7, 21), "up")
    assert "door_one" not in state.flags  # not before he has washed
    use(app, ow, (4, 24), "up")
    use(app, ow, (7, 21), "up")
    walk(app, ow, (7, 17))
    assert "repent_guard" in state.flags and ow.map.blocked(7, 19)
    use(app, ow, (7, 12), "up")
    walk(app, ow, (7, 9))
    assert "faith_door" in state.flags and state.map_id == "eight_paths"
    walk(app, ow, next(iter(ow.map.warps)))
    assert "a_week" in state.flags and state.map_id == "cliff_camp"
    use(app, ow, (18, 7), "right")
    assert "at_the_edge" in state.flags
    walk(app, ow, (23, 9))
    assert "riding_to_macafir" in state.flags and ow.player.mount


def test_macafir_and_its_king(app, monkeypatch):
    ow, state = played(app, monkeypatch, "the_towering_city")
    walk(app, ow, (33, 5))
    assert "dear_brother" in state.flags and ow.player.mount
    walk(app, ow, (20, 7))
    assert "the_drop" in state.flags and not ow.player.mount
    walk(app, ow, (35, 3))
    use(app, ow, (13, 19), "up")
    assert "sea_of_letters" in state.flags and state.map_id == "macafir_tree"
    walk(app, ow, (13, 9))
    before = state.party[0].mdef
    use(app, ow, (13, 9), "up")
    assert "king_of_what" in state.flags and state.party[0].shield == "shield_of_faith"
    assert state.party[0].mdef > before
    assert "not_the_spirit_of_fear" in state.flags and state.map_id == "eight_paths"


def test_the_path_of_life(app, monkeypatch, paths):
    ow, state = played(app, monkeypatch, "not_the_spirit_of_fear")
    use(app, ow, paths["Vika"], "up")
    use(app, ow, (12, 17), "up")
    use(app, ow, (7, 14), "up")
    assert "choose_wisely" in state.flags and (ow.player.x, ow.player.y) == (7, 9)
    use(app, ow, (9, 10), "right")
    assert "drank" not in state.flags  # the plain bowl comes last
    for stand, facing, memory in (((4, 8), "left", "a_snowball"), ((11, 8), "right", "the_stars"),
                                  ((6, 10), "left", "the_books")):
        use(app, ow, stand, facing)
        assert memory in state.flags and state.map_id == "path_of_life"
        assert ow.player.look == state.party[0].look and not ow.player.mount
    use(app, ow, (9, 10), "right")
    assert {"life_door", "carry_me_up", "strong_spirit"} <= state.flags and state.map_id == "liva_road"
    walk(app, ow, (14, 5))
    assert "on_to_liva" in state.flags and [m.id for m in state.others()] == ["collin", "eric", "vithia", "katelyn"]
    walk(app, ow, (57, 5))
    assert "not_the_same_without_you" in state.flags and ow.player.mount
    ow.after_defeat()
    assert not ow.map.blocked(ow.player.x, ow.player.y)


def test_moving_in_the_trial_begins_it_again(app):
    jump.start(app, "do_not_move")
    ow = app.scenes[0]
    while not (ow.trial and ow.heard):
        app.input._pressed.add("confirm")
        app.step(0.1)
    for _ in range(100):
        app.step(0.1)
    demon = next(n for n in ow.npcs if n.data.get("id") == "demon")
    assert (demon.x, demon.y) != tuple(demon.data["pos"])
    app.input._pressed.add("left")
    app.step(0.1)
    assert not ow.trial and not ow.player.moving
    demon = next(n for n in ow.npcs if n.data.get("id") == "demon")
    assert (demon.x, demon.y) == tuple(demon.data["pos"])
    app.step(0.1)
    assert isinstance(app.scenes[-1], Dialogue)
    settle(app, ow)
    assert "faith_door" in app.state.flags


def test_a_shield_adds_to_the_stats_and_the_save():
    state = GameState.new_game()
    jason = state.party[0]
    state.apply({"armour": "fenitas_armour", "equip": "jason"})
    before = jason.defn, jason.mdef
    state.apply({"armour": "shield_of_faith", "equip": "jason"})
    worn = data.load("armour")["shield_of_faith"]["stats"]
    assert (jason.defn, jason.mdef) == (before[0] + worn["defn"], before[1] + worn["mdef"])
    assert jason.armour == "fenitas_armour"  # a shield doesn't take the place of armour
    d = state.to_dict()
    assert GameState.from_dict(d).party[0].shield == "shield_of_faith"
    for m in d["party"]:  # a save from before there were any shields
        m.pop("shield")
    assert GameState.from_dict(d).party[0].shield == ""
