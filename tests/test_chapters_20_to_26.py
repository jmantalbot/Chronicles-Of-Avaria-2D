"""Chapters XX to XXVI, played: Liva, the Leviathan, Koraq, and Atalanata."""
import pytest
from playing import can_slip_past, hear, settle, step_to, talk, use, walk

from game import data, jump
from game.scenes.battle import Battle
from game.scenes.pause import PauseMenu
from game.world.tilemap import TileMap


@pytest.fixture
def played(app, monkeypatch):
    """Start at a scene, with no wolves on the road and every blow of his enough to win."""
    monkeypatch.setattr(TileMap, "roll_encounter", lambda *a: None)
    hear(monkeypatch)
    fight = Battle.__init__

    def won(battle, *args, **kwargs):
        fight(battle, *args, **kwargs)
        if "battle" in battle.step or "sparring" in battle.step:
            for foe in battle.enemies:
                foe.hp = 1
    monkeypatch.setattr(Battle, "__init__", won)

    def start(scene):
        jump.start(app, scene)
        settle(app, app.scenes[0])
        return app.scenes[0], app.state
    return start


def waits_at(scene_id):
    return tuple(next(s for s in data.story() if s["id"] == scene_id)["on"]["at"][-1])


@pytest.mark.parametrize("scene, start, goal", [
    ("airborne", (2, 6), (69, 6)), ("back_in_the_sea", (2, 6), (69, 6)), ("resona", (2, 6), (69, 6)),
    ("dona_a_praetia", (2, 8), (18, 8)), ("no_optica", (2, 15), (22, 4)),
    ("the_gate", (2, 6), (62, 6)), ("whats_she_like", (2, 6), (62, 6)),
    ("first_leap", (2, 8), (9, 7)), ("last_leap", (18, 7), (27, 7)),
])
def test_nobody_slips_past_a_scene(app, scene, start, goal):
    assert not can_slip_past(scene, start, goal)


def test_liva_and_the_palace(app, played):
    ow, state = played("the_roar_of_the_falls")
    walk(app, ow, (23, 4))
    assert state.map_id == "liva" and "the_canals" in state.flags
    walk(app, ow, (22, 4))
    walk(app, ow, (17, 10))
    assert state.map_id == "palace_hall"
    use(app, ow, (26, 3), "up")
    assert "found_him" in state.flags and [m.id for m in state.party] == ["jason"]
    use(app, ow, (19, 11), "up")
    assert "the_great_statue" in state.flags
    use(app, ow, (19, 3), "up")
    assert "the_statues" in state.flags
    walk(app, ow, (13, 12))
    use(app, ow, (12, 3), "up")
    assert "what_have_you_noticed" in state.flags and "the_newlyweds" in state.flags
    assert state.map_id == "cathedral"


def test_the_annunciation(app, played):
    ow, state = played("the_wedding")
    walk(app, ow, (10, 16))
    use(app, ow, (17, 10), "up")
    use(app, ow, (34, 3), "up")
    assert "martha_goes" in state.flags and state.map_id == "palace_hall"
    use(app, ow, (26, 3), "up")
    assert "he_is_your_king" in state.flags and state.map_id == "palace_hall"
    talk(ow, "Martha")
    settle(app, ow)
    assert "my_friend" in state.flags
    use(app, ow, (34, 3), "up")
    assert "her_tail" in state.flags and state.map_id == "leviathan_back"


def test_the_leviathan(app, played):
    ow, state = played("tame_it")
    walk(app, ow, waits_at("airborne"))
    assert "far_sea" in {t for row in ow.map.grid for t in row}
    walk(app, ow, waits_at("back_in_the_sea"))
    assert "far_sea" not in {t for row in ow.map.grid for t in row}
    walk(app, ow, waits_at("resona"))
    walk(app, ow, (69, 6))
    assert state.map_id == "leviathan_head"
    walk(app, ow, (7, 8))
    assert "i_concede" in state.flags and state.map_id == "koraq"
    assert ow.player.look["serpent"] and not ow.followers  # she goes round his shoulders, not behind him


def test_the_thief_in_the_dungeon(app, played):
    ow, state = played("koraq_morning")
    walk(app, ow, (12, 5))
    walk(app, ow, (12, 0))
    assert state.map_id == "koraq_dungeon" and ow.guards()
    step_to(ow, 12, 4)
    settle(app, ow)
    assert ow.player.unseen and not ow.guards()
    walk(app, ow, (22, 4))
    assert [m.id for m in state.party if m.id in ("serpirca", "mark")] == ["serpirca", "mark"]
    walk(app, ow, (1, 16))
    assert "master_thief" in state.flags and state.map_id == "koraq_road" and ow.player.mount
    walk(app, ow, (55, 6))
    assert "youre_in" in state.flags and not ow.player.mount


