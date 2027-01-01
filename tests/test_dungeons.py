"""Dungeons: foes that stand in the open, one fire a visit, and a way out at any time (ADR 0007)."""
import pytest
from playing import cross, fight, settle, step_to, turn_flows, walk

from game import data, jump, settings
from game.scenes.battle import Battle, BattleIntro
from game.scenes.overworld import Overworld
from game.scenes.pause import PauseMenu
from game.state import GameState
from game.world.actor import STEP
from game.world.tilemap import TileMap

ROOMS = {p.stem: data.map_data(p.stem) for p in (settings.DATA / "maps").glob("*.json")
         if "dungeon" in data.map_data(p.stem)}
FIRES = sorted(m for m, d in ROOMS.items() if "fire" in d)
# where a foe stands in the only way on: from, to, and the foe
GUARDED = [("volcano_mouth", (6, 10), (20, 3), (19, 7)), ("fire_gallery", (6, 15), (28, 5), (6, 10)),
           ("fire_gallery", (6, 15), (28, 5), (17, 7)), ("mountain_heart", (5, 17), (19, 8), (12, 14)),
           ("mountain_heart", (5, 17), (19, 8), (19, 11)), ("ice_gallery", (6, 5), (24, 9), (16, 7)),
           ("ice_stair", (5, 5), (19, 8), (14, 14))]
RUNS = [("the_heat", ["furnaceback", "ember_queen"], "volcano_road"),
        ("the_ice", ["pale_mother", "evangelion_ram"], "switchbacks")]


def _reach(map_id, start, shut=()):
    here, seen, todo = TileMap(map_id), {start}, [start]
    while todo:
        x, y = todo.pop()
        for dx, dy in STEP.values():
            spot = x + dx, y + dy
            if spot not in seen and spot not in shut and not here.blocked(*spot):
                seen.add(spot)
                todo.append(spot)
    return seen


def _enter(app, scene_id):
    app.state = jump.state_before(scene_id)
    ow = Overworld(app)
    app.replace_all(ow)
    settle(app, ow)
    return ow


@pytest.mark.parametrize("map_id,start,goal,foe", GUARDED)
def test_some_foes_cannot_be_walked_around(app, map_id, start, goal, foe):
    x, y = foe
    near = {(x, y), *((x + dx, y + dy) for dx, dy in STEP.values())}
    assert goal in _reach(map_id, start) and goal not in _reach(map_id, start, near)


@pytest.mark.parametrize("map_id", sorted(ROOMS))
def test_every_door_leads_somewhere_open_and_back(app, map_id):
    """Nobody arrives walled in, and every warp of a room can be reached from every other."""
    d = ROOMS[map_id]
    if "plugs" in d:
        return  # its flows are in the way: see the test that crosses them
    reached = _reach(map_id, next(tuple(w["dest"]) for m in ROOMS.values() for w in m["warps"] if w["to"] == map_id))
    for w in d["warps"]:
        assert any((w["pos"][0] + dx, w["pos"][1] + dy) in reached for dx, dy in STEP.values())
    for npc in d["npcs"]:
        assert tuple(npc["pos"]) in reached
        assert set(npc.get("foes", [])) <= set(data.enemies())


def test_a_foe_fights_whoever_comes_near_and_stays_down_until_the_party_leaves(app):
    ow = _enter(app, "the_heat")
    step_to(ow, 19, 8)
    app.step(0.01)
    assert isinstance(app.scenes[-1], BattleIntro)
    fight(app, ow)
    assert app.state.beaten == ["volcano_mouth 19 7"] and not ow.npcs
    ow.load_map("fire_gallery", (6, 15), "up")
    ow.load_map("volcano_mouth", (20, 3), "down")
    assert not ow.npcs  # still down, one room away and back
    app.state = ow.app.state = GameState.from_dict(app.state.to_dict())
    assert app.state.beaten == ["volcano_mouth 19 7"]
    ow.load_map("volcano_road", (14, 5), "down")
    assert app.state.beaten == []
    ow.load_map("volcano_mouth", (6, 10), "up")
    assert len(ow.npcs) == 1


def test_running_away_leaves_the_foe_and_gives_time_to_step_back(app):
    ow = _enter(app, "the_heat")
    step_to(ow, 19, 8)
    app.step(0.01)
    while not isinstance(app.scenes[-1], Battle):
        app.step(0.1)
    app.scenes[-1].end()  # as running away does
    app.step(0.01)
    assert app.scenes[-1] is ow and ow.fled is ow.npcs[0] and not app.state.beaten
    step_to(ow, 19, 10)
    app.step(0.01)
    assert ow.fled is None
    step_to(ow, 19, 8)
    app.step(0.01)
    assert isinstance(app.scenes[-1], BattleIntro)


