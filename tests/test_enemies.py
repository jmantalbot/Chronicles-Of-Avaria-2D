"""The battle enemies' sheets, and the bosses nobody has to fight."""
import pytest
from playing import settle, talk

from game import data, jump
from game.engine import art
from game.scenes.battle import Battle
from game.scenes.overworld import Overworld

OPTIONAL = [(s["id"], s["on"]["talk"]) for s in data.story() if any("retreat" in step for step in s["do"])]


@pytest.mark.parametrize("name", sorted({e["sprite"] for e in data.enemies().values()}))
def test_every_enemy_has_a_sheet_with_all_its_poses(app, name):
    sheet = art._load("enemies", f"{name}.png")
    assert sheet.get_width() % len(art.ENEMY_POSES) == 0
    for pose in art.ENEMY_POSES:
        img = art.enemy(name, pose)
        seen = img.get_bounding_rect()
        assert 0 < seen.left and seen.right < img.get_width() and seen.top > 0, f"{pose} is cut off"


def _beside(app, scene_id):
    """On the map with the boss, having loaded it as a player walking in would."""
    app.state = jump.state_before(scene_id)
    app.state.facing = {"up": "down", "down": "up", "left": "right", "right": "left"}[app.state.facing]  # not yet
    ow = Overworld(app)
    app.replace_all(ow)
    settle(app, ow)
    return ow


@pytest.mark.parametrize("scene_id,name", OPTIONAL)
def test_an_optional_boss_can_be_walked_away_from_and_fought_again(app, scene_id, name):
    ow = _beside(app, scene_id)
    bag = dict(app.state.items)
    talk(ow, name)
    while not isinstance(app.scenes[-1], Battle):
        app.input._pressed.add("confirm")
        app.step(0.1)
    for m in app.state.party:  # and no one left to step in
        m.hp = 0
    app.scenes[-1].next_turn()
    settle(app, ow)
    assert scene_id not in app.state.flags and app.state.items == bag
    assert all(m.hp == m.max_hp for m in app.state.party)
    talk(ow, name)
    settle(app, ow)  # weakens the boss, and wins
    assert scene_id in app.state.flags and app.state.items != bag
    assert name not in [n.data["name"] for n in ow.npcs]


def test_the_boar_is_there_when_the_party_rides_in(app):
    jump.start(app, "the_capital")
    settle(app, app.scenes[0])
    assert "Old Bristleback" in [n.data["name"] for n in app.scenes[0].npcs]


def test_nobody_cheers_when_the_witch_dies(app):
    app.state = jump.state_before("the_black_pot")
    battle = Battle(app, ["witch_of_fenitas"])
    app.push(battle)
    battle.messages.clear()
    battle.enemies[0].hp = 0
    battle.next_turn()
    assert battle not in app.scenes and not battle.messages
