"""Drive the real game loop headlessly: title -> overworld -> battle -> back."""
import itertools
import random
from collections import deque

import pygame
import pytest

from game.scenes.battle import Battle
from game.scenes.overworld import Overworld
from game.scenes.title import Title
from game.state import GameState


class Keys:
    def __init__(self):
        self.held = set()

    def __getitem__(self, key):
        return key in self.held


def run(app, frames):
    for _ in range(frames):
        app.step(1 / 60)


def tap(app, key, frames=3):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
    run(app, frames)


def top(app):
    return type(app.scenes[-1]).__name__


ARROWS = {(0, -1): pygame.K_UP, (0, 1): pygame.K_DOWN, (-1, 0): pygame.K_LEFT, (1, 0): pygame.K_RIGHT}


@pytest.fixture
def keys(monkeypatch):
    k = Keys()
    monkeypatch.setattr(pygame.key, "get_pressed", lambda: k)
    return k


def play_on(app, until=lambda: False):
    """Read (and fight) through whatever is on screen until the player can walk again."""
    for _ in range(4000):
        ow = app.scenes[0]
        if until() or app.scenes[-1] is ow and not (ow.script or ow.entered or ow.pending_warp or ow.fade):
            return
        if top(app) == "Battle" and app.scenes[-1].mode == "command":
            tap(app, pygame.K_z)
        if top(app) == "Overworld":
            run(app, 3)
        else:
            tap(app, pygame.K_z)
    raise AssertionError(f"stuck in {top(app)}")


def press(app, keys, d, frames=1):
    keys.held.add(ARROWS[d])
    run(app, frames)
    keys.held.clear()


def walk_to(app, keys, goal):
    """Walk by holding the arrow keys, along the shortest way to a tile."""
    ow, state = app.scenes[0], app.state
    start = tuple(state.pos)
    came, queue = {start: None}, deque([start])
    while queue and goal not in came:
        x, y = queue.popleft()
        for dx, dy in ARROWS:
            n = (x + dx, y + dy)
            passable = n == goal or n not in ow.map.warps
            if n not in came and passable and not ow.map.blocked(*n) and n not in {(a.x, a.y) for a in ow.npcs}:
                came[n] = (x, y)
                queue.append(n)
    path = [goal]
    while path[-1] != start:
        path.append(came[path[-1]])
    path.reverse()
    for (ax, ay), (bx, by) in itertools.pairwise(path):
        map_id = state.map_id
        press(app, keys, (bx - ax, by - ay))
        run(app, 20)
        interrupted = state.map_id != map_id or ow.pending_warp or ow.script or top(app) != "Overworld"
        assert state.pos == (bx, by) or interrupted


def use(app, keys, stand, d):
    """Walk to a tile, face something solid and press confirm."""
    walk_to(app, keys, stand)
    press(app, keys, d)
    tap(app, pygame.K_z)


def test_chapter_one_plays_from_new_game_to_the_flight_home(app, keys):
    random.seed(0)
    app.push(Title(app))
    run(app, 5)
    tap(app, pygame.K_RETURN)
    state = app.state
    assert top(app) == "Card"
    assert [m.id for m in state.party] == ["jason"] and state.italos == 950

    # The forge: he buys the sword, and Daniel stops him at the door.
    play_on(app)
    assert "white_sword" in state.flags and state.italos == 0
    daniel = app.scenes[0].npcs[0]
    assert (daniel.x, daniel.y) == (5, 3) and not daniel.carrying  # back at his anvil, sword handed over
    assert app.scenes[0].player.look["sword"] == "white"
    walk_to(app, keys, (6, 7))
    play_on(app)
    assert "spar" in state.flags
    walk_to(app, keys, (6, 8))
    play_on(app)
    assert (state.map_id, state.pos) == ("sealenski", (26, 5))

    # The inn and the cave are shut to him until their time, and the east road all chapter.
    use(app, keys, (34, 5), (0, -1))
    assert top(app) == "Dialogue"
    play_on(app)
    use(app, keys, (4, 11), (0, -1))
    play_on(app)
    walk_to(app, keys, (39, 6))
    play_on(app)
    assert state.map_id == "sealenski"

    use(app, keys, (6, 5), (0, -1))
    play_on(app)
    assert state.map_id == "home" and "home_evening" in state.flags
    assert state.pos == (4, 3) and app.scenes[0].player.facing == "right"  # by the fire, across from Sierra
    walk_to(app, keys, (5, 8))
    play_on(app)

    use(app, keys, (34, 5), (0, -1))
    play_on(app)
    assert state.map_id == "inn" and "Amelia" in {n.data["name"] for n in app.scenes[0].npcs}
    use(app, keys, (13, 3), (1, 0))
    play_on(app)
    assert "inn_friends" in state.flags
    assert {"Eric", "Katelyn"} <= {n.data["name"] for n in app.scenes[0].npcs}
    walk_to(app, keys, (7, 9))
    play_on(app)

    use(app, keys, (7, 11), (0, -1))
    play_on(app)
    assert state.map_id == "sea_cave"
    use(app, keys, (4, 4), (-1, 0))
    play_on(app, until=lambda: "chapter_1_done" in state.flags)
    run(app, 3)
    assert (state.map_id, state.pos) == ("home", (5, 6))


def test_rest_and_win_a_battle(app, keys):
    random.seed(0)
    app.push(Title(app))
    tap(app, pygame.K_RETURN)
    play_on(app)

    # Rest with Sierra: stand beside her and talk, in the evening after she has sent him out.
    app.state.flags.add("home_evening")
    app.scenes[0].load_map("home", (6, 3), "right")
    app.state.party[0].hp = 1
    run(app, 30)
    tap(app, pygame.K_z)
    assert top(app) == "Dialogue"
    play_on(app)
    assert app.state.party[0].hp == app.state.party[0].max_hp

    # Win a battle by always choosing Fight on the first target.
    app.push(Battle(app, ["pirate_raider"]))
    for _ in range(3000):
        if top(app) != "Battle":
            break
        if app.scenes[-1].mode == "command":
            tap(app, pygame.K_z)
            tap(app, pygame.K_z)
        else:
            run(app, 5)
    assert top(app) == "Overworld"
    assert app.state.italos > 0


def test_losing_sends_the_party_home(app):
    app.state = GameState.new_game()
    app.state.set_party(["jason", "collin"])
    app.push(Overworld(app))
    ow = app.scenes[-1]
    ow.load_map("snowy_plains", (3, 4), "down")
    italos = app.state.italos
    for m in app.state.party:
        m.hp = 0
    app.push(Battle(app, ["pirate_brute"], on_defeat=ow.after_defeat))
    for _ in range(2000):
        if top(app) != "Battle":
            break
        run(app, 5)
    assert app.state.map_id == "sealenski"
    assert all(m.hp == m.max_hp for m in app.state.party)
    assert app.state.italos == italos // 2
