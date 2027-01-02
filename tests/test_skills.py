"""Choosing skills in battle, through the battle's own menus."""
from game.scenes.battle import Battle
from game.state import GameState


def _collins_turn(app, enemies):
    app.state = GameState.new_game()
    app.state.set_party(["collin"])
    battle = Battle(app, enemies)
    app.push(battle)
    collin = battle.actor = battle.party[0]
    collin.skills = ["twin_arrows", "arrow_rain"]
    battle.messages.clear()
    battle.open_commands()
    return battle, collin


def _confirm(app, battle):
    app.input._pressed = {"confirm"}
    battle.update(0)
    app.input.consume()


def _open_skills(app, battle):
    battle.menu.index = battle.menu.options.index("Skills")
    _confirm(app, battle)


def test_a_foe_stands_until_the_last_arrow_lands(app):
    battle, collin = _collins_turn(app, ["wolf"])
    wolf, = battle.enemies
    wolf.hp = wolf.max_hp = 30
    wolf.weak = []
    collin.atk = 12  # it takes both arrows
    _open_skills(app, battle)
    _confirm(app, battle)
    _confirm(app, battle)  # the only target
    assert collin.mp == collin.max_mp - 4 and not wolf.alive
    for _ in range(600):
        battle.update(1 / 60)
        if wolf in battle.still_to_hit():
            assert wolf not in battle.dying and wolf not in battle.gone and battle.shown[wolf] == 30
        if wolf in battle.gone:
            return
    raise AssertionError("the wolf never fell")


def test_a_skill_needs_enough_mp(app):
    battle, collin = _collins_turn(app, ["wolf", "wolf"])
    collin.mp = 5
    _open_skills(app, battle)
    battle.sub[2].index = 1
    _confirm(app, battle)
    assert battle.mode == "submenu" and collin.mp == 5  # Arrow Rain costs 6
    collin.mp = 6
    battle.mode = "command"
    _open_skills(app, battle)
    battle.sub[2].index = 1
    _confirm(app, battle)
    assert collin.mp == 0 and all(e.hp < e.max_hp for e in battle.enemies)
