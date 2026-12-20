"""Drive the real game loop headlessly: title -> overworld -> battle -> back."""
import random

import pygame

from game.scenes.battle import Battle
from game.scenes.title import Title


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


def test_new_game_walk_talk_and_win_a_battle(app, monkeypatch):
    keys = Keys()
    monkeypatch.setattr(pygame.key, "get_pressed", lambda: keys)
    random.seed(0)

    app.push(Title(app))
    run(app, 5)
    tap(app, pygame.K_RETURN)
    assert top(app) == "Overworld"

    # Walk one tile down the path.
    start = app.state.pos
    keys.held.add(pygame.K_DOWN)
    run(app, 10)
    keys.held.clear()
    run(app, 10)
    assert app.state.pos == (start[0], start[1] + 1)

    # Rest with Sierra: stand above her and talk.
    ow = app.scenes[-1]
    ow.load_map("sealenski", (4, 6), "down")
    app.state.party[0].hp = 1
    tap(app, pygame.K_z)
    assert top(app) == "Dialogue"
    for _ in range(10):
        if top(app) != "Dialogue":
            break
        tap(app, pygame.K_z, 40)
    assert top(app) == "Overworld"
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
    assert app.state.italos > 50


def test_losing_sends_the_party_home(app):
    app.push(Title(app))
    tap(app, pygame.K_RETURN)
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
