"""Everything that would go in a save file: the party, the bag, the map position."""
from dataclasses import dataclass, field

from game import data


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
    weak: list = field(default_factory=list)
    look: dict = field(default_factory=dict)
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
    guarding: bool = False  # chose Defend; lasts until their next turn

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

    def equip(self, weapon_id):
        """Take up a weapon in place of the last. It changes the bearer's stats and how they are drawn."""
        old = data.weapons()[self.weapon]["stats"] if self.weapon else {}
        for stat, bonus in old.items():
            setattr(self, stat, getattr(self, stat) - bonus)
        for stat, bonus in data.weapons()[weapon_id]["stats"].items():
            setattr(self, stat, getattr(self, stat) + bonus)
        self.weapon = weapon_id
        self.look = {**self.look, **data.weapons()[weapon_id]["look"]}

    def restore_all(self):
        self.hp, self.mp = self.max_hp, self.max_mp


def make_party_member(member_id):
    d = data.party()[member_id]
    return Combatant(id=member_id, name=d["name"], spells=list(d.get("spells", [])),
                     skills=list(d.get("skills", [])),
                     look=d.get("look", {}), **d["stats"])


def make_enemy(enemy_id):
    d = data.enemies()[enemy_id]
    return Combatant(id=enemy_id, name=d["name"], weak=d.get("weak", []), sprite=d["sprite"],
                     xp_reward=d["xp"], italos_reward=d["italos"], is_enemy=True, **d["stats"])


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
    return 20 * level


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
        member.restore_all()
        msgs.append(f"{member.name} reached level {member.level}!")
        for new in d.get("learns", {}).get(str(member.level), []):
            if new in data.skills():
                member.skills.append(new)
                msgs.append(f"{member.name} learned {data.skills()[new]['name']}.")
            elif new not in member.spells:
                member.spells.append(new)
                msgs.append(f"{member.name} can now speak {data.eldera()[new]['name']}.")
        msgs.append(f"{member.name} has a point to spend. (Menu, Party)")
    return msgs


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
        self.party = [self.away.pop(i, None) or make_party_member(i) for i in member_ids]

    def living_party(self):
        return [m for m in self.party if m.alive]

    def swap(self, a, b):
        """Trade two members' places in the party order (the first few fight)."""
        i, j = self.party.index(a), self.party.index(b)
        self.party[i], self.party[j] = b, a
