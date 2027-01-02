"""Bear the Cost: great moves ask who pays for them (docs/plans/2026-12-31-burdens-and-bear-the-cost-plan.md)."""
import pytest

from game import data
from game.battle import rules
from game.engine import ui
from game.scenes import battle as scene
from game.scenes.battle import Battle
from game.state import GameState, make_enemy, make_party_member, raise_to

TOLLS = data.load("tolls")
PARTY = ["jason", "collin", "eric", "katelyn"]


def _party(ids=PARTY, level=12):
    return [raise_to(make_party_member(i), level) for i in ids]


@pytest.fixture
def battle(app):
    """Jason's turn, with everyone who can help beside him."""
    app.state = GameState.new_game()
    app.state.party = _party()
    b = Battle(app, ["brown_bear"])
    app.push(b)
    b.actor = b.party[0]
    b.messages.clear()
    b.open_commands()
    return b


def _ask(battle, skill="finish_it"):
    """As far as the question of who carries it."""
    battle.sub = ("skill", battle.actor.skills, ui.Menu(battle.actor.skills))
    battle.ready(("skill", skill), [battle.enemies[0]])
    return battle.sub[1]


def test_holding_back_is_the_move_as_it_was(monkeypatch):
    monkeypatch.setattr(rules.random, "uniform", lambda a, b: 1)
    monkeypatch.setattr(rules.random, "random", lambda: 0.99)
    jason = _party()[0]

    def harm(power):
        bear = make_enemy("brown_bear")
        bear.max_hp = bear.hp = 999
        rules.use_skill(jason, "finish_it", [bear], power)
        return 999 - bear.hp
    assert harm(1) < harm(TOLLS["power"])
    hp = jason.hp
    assert rules.pay_toll(jason, "hold", []) == [] and jason.hp == hp


def test_helping_never_knocks_anyone_out():
    for member_id in data.party():
        user, helper = _party(["collin" if member_id == "jason" else "jason", member_id])
        for hp in range(1, helper.max_hp + 1):
            helper.hp, helper.mp, helper.spent = hp, helper.max_mp, False
            helper.boosts.clear()
            if rules.helpers(user, [user, helper]):
                user.hp = user.max_hp
                rules.pay_toll(user, "with", [helper])
                assert helper.hp >= 1 and helper.mp >= 0, (member_id, hp)


def test_each_carries_it_in_their_own_way():
    jason, collin, eric, katelyn = party = _party()
    rules.pay_toll(jason, "everyone", rules.helpers(jason, party))
    assert jason.hp == jason.max_hp - round(jason.max_hp * 0.1)
    assert collin.spent and collin.hp == collin.max_hp
    assert eric.hp < eric.max_hp and eric.boosts["atk"][0] == 1
    assert katelyn.mp == katelyn.max_mp - 6 and katelyn.hp == katelyn.max_hp


def test_only_those_able_to_help_are_offered():
    jason, collin, eric, katelyn = party = _party()
    collin.spent, katelyn.mp, eric.ailments = True, 5, {"bound": 1}
    assert rules.helpers(jason, party) == []
    assert [c for c, _ in rules.tolls(jason, party)] == ["hold", "alone"]
    mark = _party(["mark"])[0]
    assert rules.helpers(jason, [jason, mark])
    mark.hp = mark.max_hp // 2
    assert not rules.helpers(jason, [jason, mark])


def test_eldera_is_never_shared(battle):
    battle.actor.spells = ["ircta"]
    battle.sub = ("eldera", ["ircta"], ui.Menu(["Ircta"]))
    battle.ready(("eldera", "ircta"), battle.enemies)
    assert [c for c, _ in battle.sub[1]] == ["hold", "alone"]


def test_cancelling_spends_nothing(battle):
    before = [(m.hp, m.mp, m.spent) for m in battle.party]
    _ask(battle)
    battle.app.input._pressed.add("cancel")
    battle.update(0)
    assert battle.mode == "submenu" and battle.sub[0] == "skill"
    assert before == [(m.hp, m.mp, m.spent) for m in battle.party]


def test_the_choice_is_carried_out(battle):
    ways = _ask(battle)
    battle.sub[2].index = next(i for i, (_, who) in enumerate(ways) if [m.id for m in who] == ["collin"])
    battle.app.input._pressed.add("confirm")
    battle.update(0)
    jason, collin = battle.party[:2]
    assert collin.spent and jason.hp < jason.max_hp and jason.mp == jason.max_mp - 11


