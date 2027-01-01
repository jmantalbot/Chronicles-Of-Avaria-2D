"""A party bigger than the battle party: the first few fight, the rest wait in reserve."""
import pygame

from game import data
from game.battle import rules
from game.engine import art
from game.scenes.battle import PARTY_SLOTS, Battle
from game.scenes.overworld import Overworld
from game.state import GameState, make_party_member


def _big_party(app, n):
    app.state = GameState.new_game()
    app.state.party = [make_party_member(["jason", "collin"][i % 2]) for i in range(n)]
    return app.state.party


def test_only_the_battle_party_fights_and_every_size_has_slots(app):
    party = _big_party(app, rules.BATTLE_PARTY_SIZE + 1)
    battle = Battle(app, ["pirate_raider"])
    assert battle.party == party[:rules.BATTLE_PARTY_SIZE]
    assert battle.reserve() == party[rules.BATTLE_PARTY_SIZE:]
    assert all(len(PARTY_SLOTS[n]) == n for n in range(1, rules.BATTLE_PARTY_SIZE + 1))


def test_swapping_trades_places_with_the_reserve(app):
    party = _big_party(app, rules.BATTLE_PARTY_SIZE + 1)
    battle = Battle(app, ["pirate_raider"])
    out, into = party[1], party[-1]
    battle.swap_in(out, into)
    assert battle.party[1] is into
    assert app.state.party[-1] is out
    assert battle.reserve() == [out]


def test_a_reserve_member_takes_a_fallen_place(app):
    party = _big_party(app, rules.BATTLE_PARTY_SIZE + 1)
    battle = Battle(app, ["pirate_raider"])
    waiting = party[-1]
    for m in battle.party:
        m.hp = 0
    battle.next_turn()
    assert battle.party[0] is waiting
    assert battle.mode == "messages"
    assert "joins the fight" in battle.messages[-1][0]


def test_every_member_has_every_pose_and_nothing_is_cut_off(app):
    jason, eric = (data.party()[m]["look"] for m in ("jason", "eric"))
    swords = [data.weapons()[w]["look"] for w in ("white_sword", "black_sword", "green_sword")]
    armed = [{**jason, **s} for s in swords] + [{**eric, **data.weapons()["golden_trident"]["look"]}]
    armed += [{**jason, **a["look"]} for a in data.load("armour").values()]
    plain = pygame.image.tobytes(art.battler(jason), "RGBA")
    assert all(pygame.image.tobytes(art.battler(look), "RGBA") != plain for look in armed)
    for look in [m["look"] for m in data.party().values()] + armed:
        for pose in art.BATTLER_POSES:
            img = art.battler(look, pose)
            seen = img.get_bounding_rect()
            assert 0 < seen.left and seen.right < img.get_width() and seen.top > 0, (look["sprite"], pose)
    for look in [m["look"] for m in data.party().values()] + [{"sprite": "phoenix"}]:
        for facing in ("down", "left", "right", "up"):
            assert art.person(look, facing).get_bounding_rect().h > 0


def test_the_party_walks_in_the_leaders_footsteps(app):
    app.state = state = GameState.new_game()
    state.set_party(["jason", "collin"])
    state.map_id, state.pos = "sealenski", (10, 6)
    ow = Overworld(app)
    ow.entered = False
    for d in ("right", "right", "down"):
        assert ow.player.try_step(d, ow.map, [])
        ow.follow(1)
    assert (ow.player.x, ow.player.y) == (12, 7)
    assert [(f.member.id, f.x, f.y) for f in ow.followers] == [("collin", 12, 6)]


def test_a_second_rider_keeps_pace_and_never_shares_a_tile(app, monkeypatch):
    held = set()
    monkeypatch.setattr(pygame.key, "get_pressed", lambda: type("Keys", (), {"__getitem__": lambda _, k: k in held})())
    app.state = state = GameState.new_game()
    state.set_party(["jason", "collin"])
    state.flags |= {"chapter_1_done", "raid", "morning_after", "horses"}
    state.map_id, state.pos = "snowy_plains", (8, 3)
    ow = Overworld(app)
    app.push(ow)
    ow.entered, ow.map.encounters = False, None
    jason, (collin,) = ow.player, ow.followers
    assert jason.mount and collin.mount
    for key, frames in ((pygame.K_RIGHT, 150), (pygame.K_LEFT, 90), (pygame.K_RIGHT, 90)):
        held.clear()
        held.add(key)
        stood = []
        for _ in range(frames):
            app.step(1 / 60)
            assert (jason.x, jason.y) != (collin.x, collin.y)
            stood.append(not collin.moving)
        assert not any(stood[-20:])                    # no stopping at each tile
        assert collin.facing == jason.facing
        assert abs(jason.px - collin.px) == 64         # two tiles behind, exactly in step


def test_changing_swords_changes_what_is_drawn():
    jason = GameState.new_game().party[0]
    jason.equip("white_sword")
    assert jason.look["sword"] == "white"
    jason.equip("black_sword")
    assert jason.weapon == "black_sword" and jason.look["sword"] == "black"
