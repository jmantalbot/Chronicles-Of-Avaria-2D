"""A party bigger than the battle party: the first few fight, the rest wait in reserve."""
import pygame
import pytest

from game import data, jump, settings
from game.battle import rules
from game.engine import art
from game.scenes.battle import PARTY_SLOTS, Battle
from game.scenes.overworld import Overworld
from game.scenes.pause import PauseMenu
from game.state import GameState, make_party_member, raise_to, xp_to_next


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
    armed = [{**jason, **s} for s in swords]
    armed += [{**eric, **data.weapons()[w]["look"]} for w in ("golden_trident", "fish_spear")]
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


def test_everyone_who_ever_travels_with_the_party_can_fight():
    joined = {i for s in data.story() for step in s["do"] for i in step.get("party", [])}
    later = {i for v in data.load("volumes") for i in v["party"]}
    assert joined | later == set(data.party())
    for member in map(make_party_member, data.party()):
        assert member.skills or member.spells or member.id == "jason"


def test_swaps_and_a_fallen_leader_are_put_right_after_the_battle(app):
    app.state = state = GameState.new_game()
    state.set_party(["jason", "collin", "eric", "vithia", "katelyn"])
    before = list(state.party)
    battle = Battle(app, ["pirate_raider"])
    app.push(battle)
    before[0].hp = 0
    battle.next_turn()
    assert battle.party[0].id == "katelyn"
    battle.end()
    assert state.party == before


def test_those_who_wait_learn_too(app):
    app.state = state = GameState.new_game()
    state.set_party(["jason", "collin", "eric", "vithia", "katelyn"])
    battle = Battle(app, ["wolf"])
    battle.victory()
    assert len({(m.level, m.xp) for m in state.party}) == 1 and state.party[-1].xp


def test_the_players_four_stay_chosen_as_people_come_and_go():
    state = GameState.new_game()
    state.set_party(["jason", "collin", "eric", "vithia", "katelyn"])
    state.choose(state.party[1], state.party[4])
    state.set_party(["jason"])
    state.set_party(["jason", "vithia"])
    state.set_party(["jason", "collin", "eric", "vithia", "katelyn"])
    assert [m.id for m in state.party] == ["jason", "katelyn", "eric", "vithia", "collin"]
    state.set_party(["jason", "collin", "eric", "vithia", "serpirca", "mark"])
    assert [m.id for m in state.party] == ["jason", "eric", "vithia", "collin", "serpirca", "mark"]


def test_whoever_is_carried_fights_but_does_not_walk():
    state = GameState.new_game()
    state.set_party(["jason", "serpirca", "amelia"])
    assert not state.others()
    assert state.leader_look()["serpent"] and state.leader_look()["in_arms"]


@pytest.mark.parametrize("volume", data.load("volumes"), ids=lambda v: v["name"])
def test_a_later_volumes_party_can_be_tried(app, monkeypatch, volume):
    monkeypatch.setattr(settings, "DEV", True)
    app.state = state = GameState.new_game()
    app.push(Overworld(app))
    pause = PauseMenu(app)
    app.push(pause)
    pause.menu.index = pause.menu.options.index("Volumes")
    app.input._pressed = {"confirm"}
    pause.update(0)
    pause.volumes.index = pause.volumes.options.index(volume["name"])
    pause.update(0)
    assert app.scenes[-1] is not pause
    assert [m.id for m in state.party] == volume["party"]
    assert {m.level for m in state.party} == {volume["level"]}
    app.scenes[-1].draw(app.screen)
    for first in range(0, len(state.party), 4):  # everyone takes the field
        state.party = state.party[first:] + state.party[:first]
        Battle(app, ["wolf"]).draw(app.screen)


def test_an_animal_in_the_party_doesnt_ride(app):
    app.state = jump.state_before("the_gate")
    jump.join_volume(app.state, next(v for v in data.load("volumes") if "menistra" in v["party"]))
    ow = Overworld(app)
    app.push(ow)
    assert any(f.mount for f in ow.followers)
    assert all(not f.mount for f in ow.followers if f.member.id == "menistra")
    ow.draw(app.screen)


def test_later_fighters_stay_out_of_this_volume():
    joined = {i for s in data.story() for step in s["do"] for i in step.get("party", [])}
    assert not joined & {"sierra", "sofia", "behemoth", "aguardia", "devin", "calypso", "menistra"}


def test_amelia_walks_in_later_volumes_even_after_a_reload():
    state = jump.state_before("the_gate")
    state.set_party(["jason", "amelia"])
    assert state.leader_look()["in_arms"] and not state.others()
    jump.join_volume(state, data.load("volumes")[0])
    for st in (state, GameState.from_dict(state.to_dict())):
        assert "in_arms" not in st.leader_look() and "amelia" in [m.id for m in st.others()]


def test_beating_weaker_foes_is_still_a_victory(app):
    app.state = state = GameState.new_game()
    state.set_party(["jason", "collin"])
    jason, collin = state.party
    raise_to(jason, 20)
    battle = Battle(app, ["wolf"])
    app.push(battle)
    battle.messages.clear()
    battle.victory()
    said = " ".join(m[0] for m in battle.messages)
    assert "Victory!" in said and "Gained 1 to " in said
    assert jason.xp == 1 and (collin.level, collin.xp) != (1, 0)


def test_an_older_save_settles_on_the_new_curve():
    state = GameState.new_game()
    d = state.to_dict()
    d["party"][0]["xp"] = 19  # one short of a level, when level 2 took 20
    jason = GameState.from_dict(d).party[0]
    assert jason.level == 2 and 0 <= jason.xp < xp_to_next(2)