def test_the_final_day(app, played):
    ow, state = played("unpacked")
    use(app, ow, (19, 21), "up")
    assert "the_note" in state.flags
    walk(app, ow, (9, 12))
    use(app, ow, (6, 21), "up")
    assert "its_time" in state.flags and state.map_id == "atalanata"


def test_amelia(app, played):
    ow, state = played("find_the_princess")
    guard = next(n for n in ow.npcs if n.data["id"] == "g1")
    guard.data = {**guard.data, "watch": ["left"]}
    ow.player.x, ow.player.y = guard.x - 1, guard.y
    app.step(0.1)
    settle(app, ow)
    assert (ow.player.x, ow.player.y) == (6, 22)  # seen: back to the start
    step_to(ow, 12, 16)
    settle(app, ow)
    ow.npcs = [n for n in ow.npcs if "watch" not in n.data]
    use(app, ow, (17, 7), "up")
    for edge, landed in ((7, 9), (15, 18), (23, 27)):
        step_to(ow, edge, 7)
        settle(app, ow)
        assert ow.player.x == landed and not ow.map.blocked(landed, 7)
    walk(app, ow, (34, 7))
    assert state.map_id == "atalanata"
    guard = next(n for n in ow.npcs if n.data["id"] == "g4")  # seen on this side of the fence, he stays on it
    ow.player.x, ow.player.y = ow.watched(guard)[0]
    app.step(0.1)
    settle(app, ow)
    assert (ow.player.x, ow.player.y) == (32, 4) and ow.route(ow.player, (43, 7))
    assert not any((32, 4) in ow.watched(g) for g in ow.guards())
    ow.npcs = [n for n in ow.npcs if "watch" not in n.data]
    use(app, ow, (43, 7), "up")
    use(app, ow, (14, 3), "up")
    assert ow.player.look["in_arms"] and state.map_id == "atalanata"
    walk(app, ow, (0, 14))
    assert "the_fire_of_revenge" in state.flags and "in_arms" not in ow.player.look


def test_the_pirate_king(app, played):
    ow, state = played("far_away_from_here")
    assert state.map_id == "outside_atalanata" and (17, 6) not in ow.map.signs  # nobody is buried here yet
    walk(app, ow, (35, 8))
    use(app, ow, (40, 22), "down")
    assert "never_ask" in state.flags
    use(app, ow, (34, 15), "up")
    assert "i_am_the_pirate_king" in state.flags and "green_sword" in state.weapons
    walk(app, ow, (0, 14))
    assert "the_grave" in state.flags and ow.map.weather == "rain"
    assert "Vithia" not in [n.data["name"] for n in ow.npcs]
    assert (17, 6) in ow.map.signs and ow.map.blocked(17, 6)


def test_the_bosses_must_be_beaten():
    must_win = [step for scene in data.story() for step in scene["do"] if "again" in step]
    assert [step["battle"] for step in must_win] == [["witch_of_fenitas"], ["leviathan"], ["pirate_king"]]
    assert all(data.enemies()[step["battle"][0]]["heavy"] for step in must_win)
    for scene in data.story():
        for step in scene["do"]:
            if "again" in step or "retreat" in step:  # a turn must always come between the warning and the blow
                state = jump.state_before(scene["id"])
                who = step.get("who", [m.id for m in state.party])
                for m in [*state.party, *state.away.values()]:
                    if m.id in who:
                        assert all(data.enemies()[foe]["stats"]["spd"] <= m.spd - 1 for foe in step["battle"]), m.name


def test_losing_to_a_boss_means_another_try(app):
    jump.start(app, "the_bell")
    ow = app.scenes[0]

    def fight(last=None):
        for _ in range(5000):
            top = app.scenes[-1]
            if isinstance(top, Battle) and top is not last:
                return top
            app.input._pressed.add("confirm")
            app.step(0.1)
        raise AssertionError("no battle came")

    first = fight()
    bag = dict(app.state.items)
    app.state.items.pop("medicine")
    first.party[0].hp = 0
    first.end_defeat()
    while not isinstance(app.scenes[-1], PauseMenu):  # time to spend points and change swords
        app.input._pressed.add("confirm")
        app.step(0.1)
    assert "Save" not in app.scenes[-1].menu.options
    app.pop()
    second = fight(first)
    assert [e.id for e in second.enemies] == ["pirate_king"]
    assert second.party[0].hp == second.party[0].max_hp and app.state.items == bag
    settle(app, ow)
    assert "the_bell" in app.state.flags
