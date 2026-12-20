"""Everything that would go in a save file: the party, the bag, the map position."""
from dataclasses import dataclass, field

from game import data


@dataclass(eq=False)  # compare by identity: two Pirate Raiders are different people
class Combatant:
    id: str
    name: str
    max_hp: int
    max_vg: int  # Vigor: the body's strength that the Lingua Eldera draws on
    atk: int
    defn: int
    mag: int
    spd: int
    spells: list = field(default_factory=list)
    weak: list = field(default_factory=list)
    look: dict = field(default_factory=dict)
    sprite: str = ""
    level: int = 1
    xp: int = 0
    xp_reward: int = 0
    italos_reward: int = 0
    hp: int = -1
    vg: int = -1
    is_enemy: bool = False

    def __post_init__(self):
        if self.hp < 0:
            self.hp = self.max_hp
        if self.vg < 0:
            self.vg = self.max_vg

    @property
    def alive(self):
        return self.hp > 0

    def heal(self, amount):
        before = self.hp
        self.hp = min(self.max_hp, self.hp + amount)
        return self.hp - before

    def restore_all(self):
        self.hp, self.vg = self.max_hp, self.max_vg


def make_party_member(member_id):
    d = data.party()[member_id]
    return Combatant(id=member_id, name=d["name"], spells=list(d.get("spells", [])),
                     look=d.get("look", {}), **d["stats"])


def make_enemy(enemy_id):
    d = data.enemies()[enemy_id]
    return Combatant(id=enemy_id, name=d["name"], weak=d.get("weak", []), sprite=d["sprite"],
                     xp_reward=d["xp"], italos_reward=d["italos"], is_enemy=True, **d["stats"])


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
        for stat, inc in d.get("growth", {}).items():
            setattr(member, stat, getattr(member, stat) + inc)
        member.restore_all()
        msgs.append(f"{member.name} reached level {member.level}!")
        for spell_id in d.get("learns", {}).get(str(member.level), []):
            if spell_id not in member.spells:
                member.spells.append(spell_id)
                msgs.append(f"{member.name} can now speak {data.eldera()[spell_id]['name']}.")
    return msgs


@dataclass
class GameState:
    party: list
    items: dict
    italos: int = 0
    map_id: str = "sealenski"
    pos: tuple = (0, 0)
    facing: str = "down"
    flags: dict = field(default_factory=dict)  # story progress, e.g. {"talked_to_daniel": True}

    @classmethod
    def new_game(cls):
        start = data.load("start")
        party = [make_party_member(m) for m in start["party"]]
        return cls(party=party, items=dict(start["items"]), italos=start["italos"],
                   map_id=start["map"], pos=tuple(start["pos"]), facing=start["facing"])

    def living_party(self):
        return [m for m in self.party if m.alive]

    def swap(self, a, b):
        """Trade two members' places in the party order (the first few fight)."""
        i, j = self.party.index(a), self.party.index(b)
        self.party[i], self.party[j] = b, a
