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
WEAK, RESIST = 1.5, 0.5
RAISED, LOWERED, BOOST_TURNS = 1.3, 0.75, 3
HARM_MOST = 30  # the most an ailment takes each turn, so a boss does not simply bleed out
RUSH = 0.6      # share of everyone's strength in a rush
BREATH = 3      # MP that defending gives back
XP_ABOVE, XP_BELOW = 0.35, 0.5  # how much less a foe teaches for each level above it, and more for each below
XP_LEAST, XP_MOST = 0.05, 3
HP_PER_MISSING_MP = 2  # "To every act of magic, there is a cost."


def _vary(x):
    return max(1, round(x * random.uniform(0.85, 1.15)))


def now(c, stat):
    """A stat as it stands this turn, with whatever has raised or lowered it."""
    by, _ = c.boosts.get({"mag": "atk", "mdef": "defn"}.get(stat, stat), (0, 0))  # words rise and fall with blows
    return getattr(c, stat) * (RAISED if by > 0 else LOWERED if by < 0 else 1)


def _land(user, target, dmg, kinds, msg, crit=False, knocks=True):
    """Harm of some kinds reaches the target. A foe struck where it is weak goes down, and the striker acts again."""
    weak = any(k in target.weak for k in kinds)
    resists = not weak and any(k in target.resist for k in kinds)
    target.seen += [k for k in kinds if k not in target.seen]
    dmg = max(1, round(dmg * (WEAK if weak else RESIST if resists else 1)))
    target.hp = max(0, target.hp - dmg)
    note = " A weak point!" if weak else " It hardly feels it." if resists else ""
    out = [(msg.format(dmg=dmg) + note, [(target, str(dmg), "damage")])]
    if (crit or weak and knocks) and target.is_enemy and not target.down:
        target.down = user.again = True
        if target.alive:
            out.append((f"{target.name} goes down!", []))
    if not target.alive:
        out.append((f"{target.name} is defeated!", []))
    return out


def attack(user, target, power=1, kinds=None, atk=None):
    """A blow. A plain one (no kinds given) finds a weakness, but only a skill or a critical hit knocks a foe down."""
    dmg = _vary((atk or now(user, "atk")) * 2 * power - now(target, "defn"))
    msg = f"{user.name} attacks {target.name}!"
    crit = random.random() < CRIT_CHANCE
    if crit:
        dmg = round(dmg * 1.5)
        msg = f"{user.name} lands a critical hit on {target.name}!"
    if target.guarding:
        weapon = data.weapons().get(target.weapon, {})
        dmg = max(1, round(dmg * weapon.get("guard", GUARD)))
        msg = f"{target.name} turns aside part of {user.name}'s blow!"
    return _land(user, target, dmg, kinds or [user.strikes], msg, crit, knocks=kinds is not None)


def affect(move, target):
    """What a move does besides harm: healing is the speaker's business, but boosts and ailments work alike for all."""
    out = []
    words = data.load("conditions")
    if move.get("cure") and target.ailments:
        target.ailments.clear()
        out.append((f"{target.name} is well again.", []))
    for stat, by in move.get("boost", {}).items():
        before, _ = target.boosts.get(stat, (0, 0))
        if before == -by:
            del target.boosts[stat]  # one undoes the other
        else:
            target.boosts[stat] = (by, BOOST_TURNS)
        out.append((f"{target.name}: {words['boosts'][stat][0]} {'up' if by > 0 else 'down'}.", []))
    if "ailment" in move:
        name, chance = move["ailment"]
        ailment = words["ailments"][name]
        if target.steady and "stops" in ailment:
            out.append((f"{target.name} will not be held.", []))
        elif random.random() < chance:
            target.ailments[name] = ailment["turns"]
            out.append((ailment["caught"].format(name=target.name), []))
    return out


def begin_turn(c):
    """Ailments work, and everything that passes is a turn nearer its end. Returns the messages, and who can act."""
    c.guarding = c.down = c.again = False
    out, able = [], True
    for name in list(c.ailments):
        ailment = data.load("conditions")["ailments"][name]
        if "harm" in ailment:
            dmg = min(HARM_MOST, max(1, round(c.max_hp * ailment["harm"])))
            c.hp = max(0, c.hp - dmg)
            out.append((ailment["hurts"].format(name=c.name), [(c, str(dmg), "damage")]))
            if not c.alive:
                return [*out, (f"{c.name} is defeated!", [])], False
        elif random.random() < ailment["stops"]:
            able = False
            out.append((ailment["lost"].format(name=c.name), []))
        c.ailments[name] -= 1
        if not c.ailments[name]:
            del c.ailments[name]
    c.boosts = {stat: (by, left - 1) for stat, (by, left) in c.boosts.items() if left > 1}
    if c.spent:  # gave this turn to a bond
        c.spent = able = False
    return out, able