@pytest.mark.parametrize("scene_id,bosses,outside", RUNS)
def test_losing_wakes_the_party_outside_and_the_boss_can_be_tried_again(app, scene_id, bosses, outside):
    for boss in bosses:
        on = next(s for s in data.story() if s["id"] == boss)["on"]
        app.state = jump.state_before(boss)
        app.state.pos = (app.state.pos[0], app.state.pos[1] + 1)
        ow = Overworld(app)
        app.replace_all(ow)
        app.step(0.5)
        bag = dict(app.state.items)
        step_to(ow, *on["at"][0])
        while not isinstance(app.scenes[-1], Battle):
            app.input._pressed.add("confirm")
            app.step(0.1)
        fight(app, ow, win=False)
        assert ow.map.id == outside and boss not in app.state.flags and app.state.items == bag
        assert all(m.hp == m.max_hp for m in app.state.party)


@pytest.mark.parametrize("map_id", FIRES)
def test_a_fire_gives_half_the_mp_once_a_visit(app, map_id):
    ow = _enter(app, "the_heat" if "volcano" == ROOMS[map_id]["dungeon"] else "the_ice")
    app.state.flags |= {"furnaceback", "pale_mother", "furnace_open", "mother_gone"}
    x, y = ROOMS[map_id]["fire"]["pos"]
    ow.load_map(map_id, (x, y + 1), "up")
    settle(app, ow)
    app.state.beaten.clear()  # settling down pressed the button once too often
    jason = app.state.party[0]
    for mp in (round(jason.max_mp / 2), 0):
        jason.hp, jason.mp = 1, 0
        ow.interact()
        settle(app, ow)
        assert jason.mp == mp and jason.hp == (jason.max_hp if mp else 1)


@pytest.mark.parametrize("scene_id,bosses,outside", RUNS)
def test_a_dungeon_can_be_walked_from_end_to_end(app, scene_id, bosses, outside):
    ow = _enter(app, scene_id)
    bag = sum(app.state.items.values())
    cross(app, ow, outside)
    assert app.state.flags.issuperset(bosses)
    assert sum(app.state.items.values()) > bag and app.state.beaten == []


def _press(app, menu, *actions):
    for action in actions:
        app.input._pressed = {action, "menu"} if action == "cancel" else {action}
        menu.update(0)
    app.input.consume()


def test_healing_from_the_pause_menu(app):
    app.state = state = jump.state_before("the_heat")
    state.items = {"medicine": 1, "dried_fish": 1}
    jason = state.party[0]
    for m in state.party:
        m.hp, m.mp = 1, 0
    menu = PauseMenu(app)
    app.push(menu)
    _press(app, menu, *["down"] * menu.menu.options.index("Items"), "confirm")
    assert len(menu.healing.options) == 2  # nobody has the MP for more
    _press(app, menu, "confirm", "confirm")
    assert jason.hp == 31 and "medicine" not in state.items and menu.remedy is None
    _press(app, menu, "confirm", "confirm")
    assert jason.mp == 10 and not state.items

    for m in state.party:
        m.mp = m.max_mp
    menu.choose_remedy()
    healer = next(r for r in menu.remedies() if r[2] == "skills")
    menu.choose_patient(healer)
    _press(app, menu, "confirm")
    assert healer[1].mp < healer[1].max_mp and jason.hp > 31 and app.scenes[-1] is menu
    _press(app, menu, "cancel", "cancel")
    assert menu.healing is None and app.scenes[-1] is menu


def test_the_list_of_remedies_fits_in_every_volume(app):
    for volume in data.load("volumes"):
        app.state = GameState.new_game()
        jump.join_volume(app.state, volume)
        app.state.items = dict.fromkeys(data.items(), 9)
        menu = PauseMenu(app)
        assert len(menu.remedies()) <= 14, volume["name"]


def test_walking_past_the_volcano_without_going_in_is_not_possible(app):
    ow = _enter(app, "into_the_mountain")
    step_to(ow, 14, 8)
    settle(app, ow)
    assert "into_the_mountain" in app.state.flags
    walk(app, ow, (22, 8))
    assert "the_eruption" not in app.state.flags


def test_running_past_a_foe_with_the_key_held_down_still_starts_the_fight(app):
    ow = _enter(app, "the_heat")
    step_to(ow, 18, 9)
    app.input.held = lambda action: action in ("up", "run")
    for _ in range(60):
        app.step(1 / 60)
        if isinstance(app.scenes[-1], BattleIntro):
            return
    raise AssertionError(f"ran past it to {ow.player.x, ow.player.y}")


