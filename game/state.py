"""Everything that goes in a save file: the party, the bag, the map position, the story so far."""
from dataclasses import dataclass, field

from game import data


STATS = ("max_hp", "max_mp", "atk", "defn", "mag", "mdef", "spd")
SAVED = ("id", "level", "xp", "points", "hp", "mp", "weapon", "armour", "shield", "spells", "skills")


@dataclass(eq=False)  # compare by identity: two Pirate Raiders are different people
class Combatant:
    id: str
    name: str
    max_hp: int
    max_mp: int  # MP: the body's strength that the Lingua Eldera draws on
    atk: int
    defn: int
    mag: int
    mdef: int  # turns aside the Lingua Eldera, as defn does blows
    spd: int
    spells: list = field(default_factory=list)
    skills: list = field(default_factory=list)
    strikes: str = ""  # what kind of blow their weapon deals: cut, pierce or blunt
    weak: list = field(default_factory=list)
    resist: list = field(default_factory=list)
    steady: bool = False  # can't be made to lose a turn
    trick: dict = field(default_factory=dict)  # something an enemy does now and then: see data/enemies.json
    look: dict = field(default_factory=dict)
    worn: dict = field(default_factory=dict)  # one who is carried: what that adds to the leader's look
    worn_until: str = ""  # the flag that puts them back on their own feet
    sprite: str = ""
    level: int = 1
    xp: int = 0
    points: int = 0  # earned by levelling, not yet spent
    xp_reward: int = 0
    italos_reward: int = 0
    hp: int = -1
    mp: int = -1
    is_enemy: bool = False
    weapon: str = ""  # an id in data/weapons.json
    armour: str = ""  # an id in data/armour.json
    shield: str = ""  # and another
    guarding: bool = False  # chose Defend; lasts until their next turn
    heavy: dict = field(default_factory=dict)  # a boss's great blow: {"every": turns, "power", "warning", "text"}
    turns: int = 0  # taken so far this battle
    boosts: dict = field(default_factory=dict)  # stat -> (1 or -1, turns left)
    ailments: dict = field(default_factory=dict)  # name in data/conditions.json -> turns left
    down: bool = False   # knocked off its feet until its next turn
    again: bool = False  # knocked someone down, and may act again
    spent: bool = False  # gave their next turn to a bond, or to carry someone's toll
    held_up: bool = False  # faith has kept them standing once this battle
    seen: list = field(default_factory=list)  # kinds of harm the party has tried on it

    def __post_init__(self):
        if self.hp < 0:
            self.hp = self.max_hp
        if self.mp < 0:
            self.mp = self.max_mp

    @property
    def alive(self):
        return self.hp > 0

    def heal(self, amount):
        before = self.hp
        self.hp = min(self.max_hp, self.hp + amount)
        return self.hp - before

    def gear(self):
        kinds = ("weapons", self.weapon), ("armour", self.armour), ("armour", self.shield)
        return [data.load(kind)[item] for kind, item in kinds if item]

    def bonus(self, stat):
        return sum(g["stats"].get(stat, 0) for g in self.gear())

    def equip(self, item_id, slot="weapon"):
        """Take up a weapon or a shield, or put on armour, in place of the last. It changes the stats and the look."""
        bare = {s: getattr(self, s) - self.bonus(s) for s in STATS}
        setattr(self, slot, item_id)
        for stat, value in bare.items():
            setattr(self, stat, value + self.bonus(stat))
        for g in self.gear():
            self.look = {**self.look, **g["look"]}

    def restore_all(self):
        self.hp, self.mp = self.max_hp, self.max_mp

    def to_dict(self):
        """What a save file keeps. Names, looks and what gear adds are read from data/ again on loading."""
        saved = {k: getattr(self, k) for k in SAVED}
        return {**saved, **{s: getattr(self, s) - self.bonus(s) for s in STATS}}

    @classmethod
    def from_dict(cls, d):
        member = make_party_member(d["id"])
        gear = {slot: d.get(slot, "") for slot in ("weapon", "armour", "shield")}  # older saves lack the last two
        for k in {*SAVED, *STATS} - gear.keys():  # the saved stats are without gear
            setattr(member, k, d[k])
        for slot, item_id in gear.items():
            if item_id:
                member.equip(item_id, slot)
        gain_xp(member, 0)  # an older save may hold more than the next level now takes
        for level in range(2, member.level + 1):  # whatever was added to the game since the save
            learn(member, level)
        return member


