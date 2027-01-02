"""Saving in a slot from the pause menu, and continuing from the title screen."""
import json
from dataclasses import fields

from game import jump, save
from game.scenes.overworld import Overworld
from game.scenes.pause import PauseMenu
from game.scenes.slots import Slots
from game.scenes.title import Title
from game.state import GameState, spend_point


def _press(app, *actions):
    for action in actions:
        app.input._pressed = {action}
        app.scenes[-1].update(0)
    app.input.consume()


def _far_along():
    state = jump.state_before("new_names")
    jason, collin, vithia = state.party[:3]
    spend_point(jason, "atk")
    jason.equip("black_sword")
    collin.hp, vithia.mp = 7, 3
    state.set_party(["jason", "vithia"])  # Collin is away, and must come back as he was
    return state


def test_a_state_comes_back_as_it_was(app):
    state = _far_along()
    save.write(0, state)
    back = save.read(0)
    for was, now in zip([*state.party, *state.away.values()], [*back.party, *back.away.values()], strict=True):
        assert vars(was) == vars(now)
    for field in {f.name for f in fields(GameState)} - {"party", "away"}:
        assert getattr(back, field) == getattr(state, field), field
    assert save.read(1) is None


def test_save_from_the_menu_and_continue_from_the_title(app):
    app.state = _far_along()
    app.replace_all(Overworld(app))
    app.push(PauseMenu(app))
    _press(app, "down", "down", "down", "down", "confirm")
    assert isinstance(app.scenes[-1], Slots)
    _press(app, "down", "confirm")
    app.state.italos = 77
    _press(app, "confirm", "confirm")  # the slot is taken now, and "Keep it" comes first
    assert save.read(1).italos != 77
    _press(app, "confirm", "down", "confirm")
    assert save.read(1).italos == 77
    _press(app, "cancel")
    assert isinstance(app.scenes[-1], PauseMenu)

    app.state = None
    app.replace_all(Title(app))
    _press(app, "confirm", "confirm")  # Continue; the first slot is empty
    assert isinstance(app.scenes[-1], Slots)
    _press(app, "down", "confirm")
    assert isinstance(app.scenes[-1], Overworld) and app.state.italos == 77
    app.step(0.1)


def test_a_damaged_save_is_shown_and_can_be_written_over(app):
    app.state = GameState.new_game()
    save.write(0, app.state)
    good = save.path(0).read_text()
    nobody = json.dumps({**json.loads(good), "party": []})
    stranger = json.dumps({**json.loads(good), "companions": ["nobody"]})
    thing = json.dumps({**json.loads(good), "items": {"nothing": 1}})
    for text in ("{", "[]", good.replace('"forge"', '"nowhere"'), nobody, stranger, thing):
        save.path(0).write_text(text)
        assert Slots(app).states[0] == "damaged"
    slots = Slots(app, saving=True)
    app.push(slots)
    slots.draw(app.screen)
    _press(app, "confirm", "down", "confirm")
    assert slots.states[0].map_id == "forge"


def test_an_older_save_brings_its_companions_into_the_party():
    state = jump.state_before("brothers")
    saved = state.to_dict()
    saved["party"] = [m for m in saved["party"] if m["id"] in ("jason", "collin")]
    saved["companions"] = ["eric", "katelyn"]
    del saved["order"]
    back = GameState.from_dict(saved)
    assert [(m.id, m.level) for m in back.party] == [(m.id, m.level) for m in state.party]
