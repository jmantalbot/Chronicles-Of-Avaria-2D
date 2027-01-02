"""The pause menu, driven by its own actions."""
from game import jump
from game.scenes.overworld import Overworld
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


def test_choosing_who_fights(app):
    app.state = state = GameState.new_game()
    state.set_party(["jason", "collin", "eric", "vithia"])
    assert "Line-Up" not in PauseMenu(app).menu.options  # everyone does
    state.set_party(["jason", "collin", "eric", "vithia", "katelyn"])
    menu = PauseMenu(app)
    app.push(menu)
    _press(app, menu, "down", "confirm")
    assert menu.line_up.options == ["Collin", "Eric", "Vithia"]  # the leader always fights
    _press(app, menu, "down", "confirm", "cancel", "down", "confirm", "confirm")
    assert [m.id for m in state.party] == ["jason", "collin", "katelyn", "vithia", "eric"]
    _press(app, menu, "cancel")
    assert menu.line_up is None and app.scenes[-1] is menu
    for page in ("party", "skills", "weapons"):
        menu.page = page
        menu.draw(app.screen)


def test_changing_one_weapon_leaves_the_others_alone(app):
    app.state = state = jump.state_before("band_of_brothers")
    ow = Overworld(app)
    app.replace_all(ow)
    menu = PauseMenu(app)
    app.push(menu)
    held = {m.id: m.weapon for m in state.party}
    menu.menu.index = menu.menu.options.index("Weapons")
    _press(app, menu, "confirm")
    assert menu.arming.options == ["Jason", "Collin", "Eric"]
    _press(app, menu, "confirm")
    assert state.party[0].weapon != held["jason"] and ow.player.look.get("serpent")
    assert all(m.weapon == held[m.id] for m in state.party[1:])
    _press(app, menu, "down", "down", "confirm")
    eric = next(f for f in ow.followers if f.member.id == "eric")
    assert eric.member.weapon == "fish_spear" and eric.look["sword"] == "fish_spear"
    menu.draw(app.screen)


def test_a_new_line_up_stays_where_it_stood(app):
    app.state = state = jump.state_before("band_of_brothers")
    ow = Overworld(app)
    app.replace_all(ow)
    for i, f in enumerate(ow.followers):
        f.x = i
    stood = {f.member.id: f.x for f in ow.followers}
    state.choose(state.party[1], state.party[5])
    ow.follow(0)
    assert [f.member for f in ow.followers] == state.others()
    assert {f.member.id: f.x for f in ow.followers} == stood