def make_party_member(member_id):
    d = data.party()[member_id]
    return Combatant(id=member_id, name=d["name"], strikes=d["strikes"], spells=list(d.get("spells", [])),
                     skills=list(d.get("skills", [])),
                     look=d.get("look", {}), worn=d.get("worn", {}), worn_until=d.get("worn_until", ""),
                     **d["stats"])


def make_enemy(enemy_id):
    d = data.enemies()[enemy_id]
    return Combatant(id=enemy_id, name=d["name"], weak=d.get("weak", []), resist=d.get("resist", []),
                     sprite=d["sprite"], level=d.get("level", 1), heavy=d.get("heavy", {}), trick=d.get("trick", {}),
                     steady=d.get("steady", False), xp_reward=d["xp"], italos_reward=d["italos"],
                     is_enemy=True, **d["stats"])


def point_choices(member):
    """The stats this member can put a point into, leaving out any that would do nothing for them."""
    return [s for s, d in data.stat_points().items()
            if "needs" not in d or any(getattr(member, known) for known in d["needs"])]


def spend_point(member, stat):
    gain = data.stat_points()[stat]["gain"]
    member.points -= 1
    setattr(member, stat, getattr(member, stat) + gain)
    if stat == "max_hp" and member.alive:
        member.hp += gain
    elif stat == "max_mp":
        member.mp += gain


def xp_to_next(level):
    return 10 * level + 3 * level ** 2


def learn(member, level):
    """What a member picks up on reaching a level. Returns the messages."""
    msgs = []
    for new in data.party()[member.id].get("learns", {}).get(str(level), []):
        if new in data.skills() and new not in member.skills:
            member.skills.append(new)
            msgs.append(f"{member.name} learned {data.skills()[new]['name']}.")
        elif new in data.eldera() and new not in member.spells:
            member.spells.append(new)
            msgs.append(f"{member.name} can now speak {data.eldera()[new]['name']}.")
    return msgs


def gain_xp(member, amount):
    """Adds XP and returns a list of messages for any level-ups."""
    msgs = []
    member.xp += amount
    d = data.party()[member.id]
    while member.xp >= xp_to_next(member.level):
        member.xp -= xp_to_next(member.level)
        member.level += 1
        member.points += 1
        for stat, inc in d.get("growth", {}).items():
            setattr(member, stat, getattr(member, stat) + inc)
        member.hp = member.max_hp
        member.mp += d["growth"]["max_mp"]  # no more than was gained: MP is meant to run out
        msgs.append(f"{member.name} reached level {member.level}!")
        msgs += learn(member, member.level)
        msgs.append(f"{member.name} has a point to spend. (Menu, Party)")
    return msgs


def raise_to(member, level):
    while member.level < level:
        gain_xp(member, xp_to_next(member.level) - member.xp)
    return member


PLAIN = ("items", "italos", "map_id", "pos", "facing", "weapons", "goal")  # saved as they are


