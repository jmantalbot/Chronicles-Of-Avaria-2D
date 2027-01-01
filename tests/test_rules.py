"""Combat rules: damage, the cost of the Lingua Eldera, items, levelling."""
import random

from game import data
from game.battle import rules
from game.state import GameState, gain_xp, make_enemy, make_party_member, point_choices, spend_point


def setup_function():
    random.seed(0)


def test_attack_does_damage_and_can_defeat():
    jason, raider = make_party_member("jason"), make_enemy("pirate_raider")
    rules.attack(jason, raider)
    assert 0 <= raider.hp < raider.max_hp
    raider.hp = 1
    msgs = [m for m, _ in rules.attack(jason, raider)]
    assert not raider.alive and any("defeated" in m for m in msgs)


def test_eldera_costs_mp_then_hp():
    jason, raider = make_party_member("jason"), make_enemy("pirate_raider")
    cost = data.eldera()["ampta"]["cost"]
    rules.speak(jason, "ampta", [raider])
    assert jason.mp == jason.max_mp - cost and jason.hp == jason.max_hp
    jason.mp = 1
    rules.speak(jason, "ampta", [make_enemy("pirate_raider")])
    assert jason.mp == 0
    assert jason.hp == jason.max_hp - (cost - 1) * rules.HP_PER_MISSING_MP


def test_the_cost_can_knock_the_speaker_out():
    jason, raider = make_party_member("jason"), make_enemy("pirate_raider")
    jason.mp, jason.hp = 0, 1
    rules.speak(jason, "ampta", [raider])
    assert not jason.alive and raider.hp == raider.max_hp


def test_aicra_is_weak_to_fire():
    random.seed(1)
    jason = make_party_member("jason")
    weak, plain = make_enemy("crusada_aicra"), make_enemy("crusada_aicra")
    plain.weak = []
    rules.speak(jason, "ampta", [weak])
    random.seed(1)
    jason.mp = jason.max_mp
    rules.speak(jason, "ampta", [plain])
    assert weak.max_hp - weak.hp > plain.max_hp - plain.hp


def test_items_are_used_up():
    state = GameState.new_game()
    jason = state.party[0]
    jason.hp = 10
    bag = {"medicine": 1}
    rules.use_item(jason, "medicine", jason, bag)
    assert jason.hp == 40 and "medicine" not in bag


def test_level_up_restores_and_teaches_what_the_member_learns(monkeypatch):
    jason = make_party_member("jason")
    monkeypatch.setitem(data.party()["jason"], "learns", {"3": ["ircta"]})
    jason.hp = 1
    gain_xp(jason, 20)
    assert jason.level == 2 and jason.hp == jason.max_hp
    gain_xp(jason, 40)
    assert jason.level == 3 and "ircta" in jason.spells


def test_nobody_knows_magic_at_the_start():
    assert not any(make_party_member(m).spells for m in ("jason", "collin"))


def test_defending_halves_a_blow():
    jason, raider = make_party_member("jason"), make_enemy("pirate_raider")
    random.seed(1)
    rules.attack(raider, jason)
    full = jason.max_hp - jason.hp
    jason.restore_all()
    rules.defend(jason)
    random.seed(1)
    rules.attack(raider, jason)
    assert jason.max_hp - jason.hp == round(full * rules.GUARD)


def test_a_sword_changes_stats_only_while_it_is_held():
    jason = make_party_member("jason")
    atk, defn = jason.atk, jason.defn
    jason.equip("black_sword")
    assert (jason.atk, jason.defn) == (atk + 4, defn - 2)
    jason.equip("white_sword")
    assert (jason.atk, jason.defn) == (atk, defn + 4)
    jason.equip("white_sword")
    assert (jason.atk, jason.defn) == (atk, defn + 4)


def test_the_white_sword_guards_better():
    raider, blows = make_enemy("pirate_raider"), {}
    for sword in ("white_sword", "black_sword"):
        jason = make_party_member("jason")
        jason.equip(sword)
        jason.defn = 5  # the same armour, so only the guard differs
        rules.defend(jason)
        random.seed(1)
        rules.attack(raider, jason)
        blows[sword] = jason.max_hp - jason.hp
    assert blows["white_sword"] <= blows["black_sword"] / 2 + 1


def test_each_level_gives_a_point_that_buys_a_stat():
    jason = make_party_member("jason")
    gain_xp(jason, 20 + 40)
    assert jason.level == 3 and jason.points == 2
    hp, atk = jason.max_hp, jason.atk
    spend_point(jason, "max_hp")
    spend_point(jason, "atk")
    assert jason.points == 0 and jason.atk == atk + data.stat_points()["atk"]["gain"]
    assert jason.max_hp == jason.hp == hp + data.stat_points()["max_hp"]["gain"]


