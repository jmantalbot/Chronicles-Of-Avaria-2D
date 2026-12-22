"""The pause menu, driven by its own actions."""
from game.scenes.pause import PauseMenu
from game.state import GameState


def _press(app, menu, *actions):
    for action in actions:
        app.input._pressed = {action, "menu"} if action == "cancel" else {action}  # Escape is both
        menu.update(0)
    app.input.consume()


def test_points_are_spent_from_the_party_page(app):
    app.state = state = GameState.new_game()
    state.set_party(["jason", "collin"])
    jason, collin = state.party
    menu = PauseMenu(app)
    app.push(menu)

    _press(app, menu, "confirm")
    assert menu.picker is None  # nobody has a point

    jason.points, collin.points = 1, 2
    defn, hp = jason.defn, collin.max_hp
    _press(app, menu, "confirm", "confirm", "down", "down", "confirm")
    assert (jason.points, jason.defn) == (0, defn + 2)
    _press(app, menu, "confirm", "confirm")  # Collin is the only one left to choose
    assert (collin.points, collin.max_hp) == (1, hp + 8)
    _press(app, menu, "cancel", "cancel")
    assert menu.picker is None and app.scenes[-1] is menu and collin.points == 1
    _press(app, menu, "confirm", "menu")  # Start or Tab closes the whole menu
    assert menu not in app.scenes