@dataclass
class GameState:
    party: list
    items: dict
    italos: int = 0
    map_id: str = "sealenski"
    pos: tuple = (0, 0)
    facing: str = "down"
    flags: set = field(default_factory=set)  # story progress, e.g. {"chapter_1_done"}
    weapons: list = field(default_factory=list)  # weapon ids the party owns
    goal: str = ""  # what the player should do next
    away: dict = field(default_factory=dict)  # members who left the party, by id, as they were
    order: list = field(default_factory=list)  # the ids of the party in the order the player last chose
    beaten: list = field(default_factory=list)  # in the dungeon the party is in: who has fallen, and "fire" once used
    known: dict = field(default_factory=dict)  # enemy id -> kinds of harm tried on it, to remember its weaknesses

    @classmethod
    def new_game(cls):
        start = data.load("start")
        party = [make_party_member(m) for m in start["party"]]
        return cls(party=party, items=dict(start["items"]), italos=start["italos"],
                   map_id=start["map"], pos=tuple(start["pos"]), facing=start["facing"])

    def met(self, entry):
        """Whether an NPC, warp or story scene applies now: all its "if" flags set, none of its "unless"."""
        return self.flags.issuperset(entry.get("if", [])) and self.flags.isdisjoint(entry.get("unless", []))

    def set_party(self, member_ids):
        """Change who travels together. Anyone who leaves keeps their level and HP for later."""
        self.away.update({m.id: m for m in self.party})
        level = max(m.level for m in self.away.values())  # a newcomer is as seasoned as the best of them
        lead, *rest = member_ids  # the story says who leads; the player's order holds for the others he has placed
        placed = iter(sorted((i for i in rest if i in self.order), key=self.order.index))
        ids = [lead, *(next(placed) if i in self.order else i for i in rest)]
        self.party = [self.away.pop(i, None) or raise_to(make_party_member(i), level) for i in ids]

    def apply(self, step):
        """Carry out a story step that changes only the state, not the scene. Returns whether it was one."""
        if "set" in step:
            self.flags.add(step["set"])
        elif "party" in step:
            self.set_party(step["party"])
        elif "goal" in step:
            self.goal = step["goal"]
        elif "italos" in step:
            self.italos += step["italos"]
        elif "give" in step:
            for item, count in step["give"].items():
                self.items[item] = self.items.get(item, 0) + count
        elif "heal" in step:
            self.rest()
        elif "weapon" in step:
            if step["weapon"] not in self.weapons:
                self.weapons.append(step["weapon"])
            if "equip" in step:
                next(m for m in self.party if m.id == step["equip"]).equip(step["weapon"])
        elif "learn" in step:
            speaker = next(m for m in self.party if m.id == step["who"])
            if step["learn"] not in speaker.spells:
                speaker.spells.append(step["learn"])
        elif "armour" in step:
            slot = data.load("armour")[step["armour"]]["slot"]
            next(m for m in self.party if m.id == step["equip"]).equip(step["armour"], slot)
        else:
            return False
        return True

    def rest(self, share=1):
        """All HP comes back, and this share of the MP that is missing."""
        for m in self.party:
            m.hp, m.mp = m.max_hp, m.mp + round((m.max_mp - m.mp) * share)

    def to_dict(self):
        return {"party": [m.to_dict() for m in self.party], "away": [m.to_dict() for m in self.away.values()],
                "order": self.order, "flags": sorted(self.flags), "known": self.known, "beaten": self.beaten,
                **{k: getattr(self, k) for k in PLAIN}}

    @classmethod
    def from_dict(cls, d):
        party = [Combatant.from_dict(m) for m in d["party"]]
        for i in d.get("companions", []):  # in older saves, those who travelled along without fighting
            party.append(raise_to(make_party_member(i), party[0].level))
        return cls(party=party, order=d.get("order", []),
                   away={m["id"]: Combatant.from_dict(m) for m in d["away"]},
                   flags=set(d["flags"]), known=d.get("known", {}), beaten=d.get("beaten", []),
                   **{**{k: d[k] for k in PLAIN}, "pos": tuple(d["pos"])})

    def others(self):
        """Everyone who walks behind the leader."""
        return [m for m in self.party[1:] if not self.worn(m)]

    def worn(self, m):
        return {} if m.worn_until in self.flags else m.worn

    def leader_look(self):
        look = self.party[0].look
        for m in self.party[1:]:
            look = {**look, **self.worn(m)}
        return look

    def living_party(self):
        return [m for m in self.party if m.alive]

    def swap(self, a, b):
        """Trade two members' places in the party order (the first few fight)."""
        i, j = self.party.index(a), self.party.index(b)
        self.party[i], self.party[j] = b, a

    def choose(self, out, into):
        """The player has one fight in another's place, from now on."""
        self.swap(out, into)
        self.order = [m.id for m in self.party]
