"""Combat rules: damage, the cost of the Lingua Eldera, items, levelling."""
import random

from game import data
from game.battle import rules
from game.state import GameState, gain_xp, make_enemy, make_party_member


def setup_function():
    random.seed(0)


def test_attack_does_damage_and_can_defeat():
    jason, raider = make_party_member("jason"), make_enemy("pirate_raider")
    rules.attack(jason, raider)
    assert 0 <= raider.hp < raider.max_hp
    raider.hp = 1
    msgs = [m for m, _ in rules.attack(jason, raider)]
    assert not raider.alive and any("defeated" in m for m in msgs)


def test_eldera_costs_vigor_then_hp():
    jason, raider = make_party_member("jason"), make_enemy("pirate_raider")
    rules.speak(jason, "ampta", [raider])
    assert jason.vg == jason.max_vg - 4 and jason.hp == jason.max_hp
    jason.vg = 1
    rules.speak(jason, "ampta", [make_enemy("pirate_raider")])
    assert jason.vg == 0
    assert jason.hp == jason.max_hp - 3 * rules.HP_PER_MISSING_VIGOR


def test_the_cost_can_knock_the_speaker_out():
    jason, raider = make_party_member("jason"), make_enemy("pirate_raider")
    jason.vg, jason.hp = 0, 1
    rules.speak(jason, "ampta", [raider])
    assert not jason.alive and raider.hp == raider.max_hp


def test_aicra_is_weak_to_fire():
    random.seed(1)
    jason = make_party_member("jason")
    weak, plain = make_enemy("crusada_aicra"), make_enemy("crusada_aicra")
    plain.weak = []
    rules.speak(jason, "ampta", [weak])
    random.seed(1)
    jason.vg = jason.max_vg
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
