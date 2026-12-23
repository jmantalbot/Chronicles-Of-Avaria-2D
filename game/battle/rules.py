"""Combat math, kept apart from the battle screen so it is easy to tune and test.

Every function applies its effect and returns a list of (message, popups),
where popups are (combatant, text, kind) for floating numbers on screen.
"""
import random

from game import data

CRIT_CHANCE = 1 / 16
FLEE_CHANCE = 0.6
GUARD = 0.5  # share of an attack that gets through to someone defending, unless their weapon says otherwise
BATTLE_PARTY_SIZE = 4  # who fights; anyone after them waits in reserve
HP_PER_MISSING_MP = 2  # "To every act of magic, there is a cost."


def _vary(x):
    return max(1, round(x * random.uniform(0.85, 1.15)))


def attack(user, target, power=1):
    dmg = _vary(user.atk * 2 * power - target.defn)
    msg = f"{user.name} attacks {target.name}!"
    if random.random() < CRIT_CHANCE:
        dmg = round(dmg * 1.5)
        msg = f"{user.name} lands a critical hit on {target.name}!"
    if target.guarding:
        weapon = data.weapons().get(target.weapon, {})
        dmg = max(1, round(dmg * weapon.get("guard", GUARD)))
        msg = f"{target.name} turns aside part of {user.name}'s blow!"
    target.hp = max(0, target.hp - dmg)
    out = [(msg, [(target, str(dmg), "damage")])]
    if not target.alive:
        out.append((f"{target.name} is defeated!", []))
    return out


def use_skill(user, skill_id, targets):
    """A trained move. The menu only offers it to someone with the MP; it never draws on the body."""
    skill = data.skills()[skill_id]
    user.mp -= skill["cost"]
    out = [(f"{user.name} uses {skill['name']}!", [])]
    for t in targets:
        for _ in range(skill.get("hits", 1)):
            if t.alive:
                out += attack(user, t, skill["power"])
    return out


def defend(user):
    user.guarding = True
    return [(f"{user.name} takes a guard.", [])]


def pay_cost(user, cost):
    """MP first; whatever is missing is taken from the speaker's body."""
    if user.mp >= cost:
        user.mp -= cost
        return []
    missing = cost - user.mp
    user.mp = 0
    hp_cost = missing * HP_PER_MISSING_MP
    user.hp = max(0, user.hp - hp_cost)
    out = [(f"The word draws on {user.name}'s body: {hp_cost} HP.", [(user, str(hp_cost), "damage")])]
    if not user.alive:
        out.append((f"{user.name} collapses from the cost.", []))
    return out


def speak(user, spell_id, targets):
    spell = data.eldera()[spell_id]
    out = [(f'{user.name} speaks "{spell["name"]}!"', [])]
    out += pay_cost(user, spell["cost"])
    if not user.alive:
        return out
    for t in targets:
        if not t.alive and "heal" not in spell:
            continue
        if "heal" in spell:
            healed = t.heal(spell["heal"] + user.mag)
            out.append((f"{t.name}'s pain eases. (+{healed} HP)", [(t, str(healed), "heal")]))
        else:
            dmg = spell["power"] + round(user.mag * 1.5) - t.mdef
            weak = spell.get("element") in t.weak
            if weak:
                dmg = round(dmg * 1.5)
            dmg = _vary(dmg)
            t.hp = max(0, t.hp - dmg)
            out.append((f"{t.name} takes {dmg} damage!" + (" It burns!" if weak else ""),
                        [(t, str(dmg), "damage")]))
            if not t.alive:
                out.append((f"{t.name} is defeated!", []))
    return out


def use_item(user, item_id, target, bag):
    item = data.items()[item_id]
    bag[item_id] -= 1
    if bag[item_id] <= 0:
        del bag[item_id]
    out = []
    if "heal" in item:
        healed = target.heal(item["heal"])
        out.append((f"{user.name} uses {item['name']}. {target.name} recovers {healed} HP.",
                    [(target, str(healed), "heal")]))
    if "mp" in item:
        before = target.mp
        target.mp = min(target.max_mp, target.mp + item["mp"])
        out.append((f"{user.name} uses {item['name']}. {target.name} recovers {target.mp - before} MP.", []))
    return out


def enemy_turn(enemy, party):
    """An attack on someone. A boss gathers itself for a turn before each heavy blow, so there is time to defend."""
    targets = [m for m in party if m.alive]
    if not targets:
        return []
    enemy.turns += 1
    heavy, target = enemy.heavy, random.choice(targets)
    if heavy and enemy.turns % heavy["every"] == heavy["every"] - 1:
        return [(heavy["warning"], [])]
    if heavy and enemy.turns % heavy["every"] == 0:
        return [(heavy["text"], []), *attack(enemy, target, heavy["power"])]
    return attack(enemy, target)