def test_a_point_of_health_does_not_raise_the_fallen():
    jason = make_party_member("jason")
    jason.points, jason.hp = 1, 0
    spend_point(jason, "max_hp")
    assert not jason.alive


def test_only_useful_stats_can_be_bought():
    assert point_choices(make_party_member("jason")) == ["max_hp", "atk", "defn"]
    assert point_choices(make_party_member("collin")) == ["max_hp", "atk", "defn", "max_mp"]  # skills, no words
    vithia = make_party_member("vithia")
    assert point_choices(vithia) == list(data.stat_points())
    for stat, d in data.stat_points().items():
        before, vithia.points = getattr(vithia, stat), 1
        spend_point(vithia, stat)
        assert getattr(vithia, stat) == before + d["gain"]
    assert vithia.mp == vithia.max_mp


def test_magic_defence_stops_words_and_defence_stops_blows():
    vithia = make_party_member("vithia")

    def harm(act, **stats):
        target = make_enemy("arctian_bear")
        for stat, value in stats.items():
            setattr(target, stat, value)
        random.seed(1)
        act(target)
        return target.max_hp - target.hp

    def speak(target):
        rules.speak(vithia, "ampta", [target])

    def strike(target):
        rules.attack(vithia, target)

    assert harm(speak, mdef=10) < harm(speak, mdef=0)
    assert harm(speak, defn=10) == harm(speak, defn=0)
    assert harm(strike, defn=10) < harm(strike, defn=0)
    assert harm(strike, mdef=10) == harm(strike, mdef=0)


def test_skills_cost_mp_and_strike_as_often_as_they_say():
    collin, bears = make_party_member("collin"), [make_enemy("arctian_bear") for _ in range(3)]
    cases = ("aimed_shot", bears[:1], 1), ("twin_arrows", bears[:1], 2), ("arrow_rain", bears, 3)
    for skill_id, targets, blows in cases:
        collin.restore_all()
        results = rules.use_skill(collin, skill_id, targets)
        assert collin.mp == collin.max_mp - data.skills()[skill_id]["cost"] and collin.hp == collin.max_hp
        assert sum(len(popups) for _, popups in results) == blows
    assert all(b.hp < b.max_hp for b in bears)


def test_the_second_arrow_is_not_loosed_at_the_dead():
    collin, wolf = make_party_member("collin"), make_enemy("wolf")
    wolf.hp = 1
    assert sum(len(popups) for _, popups in rules.use_skill(collin, "twin_arrows", [wolf])) == 1


def test_levelling_teaches_skills():
    collin = make_party_member("collin")
    msgs = gain_xp(collin, 20)
    assert collin.skills == ["aimed_shot", "twin_arrows"] and "Collin learned Twin Arrows." in msgs


def test_dried_fish_restores_mp():
    collin, bag = make_party_member("collin"), {"dried_fish": 1}
    collin.mp = 0
    rules.use_item(collin, "dried_fish", collin, bag)
    assert collin.mp == 10 and not bag


def test_a_boss_warns_before_a_heavy_blow():
    jason, boss = make_party_member("jason"), make_enemy("pirate_king")
    jason.max_hp = jason.hp = 10000
    lost = []
    for _ in range(boss.heavy["every"]):
        before = jason.hp
        said = rules.enemy_turn(boss, [jason])
        lost.append(before - jason.hp)
    assert lost[-2] == 0, "it gathers itself, and strikes nobody"
    assert said[0][0] == boss.heavy["text"]
    assert lost[-1] > 1.5 * lost[0]


def test_an_ordinary_enemy_only_attacks():
    jason, wolf = make_party_member("jason"), make_enemy("wolf")
    jason.max_hp = jason.hp = 10000
    for _ in range(6):
        before = jason.hp
        rules.enemy_turn(wolf, [jason])
        assert jason.hp < before


def test_foes_the_party_has_outgrown_teach_little():
    wolf = make_enemy("wolf")
    jason = make_party_member("jason")
    taught = []
    for jason.level in (1, wolf.level, wolf.level + 1, wolf.level + 10):
        taught.append(rules.xp_for(jason, [wolf] * 10))
    assert taught == sorted(taught, reverse=True) and taught[1] == 10 * wolf.xp_reward
    assert 0 < taught[-1] <= taught[1] / 10


def test_no_amount_of_fighting_gets_far_ahead_of_the_road():
    jason = make_party_member("jason")
    wolf = make_enemy("wolf")
    for _ in range(300):
        gain_xp(jason, rules.xp_for(jason, [wolf, wolf]))
    assert jason.level <= wolf.level + 5


def test_every_foe_worth_xp_has_a_level():
    assert all("level" in e for e in data.enemies().values() if e["xp"])
