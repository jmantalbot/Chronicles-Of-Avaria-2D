"""Battles the story controls: ones you must lose, and Daniel's sparring lesson."""
import random

import pytest

from game.scenes.battle import Battle
from game.state import GameState


def _play(app, battle, choose):
    """Play to the end by calling the battle's own menus; `choose` picks a command name."""
    app.push(battle)
    for _ in range(20000):
        if battle not in app.scenes:
            return
        if battle.mode == "command":
            battle.menu.index = battle.menu.options.index(choose(battle))
            assert battle.menu.enabled[battle.menu.index]
        app.input._pressed.add("confirm") if battle.mode != "messages" or battle.wait else None
        app.step(0.1)
    raise AssertionError("the battle never ended")


@pytest.mark.parametrize("command", ["Fight", "Defend"])
@pytest.mark.parametrize("fighter,step", [
    ("collin", {"losing_battle": ["pirate_raider"], "then": ["pirate_raider", "pirate_raider"],
                "more": "More come.", "defeat": "Down."}),
    ("jason", {"losing_battle": ["pirate_captain"], "then": ["pirate_captain"], "more": "More.", "defeat": "Down."}),
])
def test_losing_battles_always_end_in_defeat(app, fighter, step, command):
    random.seed(4)
    app.state = GameState.new_game()
    app.state.set_party([fighter])
    app.state.items = {"medicine": 3}
    app.push(Battle(app, ["pirate_raider"]))  # something underneath to return to
    _play(app, Battle(app, step["losing_battle"], step=step), lambda b: command)
    assert not app.state.party[0].alive
    assert app.state.items == {"medicine": 3}


def test_collin_beats_the_first_raider_and_faces_two_more(app):
    app.state = GameState.new_game()
    battle = Battle(app, ["pirate_raider"], step={"losing_battle": ["pirate_raider"], "more": "More come.",
                                                   "then": ["pirate_raider", "pirate_raider"], "defeat": ""})
    battle.enemies[0].hp = 0
    battle.next_turn()
    assert len(battle.enemies) == 2 and all(e.alive for e in battle.enemies)


def test_sparring_teaches_one_command_at_a_time(app):
    random.seed(0)
    app.state = GameState.new_game()
    app.state.set_party(["jason"])
    app.state.items = {"dried_fish": 1, "medicine": 1}
    lessons = [{"do": d, "say": ["..."]} for d in ("Fight", "Item", "Defend", "Fight")]
    step = {"sparring": ["daniel"], "lessons": lessons, "end": ["Enough."]}
    seen = []

    def choose(b):
        allowed = [o for o, on in zip(b.menu.options, b.menu.enabled, strict=True) if on]
        assert len(allowed) == 1
        if not seen or seen[-1] != (len(b.lessons), allowed[0]):
            seen.append((len(b.lessons), allowed[0]))
        return allowed[0]

    app.push(Battle(app, ["pirate_raider"]))
    _play(app, Battle(app, ["daniel"], step=step), choose)
    assert [s[1] for s in seen] == ["Fight", "Item", "Defend", "Fight"]
    assert app.state.party[0].alive and app.state.items == {"dried_fish": 1}