def test_the_player_is_told_when_it_would_be_too_much(battle):
    _ask(battle)
    jason = battle.actor
    assert "fall" not in battle.toll_line("alone", [])
    jason.hp = rules.toll(jason, "alone")
    assert "fall" in battle.toll_line("alone", [])
    battle.state.flags.add("faith_door")
    assert "fall" not in battle.toll_line("alone", [])


def test_faith_saves_jason_once_a_battle():
    jason, collin = _party(["jason", "collin"])
    for hp, left in ((5, 1), (1, 0)):
        jason.hp = hp
        rules.pay_toll(jason, "alone", [], {"faith_door"})
        assert jason.hp == left
    rules.settle(jason)
    jason.hp = 5
    rules.pay_toll(jason, "alone", [], {"faith_door"})
    assert jason.hp == 1
    collin.hp = 5
    rules.pay_toll(collin, "alone", [], {"faith_door"})
    assert not collin.alive


def test_life_cures_whoever_helps_jason():
    jason, eric = _party(["jason", "eric"])
    for flags, left in ((set(), 2), ({"life_door"}, 1)):
        eric.ailments = {"burning": 2, "poisoned": 2}
        rules.pay_toll(jason, "with", [eric], flags)
        assert len(eric.ailments) == left


def test_a_toll_fits_on_the_screen(battle):
    for ids in (PARTY, ["jason", "serpirca", "amptavaeen", "menistra"], ["jason", "vithia", "behemoth", "aguardia"]):
        battle.party[:] = _party(ids, 23)
        battle.actor = battle.party[0]
        for choice, who in _ask(battle):
            width, height = battle.sub[2].size()
            assert height <= scene.H - 60
            battle.actor.hp = 1  # with the warning
            assert len(ui.wrap(battle.toll_line(choice, who), scene.W - 56 - width)) <= 3, (choice, ids)
            battle.actor.hp = battle.actor.max_hp


def test_a_words_own_price_is_told_with_its_toll(battle):
    jason, cost = battle.actor, data.eldera()["ircta"]["cost"]
    jason.mp = 0
    battle.sub = ("eldera", ["ircta"], ui.Menu(["Ircta"]))
    battle.ready(("eldera", "ircta"), battle.enemies)
    for choice, _ in battle.sub[1]:
        line = battle.toll_line(choice, [])
        assert f"{cost * rules.HP_PER_MISSING_MP} HP" in line
        assert len(ui.wrap(line, scene.W - 56 - battle.sub[2].size()[0])) <= 3


@pytest.mark.parametrize("foe", ["brown_bear", "pirate_raider"])  # one leaves no Italos, the other does
@pytest.mark.parametrize("reserve", [False, True])
def test_falling_with_the_last_foe(app, foe, reserve):
    """A win if anyone is left to step in, and a defeat if nobody is."""
    app.state = GameState.new_game()
    app.state.party = _party([*PARTY, "vithia"] if reserve else ["jason"])
    lost = []
    app.scenes = []
    b = Battle(app, [foe], on_defeat=lambda: lost.append(True))
    app.push(Battle(app, [foe]))  # something for the battle to come back to
    app.push(b)
    b.messages.clear()
    jason, bear = b.party[0], b.enemies[0]
    for m in b.party[1:]:
        m.hp = 0
    b.actor, jason.hp, bear.hp = jason, 5, 1
    b.carry_out(("skill", "finish_it"), [bear], "alone", [])
    for _ in range(3000):
        if app.scenes[-1] is not b:
            break
        b.update(0.05)
    assert app.scenes[-1] is not b and not jason.alive
    assert bool(lost) != reserve


def test_a_word_shows_what_it_takes(battle):
    battle.actor.mp = 3
    assert battle.price(9) == "3 MP + 12 HP"
    battle.actor.mp = 0
    assert battle.price(9) == "18 HP"
    battle.actor.mp = 20
    assert battle.price(9) == "9 MP"


def test_mp_does_not_come_back_by_waiting_or_by_levelling():
    jason = _party()[0]
    jason.mp = 5
    rules.defend(jason)
    assert jason.mp == 5
    raise_to(jason, jason.level + 1)
    assert jason.mp == 5 + data.party()["jason"]["growth"]["max_mp"]
