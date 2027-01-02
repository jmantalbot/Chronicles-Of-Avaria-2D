"""Weak points, openings, rushes, ailments, boosts and bonds."""
import random

import pytest

from game import data
from game.battle import rules
from game.scenes.battle import Battle
from game.state import Combatant, GameState, make_enemy, make_party_member, raise_to

KINDS = {"cut", "pierce", "blunt", "fire", "water", "wind", "earth"}


@pytest.fixture(autouse=True)
def no_luck(monkeypatch):
    """No critical hits, and every ailment takes."""
    monkeypatch.setattr(rules, "CRIT_CHANCE", 0)
    monkeypatch.setattr(random, "random", lambda: 0.0)


def _member(name, level=12):
    return raise_to(make_party_member(name), level)


def _battle(app, foes, party=("jason", "collin", "eric", "vithia")):
    app.state = GameState.new_game()
    app.state.party = [_member(m) for m in party]
    battle = Battle(app, foes)
    app.push(battle)
    battle.messages.clear()
    battle.actor = battle.party[0]
    return battle


def _play(battle):
    """Let every message and blow run, until someone must choose."""
    for _ in range(2000):
        battle.update(1 / 60)
        if battle.mode == "command":
            return
    raise AssertionError("nobody was asked to act")


def test_a_skill_that_finds_a_weak_point_knocks_down_and_a_plain_blow_does_not():
    collin, bear = _member("collin"), make_enemy("arctian_bear")
    bear.max_hp = bear.hp = 999
    rules.attack(collin, bear)
    assert not bear.down and not collin.again and bear.seen == ["pierce"]
    rules.use_skill(collin, "aimed_shot", [bear])
    assert bear.down and collin.again
    collin.again = False
    rules.use_skill(collin, "aimed_shot", [bear])
    assert not collin.again  # it is down already
    rules.begin_turn(bear)
    assert not bear.down


def test_resistance_halves_a_blow():
    jason, plain, tough = _member("jason"), make_enemy("old_wolf"), make_enemy("old_wolf")
    plain.defn = tough.defn = 0
    plain.hp = tough.hp = plain.max_hp = tough.max_hp = 9999
    tough.resist = ["cut"]
    for e in (plain, tough):
        random.seed(1)
        rules.attack(jason, e)
    assert abs((plain.max_hp - plain.hp) / 2 - (tough.max_hp - tough.hp)) <= 1


def test_an_opening_means_another_turn_and_every_foe_down_means_a_rush(app):
    battle = _battle(app, ["old_wolf", "old_wolf"])
    jason = battle.actor
    for e in battle.enemies:
        e.max_hp = e.hp = 2000
    for e in battle.enemies:
        battle.act(rules.use_skill(jason, "pommel", [e]), battle.blow())
        _play(battle)
        assert battle.actor is jason
    assert battle.menu.options[battle.menu.index] == "Rush"
    before = [e.hp for e in battle.enemies]
    battle.act(rules.rush(battle.party, battle.enemies), battle.blow())
    assert all(e.hp < hp and not e.down for e, hp in zip(battle.enemies, before, strict=True))


def test_what_is_learned_about_a_foe_is_remembered_and_saved(app):
    battle = _battle(app, ["pack_leader"])
    rules.attack(battle.actor, battle.enemies[0])
    state = GameState.from_dict(app.state.to_dict())
    assert state.known == {"pack_leader": ["cut"]}
    old = app.state.to_dict()
    del old["known"]
    assert GameState.from_dict(old).known == {}


def test_boosts_undo_each_other_and_wear_off():
    eric = _member("eric")
    strong = {"boost": {"atk": 1}}
    rules.affect(strong, eric)
    assert rules.now(eric, "atk") == eric.atk * rules.RAISED
    rules.affect({"boost": {"atk": -1}}, eric)
    assert rules.now(eric, "atk") == eric.atk
    rules.affect(strong, eric)
    for _ in range(rules.BOOST_TURNS):
        rules.begin_turn(eric)
    assert not eric.boosts


def test_the_bound_lose_a_turn_but_a_boss_will_not_be_held():
    eric, wolf, boss = _member("eric"), make_enemy("old_wolf"), make_enemy("black_hound")
    rules.use_skill(eric, "throw_net", [wolf])
    assert rules.begin_turn(wolf)[1] is False and rules.begin_turn(wolf)[1] is True
    rules.use_skill(eric, "throw_net", [boss])
    assert not boss.ailments


def test_poison_can_be_cured_and_can_kill():
    collin, jason = _member("collin"), _member("jason")
    jason.ailments, jason.hp = {"poisoned": 3}, 1
    assert rules.begin_turn(jason)[1] is False and not jason.alive
    jason.ailments, jason.hp = {"poisoned": 3}, 50
    rules.use_skill(collin, "dress_wound", [jason])
    assert not jason.ailments and jason.hp > 50


def test_a_bond_costs_both_and_takes_the_partners_turn():
    jason, collin, wolf = _member("jason"), _member("collin"), make_enemy("old_wolf")
    (bond, partner), = rules.bonds(jason, [jason, collin])
    assert (bond, partner) == ("brothers", collin)
    cost = data.load("bonds")[bond]["cost"]
    rules.use_bond(jason, collin, bond, [wolf])
    assert jason.mp == jason.max_mp - cost and collin.mp == collin.max_mp - cost
    assert not rules.bonds(jason, [jason, collin])
    assert rules.begin_turn(collin)[1] is False and rules.begin_turn(collin)[1] is True


def test_everyone_has_a_bond_with_jason_or_another_and_none_is_doubled():
    pairs = [frozenset(b["with"]) for b in data.load("bonds").values()]
    assert set().union(*pairs) == set(data.party()) and len(set(pairs)) == len(pairs)


def test_nothing_but_wounds_outlasts_a_battle(app):
    app.state = GameState.new_game()
    jason = app.state.party[0]
    jason.boosts, jason.ailments, jason.spent = {"atk": (1, 2)}, {"poisoned": 2}, True
    Battle(app, ["wolf"])
    assert not jason.boosts and not jason.ailments and not jason.spent


def test_an_old_save_learns_what_has_been_added_since():
    saved = {**_member("collin", 6).to_dict(), "skills": ["aimed_shot", "twin_arrows"]}
    skills = Combatant.from_dict(saved).skills
    assert "find_the_gap" in skills and "long_shot" not in skills and len(skills) == len(set(skills))


def test_the_data_speaks_of_kinds_and_conditions_that_exist():
    words = data.load("conditions")
    assert set(words["kinds"]) == KINDS
    moves = [*data.skills().values(), *data.eldera().values(), *data.load("bonds").values()]
    moves += [e["trick"] for e in data.enemies().values() if "trick" in e]
    for move in moves:
        assert move.get("kind", "cut") in KINDS and move.get("element", "fire") in KINDS
        assert move.get("ailment", ["poisoned"])[0] in words["ailments"]
        assert set(move.get("boost", {})) <= set(words["boosts"])
    for enemy in data.enemies().values():
        weak, resist = set(enemy.get("weak", [])), set(enemy.get("resist", []))
        assert weak | resist <= KINDS and not weak & resist