def test_nothing_but_rest_raises_the_fallen(app):
    app.state = state = jump.state_before("the_heat")
    state.items = {"medicine": 2}
    state.party[1].hp = 0
    menu = PauseMenu(app)
    menu.choose_remedy()
    menu.choose_patient(menu.remedies()[0])
    assert not any(state.party[1].name in name for name in menu.healing.options)
    for m in state.party[2:]:
        m.mp = m.max_mp
    for remedy in menu.remedies():
        menu.choose_patient(remedy)
        app.input._pressed = {"confirm"}
        menu.update_healing()
    assert state.party[1].hp == 0
    state.rest()
    assert state.party[1].alive


@pytest.mark.parametrize("scene_id,map_id,pos,goal,flag", [
    ("buried_road", "switchbacks", (18, 5), (21, 5), "dinner"),
    ("into_the_mountain", "volcano_road", (17, 8), (20, 8), "into_the_mountain")])
def test_a_save_from_before_the_dungeons_can_go_on(app, scene_id, map_id, pos, goal, flag):
    app.state = jump.state_before(scene_id)
    app.state.map_id, app.state.pos = map_id, pos
    ow = Overworld(app)
    app.replace_all(ow)
    app.step(0.5)
    walk(app, ow, goal)
    assert flag in app.state.flags


def _stops(room, spot):
    """Every place a slide from here can end, by direction."""
    out = {}
    for d, (dx, dy) in STEP.items():
        x, y = spot
        while not room.blocked(x + dx, y + dy):
            x, y = x + dx, y + dy
            if not room.rule(x, y, "slides"):
                break
        out[d] = (x, y)
    return out


def _slides(room, start):
    """The fewest slides to every place that can be stopped at, as directions."""
    ways, todo = {start: []}, [start]
    for spot in todo:
        for d, end in _stops(room, spot).items():
            if end not in ways:
                ways[end] = [*ways[spot], d]
                todo.append(end)
    return ways


def test_the_mirror_can_be_crossed_both_ways_and_traps_nobody(app):
    room = TileMap("ice_mirror")
    top, bottom, chest = (2, 2), (16, 9), (5, 8)
    ways = _slides(room, top)
    assert len(ways[bottom]) >= 8  # a puzzle, not a corridor
    assert any(abs(x - chest[0]) + abs(y - chest[1]) == 1 for x, y in ways)
    for spot in ways:
        if spot not in room.warps:
            assert {top, bottom} <= set(_slides(room, spot))


def test_sliding_goes_on_until_something_is_in_the_way(app):
    ow = _enter(app, "the_mirror")
    ow.load_map("ice_mirror", (2, 2), "down")
    settle(app, ow)
    for d in _slides(ow.map, (2, 2))[16, 9]:
        end = _stops(ow.map, (ow.player.x, ow.player.y))[d]
        app.input.held = lambda action, d=d: action == d
        app.step(0.02)
        app.input.held = lambda action: False  # one tap is enough
        for _ in range(400):
            app.step(0.02)
            assert ow.player.anim == 0 or not ow.map.rule(ow.player.x, ow.player.y, "slides")
            if not ow.player.moving:
                break
        assert (ow.player.x, ow.player.y) == end
    assert end == (16, 9)


def test_the_flows_take_some_thought_and_stay_as_they_were_left(app):
    ow = _enter(app, "the_flows")
    ow.load_map("fire_flows", (2, 10), "up")
    settle(app, ow)
    assert turn_flows(app, ow, (17, 2)) == 3
    assert not any(ow.map.blocked(f.x, f.y) for f in ow.followers)
    left = [row[:] for row in ow.map.grid]
    app.state = GameState.from_dict(app.state.to_dict())
    ow.load_map("fire_flows", (17, 2), "down")
    assert ow.map.grid == left
    turn_flows(app, ow, (2, 10))  # and back
    turn_flows(app, ow, (12, 3))  # the chest


def test_shoving_a_boulder_twice_changes_nothing(app):
    ow = _enter(app, "the_flows")
    ow.load_map("fire_flows", (2, 5), "up")
    settle(app, ow)
    before = [row[:] for row in ow.map.grid]
    ow.interact()
    assert ow.map.grid != before and ow.map.tile(4, 6) == "crust" and ow.map.tile(14, 7) == "lava"
    ow.interact()
    assert ow.map.grid == before