def settle(c):
    """Nothing but wounds and weariness outlasts a battle."""
    c.boosts, c.ailments = {}, {}
    c.guarding = c.down = c.again = c.spent = False


def use_skill(user, skill_id, targets):
    """A trained move. The menu only offers it to someone with the MP; it never draws on the body."""
    skill = data.skills()[skill_id]
    user.mp -= skill["cost"]
    out = [(f"{user.name} uses {skill['name']}!", [])]
    for t in targets:
        for _ in range(skill.get("hits", 1) if "power" in skill else 0):
            if t.alive:
                out += attack(user, t, skill["power"], [skill.get("kind", user.strikes)])
        if "heal" in skill:
            healed = t.heal(skill["heal"])
            out.append((f"{t.name} recovers {healed} HP.", [(t, str(healed), "heal")]))
        if t.alive:
            out += affect(skill, t)
    return out


def bonds(user, party):
    """What this member can do together with another who is standing and has a turn to give."""
    return [(b, partner) for b, bond in data.load("bonds").items() if user.id in bond["with"]
            for partner in party if partner is not user and partner.id in bond["with"]
            and min(user.level, partner.level) >= bond["level"]
            and partner.alive and not partner.spent and "bound" not in partner.ailments]


def use_bond(user, partner, bond_id, targets):
    """Two act as one. Both pay, and the partner gives up their next turn."""
    bond = data.load("bonds")[bond_id]
    for m in (user, partner):
        m.mp -= bond["cost"]
    partner.spent = True
    out = [(f"{user.name} and {partner.name}: {bond['name']}!", [])]
    kinds = [user.strikes, partner.strikes, *([bond["kind"]] if "kind" in bond else [])]
    for t in targets:
        out += attack(user, t, bond["power"], kinds, atk=now(user, "atk") + now(partner, "atk"))
        if t.alive:
            out += affect(bond, t)
    return out


def rush(party, enemies):
    """With every foe down, everyone goes in at once. Then the foes get up."""
    foes, strength = [e for e in enemies if e.alive], sum(now(m, "atk") for m in party if m.alive)
    popups, fallen = [], []
    for e in foes:
        dmg = _vary(strength * RUSH - now(e, "defn"))
        e.hp, e.down = max(0, e.hp - dmg), False
        popups.append((e, str(dmg), "damage"))
        if not e.alive:
            fallen.append((f"{e.name} is defeated!", []))
    return [("Everyone goes in at once!", popups), *fallen]


def xp_for(member, enemies):
    """What beating these foes teaches. Little, once the member has outgrown them, so that nobody gets far ahead."""
    total = 0
    for e in enemies:
        gap = e.level - member.level
        total += e.xp_reward * min(XP_MOST, max(XP_LEAST, 1 + gap * (XP_BELOW if gap > 0 else XP_ABOVE)))
    return max(1, round(total)) if total else 0


def defend(user):
    """Brace for the next blow, and get some breath back."""
    user.guarding = True
    user.mp = min(user.max_mp, user.mp + BREATH)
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
        if not t.alive:
            continue
        if "heal" in spell:
            healed = t.heal(spell["heal"] + user.mag)
            out.append((f"{t.name}'s pain eases. (+{healed} HP)", [(t, str(healed), "heal")]))
        elif "power" in spell:
            dmg = _vary(spell["power"] + now(user, "mag") * 1.5 - now(t, "mdef"))
            out += _land(user, t, dmg, [spell["element"]], t.name + " takes {dmg} damage!")
        if t.alive:
            out += affect(spell, t)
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


def enemy_turn(enemy, party, allies=()):
    """A blow or a trick. A boss gathers itself for a turn before each heavy blow, so there is time to defend."""
    targets = [m for m in party if m.alive]
    if not targets:
        return []
    enemy.turns += 1
    heavy, trick, target = enemy.heavy, enemy.trick, random.choice(targets)
    if heavy and enemy.turns % heavy["every"] == heavy["every"] - 1:
        return [(heavy["warning"], [])]
    if heavy and enemy.turns % heavy["every"] == 0:
        return [(heavy["text"], []), *attack(enemy, target, heavy["power"])]
    if trick and random.random() < trick["chance"]:
        out = [(trick["text"].format(name=enemy.name), [])]
        for t in {"foe": [target], "foes": targets, "allies": [a for a in allies if a.alive]}[trick["target"]]:
            if "power" in trick:
                out += attack(enemy, t, trick["power"])
            if t.alive:
                out += affect(trick, t)
        return out
    return attack(enemy, target)
