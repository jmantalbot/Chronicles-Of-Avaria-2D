"""Tiles for the Cliffs of Mantaria, the cave of the Eight Paths, and Macafir in its great tree.

These join the others in `tiles.MAKERS`, drawn the same way (see tiles.py and interiors.py).
"""
import math

import pygame

from game.engine import interiors, plains, tiles
from game.engine.interiors import BONE, CAVE, CLOTH, COOL, OAK, WARM, _floor, _picture, _slab, _wall
from game.engine.pixel import OUTLINE, ellipse_pixels, fill, outline, rnd
from game.engine.plains import GRASS, LEAF, STREAM
from game.engine.tiles import GLOW, GOLD, STONE, T, _hash, _put

CLIFF = [(34, 34, 46), (56, 55, 66), (80, 78, 86), (106, 102, 104), (134, 128, 124), (164, 156, 146)]
CEDAR = [(34, 22, 22), (56, 36, 32), (80, 52, 42), (104, 70, 52), (130, 92, 66)]
DECK = [(52, 36, 30), (82, 58, 44), (110, 80, 58), (134, 100, 72), (160, 124, 90)]
RUNE = (170, 214, 226)
WINE = [(34, 8, 16), (70, 14, 28), (112, 24, 40), (168, 52, 62), (226, 140, 128)]
VOID = [(16, 24, 34), (24, 34, 46), (34, 46, 58), (50, 64, 74)]
AMETHYST = [(48, 28, 60), (86, 48, 100), (134, 84, 146), (196, 150, 200)]
CUPS = {"cup_gold": GOLD, "cup_silver": STONE, "cup_jewel": AMETHYST, "cup_wood": CEDAR}
SEAWARD = ("cliff_face", "cave_opening", "water")


# --------------------------------------------------------------- the cliffs

def _rock(wx, wy):
    """Bare rock in tall cracked columns, lit from the left."""
    lean = wx + int(6 * math.sin(wy * 0.031 + wx * 0.017) + 1.5 * math.sin(wy * 0.11 + wx * 0.05))
    col, k = lean // 13, lean % 13
    great = math.sin(wx * 0.023 + 0.8 * math.sin(wy * 0.02)) + 0.6 * math.sin(wy * 0.037 + wx * 0.011)
    ledge = (wy + int(19 * _hash(col, 0, 400))) % (30 + int(20 * _hash(col, 1, 400)))
    i = 4 if k < 3 else 1 if k > 10 else 3 if k < 7 else 2
    if ledge < 2:
        i = 5 if k < 9 else 3
    elif ledge < 5 or k == 12:
        i = max(0, i - 2)
    elif _hash(wx // 2, wy // 3, 401) > 0.86:
        i -= 1
    if great < -0.5 + (wx + wy) % 2 * 0.3:  # whole buttresses stand back in shade
        i = max(0, i - 1)
    return CLIFF[i]


def cliff_face(s, c):
    top = c.n(0, -1) not in (*SEAWARD, None)
    for y in range(T):
        for x in range(T):
            wx, wy = c.x * T + x, c.y * T + y
            s.set_at((x, y), _rock(wx, wy))
            if top and y < 5 + 8 * _hash(wx // 3, 0, 402):  # the meadow hangs over the edge
                s.set_at((x, y), GRASS[3 if y < 2 else 2 if (x + y) % 3 else 1])
            elif c.n(0, 1) == "water" and y > 20 + 5 * math.sin(wx * 0.2) and (x + y) % 2:
                s.set_at((x, y), CLIFF[0])  # wet from the sea


def brink(s, c):
    """The edge of the world, from above: the grass breaks off, and the sea is a long way down."""
    plains.grass(s, c)
    for x in range(T):
        wx = c.x * T + x
        edge = 9 + int(6 * _hash(wx // 7, 0, 403) + 3 * _hash(wx // 2, 1, 403))
        for y in range(edge, T):
            i = max(0, 4 - (y - edge) // 5 - (_hash(wx // 4, 2, 403) > 0.6))
            s.set_at((x, y), GRASS[4] if y == edge else CLIFF[i])


def _opening(s, w, h, f):
    """The mouth of the cave, dark even at noon."""
    for x, y in ellipse_pixels(w // 2, h - 2, w // 2 - 4, h - 8):
        if 0 <= y < h:
            rim = math.hypot((x - w / 2) / (w / 2 - 4), (y - h + 2) / (h - 8))
            s.set_at((x, y), CLIFF[1] if rim > 0.93 else CAVE[1] if rim > 0.8 else CAVE[0])
    for x in range(6, w - 6):
        fill(s, CLIFF[4 if _hash(x // 3, 0, 404) > 0.4 else 3], x, h - 4, 1, 4)


def flood(s, c):
    """Grass under a few inches of water."""
    plains.grass(s, c)
    for y in range(T):
        for x in range(T):
            wx, wy = c.x * T + x, c.y * T + y
            v = math.sin(wx * 0.05 + 1.7 * math.sin(wy * 0.031)) + math.sin(wy * 0.09 + 1.3 * math.sin(wx * 0.043))
            glint = math.sin(wy * 0.9 + 2 * math.sin(wx * 0.07) + c.frame * math.pi / 2) > 0.96
            if v > -0.9 and glint and _hash(wx // 7, wy // 2, 409) > 0.5:
                s.set_at((x, y), STREAM[4])
            elif v > -0.2 or v > -0.9 and (x + y) % 2:
                s.set_at((x, y), STREAM[3 if v > 1 else 2])


# ----------------------------------------------------------------- the cave

def _rune(s, x, y, seed):
    """One letter of the Eldera, cut in stone and faintly lit."""
    r = rnd("rune", seed)
    fill(s, RUNE, x, y, 1, 6)
    fill(s, RUNE, x + 1, y + r.choice((0, 2, 5)), 2, 1)
    if r.random() > 0.4:
        fill(s, RUNE, x + 3, y + r.choice((0, 1, 3)), 1, 3)


def _arch(shut):
    def paint(s, w, h, f):
        """An arch made carefully by a human hand, with a word above it."""
        cx, r = w // 2, w // 2 - 10
        for y in range(16, h):
            for x in range(4, w - 4):
                off = math.hypot(x - cx, min(0, y - 16 - r - 6)) if y < 22 + r else abs(x - cx)
                if off < r:
                    s.set_at((x, y), CAVE[0])
                elif off < r + 6:
                    turn = math.atan2(y - 22 - r, x - cx) if y < 22 + r else y / 9
                    s.set_at((x, y), STONE[1 if int(turn * 6 if y < 22 + r else turn) % 2 else 3 if x < cx else 2])
        if shut:
            for y in range(24, h):
                for x in range(cx - r + 1, cx + r):
                    if s.get_at((x, y))[:3] == CAVE[0]:
                        s.set_at((x, y), STONE[1 if _hash(x // 3, y // 4, 405) > 0.3 else 2])
            _mark(s, cx, 40)
        for n in range(6):
            _rune(s, cx - 17 + n * 6, 7, n)
    return paint


def _mark(s, x, y):
    """The sign of the Praetia, as it is burned into Jason's palm."""
    for k in range(7):
        fill(s, RUNE, x - k, y - 6 + k, 1, 2)
        fill(s, RUNE, x + k, y - 6 + k, 1, 2)
    fill(s, RUNE, x - 8, y + 3, 17, 1)
    fill(s, RUNE, x - 2, y, 5, 1)


def _stone_door(s, w, h, f):
    _slab(s, STONE, 3, 5, w - 6, h - 5)
    for y in range(8, h - 3):
        for x in range(6, w - 6):
            if _hash(x // 3, y // 2, 406) < 0.12:
                s.set_at((x, y), STONE[1])
    _mark(s, w // 2, 22)
    for row in range(3):
        for n in range(6):
            _rune(s, 12 + n * 7, 33 + row * 9, row * 7 + n)


def _open_door(s, w, h, f):
    _slab(s, STONE, 3, 5, w - 6, h - 5)
    fill(s, CAVE[0], 8, 10, w - 16, h - 10)
    for y in range(h - 14, h):
        for x in range(8, w - 8):
            if (x + y) % 2 and y > h - 14 + 12 * abs(x / w - 0.5):
                s.set_at((x, y), CAVE[2])


def _basin(s, w, h, f):
    fill(s, STONE[1], 11, 18, 10, 12)
    fill(s, STONE[3], 12, 18, 2, 11)
    for x, y in ellipse_pixels(16, 14, 13, 7):
        s.set_at((x, y), STONE[3 if y < 12 else 2])
    for x, y in ellipse_pixels(16, 12, 10, 4):
        s.set_at((x, y), STREAM[4 if (x + f * 3 + y) % 9 == 0 else 3])


def _chalice(s, x, base, ramp, size=1.0):
    h = round(13 * size)
    r = max(2, round(4 * size))
    for y in range(h // 2):
        wide = r - (y > h // 3)
        fill(s, ramp[2], x - wide, base - h + y, 2 * wide + 1, 1)
        fill(s, ramp[3], x - wide, base - h + y, 1, 1)
        fill(s, ramp[1], x + wide, base - h + y, 1, 1)
    fill(s, ramp[1], x, base - h // 2, 1, h // 2)
    fill(s, ramp[2], x - r + 1, base - 1, 2 * r - 1, 1)


def _cup_shelf(s, w, h, f):
    """Cups, goblets and chalices of all sorts, further back than the light goes."""
    ramps = [v for k, v in CUPS.items() if k != "cup_wood"]
    for n, base in enumerate(range(17, h - 4, 15)):
        for x in range(5, w - 4, 9):
            k = _hash(x, n, 407)
            _chalice(s, x + int(3 * k), base, ramps[int(k * 3)], 0.6 + 0.35 * _hash(x, n, 408))
        fill(s, OAK[3], 0, base, w, 1)
        fill(s, OAK[1], 0, base + 1, w, 2)


def _cup(name):
    def paint(s, w, h, f):
        _slab(s, STONE, 7, 17, 18, 14)
        cup = pygame.Surface((T, T), pygame.SRCALPHA)
        if name == "cup_wood":  # a simple bowl
            for x, y in ellipse_pixels(16, 13, 6, 5):
                if y > 11:
                    cup.set_at((x, y), CEDAR[2 if x < 17 else 1])
            fill(cup, CEDAR[4], 10, 11, 13, 1)
        else:
            _chalice(cup, 16, 18, CUPS[name], 1.25 if name == "cup_jewel" else 1.0)
        s.blit(outline(cup), (0, 0))
    return paint


def _wine(s, w, h, f):
    _slab(s, STONE, 2, 6, w - 4, h - 8)
    fill(s, OUTLINE, 6, 10, w - 12, h - 17)
    for y in range(11, h - 8):
        for x in range(7, w - 7):
            v = math.sin(x * 0.25 + f * math.pi / 2) + math.sin(y * 0.7 + x * 0.08)
            s.set_at((x, y), WINE[3 if v > 1.5 else 2 if v > 0 else 1])


# ------------------------------------------------------------------ Macafir

def gulf(s, c):
    """The gap between two continents: air, going down past where the light stops."""
    for y in range(T):
        for x in range(T):
            wx, wy = c.x * T + x, c.y * T + y
            v = math.sin(wx * 0.021 + 1.3 * math.sin(wy * 0.03)) + math.sin(wy * 0.05 + wx * 0.013)
            s.set_at((x, y), VOID[2 if v > 0.9 + (x + y) % 2 * 0.3 else 1 if v > -0.5 + (x + y) % 2 * 0.3 else 0])
    for side in (-1, 1):  # the broken edge of the ground
        if c.n(side, 0) not in ("gulf", "rope_bridge", None):
            for y in range(T):
                wide = 4 + int(9 * _hash((c.y * T + y) // 6, side, 418))
                for x in range(wide):
                    i = max(0, 3 - 3 * x // wide - (_hash(x // 3, (c.y * T + y) // 5, 419) > 0.6))
                    s.set_at((x if side < 0 else T - 1 - x, y), CLIFF[i])
    if c.n(0, -1) not in ("gulf", "rope_bridge", None):
        for x in range(T):
            wx = c.x * T + x
            for y in range(13 + int(12 * _hash(wx // 6, 0, 410))):
                s.set_at((x, y), CLIFF[max(0, 3 - y // 7 - (_hash(wx // 5, y // 6, 411) > 0.6))])


def rope_bridge(s, c):
    """Slats on two ropes, with nothing under them."""
    gulf(s, c)
    sag = round(2 * math.sin(c.x * 0.9 + c.frame * math.pi / 2))
    for x in range(0, T, 6):
        tone = 1 + int(3 * _hash(c.x * T + x, 0, 412))
        fill(s, DECK[0], x, 6 + sag, 5, 21)
        fill(s, DECK[tone], x, 6 + sag, 4, 20)
        fill(s, DECK[4], x, 6 + sag, 1, 20)
    for y in (4, 26):
        fill(s, BONE[1], 0, y + sag, T, 2)
        fill(s, BONE[0], 0, y + sag + 1, T, 1)
        for x in (4, 20):
            fill(s, BONE[0], x, y + sag - 4, 1, 5)


def canopy(s, c):
    """Boughs of the great cedar, one behind another, and the drop between them."""
    for y in range(T):
        for x in range(T):
            wx, wy = c.x * T + x, c.y * T + y
            row, k = wy // 11, wy % 11
            q = wx + int(23 * _hash(row, 0, 413))
            n, e = q // 26, q % 26
            deep = _hash(n, row, 414)
            droop = k - 4 + ((e - 13) / 6) ** 2
            i = 0 if deep < 0.18 else 4 if droop < 0 and deep > 0.7 else 3 if droop < 0 else 2 if droop < 4 else 1
            if i and _hash(wx, wy // 2, 415) > 0.72:
                i -= 1
            s.set_at((x, y), LEAF[i] if i else VOID[0])


def _bark_at(wx, wy):
    ridge = wx + int(4 * math.sin(wy * 0.05) + 3 * math.sin(wy * 0.021 + wx * 0.05))
    k = ridge % 11
    i = 4 if k < 2 else 0 if k == 10 else 1 if k > 7 else 3 if k < 5 else 2
    if _hash(ridge // 11, wy // 13, 416) > 0.8:
        i = max(0, i - 1)
    return CEDAR[i]


def cedar(s, c):
    """The trunk of a tree as wide as a village."""
    for y in range(T):
        for x in range(T):
            s.set_at((x, y), _bark_at(c.x * T + x, c.y * T + y))
    for side in (-1, 1):
        if c.n(side, 0) not in TRUNK:  # it curves away into shade
            for y in range(T):
                for x in range(10):
                    if x < 4 or (x + y) % 2:
                        s.set_at((x if side < 0 else T - 1 - x, y), CEDAR[0])


TRUNK = {"cedar", "owl_door", "oak_doors", "owl_window", None}


def deck(s, c):
    """A platform of planks so finely joined that no hands made it."""
    for y in range(T):
        for x in range(T):
            wx, wy = c.x * T + x, c.y * T + y
            k = wy % 8
            i = 4 if k == 0 else 1 if k == 7 else 3 if _hash(wx // 9, wy // 8, 417) > 0.6 else 2
            if (wx + wy // 8 * 17) % 48 == 0:
                i = 1
            s.set_at((x, y), DECK[i])
    if c.n(0, 1) in ("canopy", "gulf"):  # the carved edge, and the ropes that hold it
        fill(s, DECK[4], 0, T - 8, T, 2)
        fill(s, DECK[1], 0, T - 6, T, 6)
        for x in range(2, T, 6):
            fill(s, DECK[3], x, T - 5, 3, 3)
            _put(s, x + 1, T - 4, DECK[0])
    for side, x in ((-1, 0), (1, T - 2)):
        if c.n(side, 0) in ("canopy", "gulf"):
            fill(s, BONE[1], x, 0, 2, T)
            for y in range(0, T, 4):
                fill(s, BONE[0], x, y, 2, 1)
    if c.n(0, -1) in TRUNK:
        for y in range(6):
            for x in range(T):
                if y < 3 or (x + y) % 2:
                    s.set_at((x, y), DECK[0])


def tree_stairs(s, c):
    """The stair that winds around the tree."""
    for y in range(T):
        for x in range(T):
            k = y % 8
            s.set_at((x, y), DECK[4 if k < 2 else 3 if k < 5 else 1 if k < 7 else 0])
    for side, x in ((-1, 0), (1, T - 3)):
        if c.n(side, 0) != "tree_stairs":
            fill(s, CEDAR[1], x, 0, 3, T)
            fill(s, CEDAR[3], x, 0, 1, T)




def _owl_door(s, w, h, f):
    """A round door, a foot and a half high."""
    for x, y in ellipse_pixels(16, 20, 10, 11):
        s.set_at((x, y), DECK[3])
    for x, y in ellipse_pixels(16, 21, 8, 10):
        s.set_at((x, y), GLOW[1] if y < 15 else CEDAR[2 if x % 4 else 1])
    fill(s, GLOW[3], 20, 22, 2, 2)


def _owl_window(s, w, h, f):
    for x, y in ellipse_pixels(16, 16, 8, 8):
        s.set_at((x, y), DECK[3])
    for x, y in ellipse_pixels(16, 16, 6, 6):
        s.set_at((x, y), GLOW[2 if x + y < 32 else 1])
    fill(s, DECK[2], 15, 10, 2, 13)


def _oak_doors(s, w, h, f):
    """Solid oak, at least a foot thick."""
    _slab(s, OAK, 2, 3, w - 4, h - 3)
    for x in range(6, w - 6):
        for y in range(7, h):
            s.set_at((x, y), OAK[1 if x % 8 == 0 else 3 if x % 8 == 1 else 2])
    fill(s, OUTLINE, w // 2 - 1, 5, 2, h - 5)
    for side in (-1, 1):  # a wing carved on each leaf
        for n in range(6):
            x = w // 2 + side * (7 + n * 3)
            fill(s, GOLD[2], min(x, x + side), 16 + n * 2, 2, 20 - n * 2)
            fill(s, GOLD[3], x, 16 + n * 2, 1, 8)
        fill(s, GOLD[3], w // 2 + side * 5 - 1, 44, 2, 5)


def _throne(s, w, h, f):
    """An intricately carved throne, made for someone who weighs three hundred pounds."""
    cx = w // 2
    for side in (-1, 1):
        for n in range(9):  # wings for its back
            x = cx + side * (12 + n * 4)
            top = 4 + abs(n - 4) * 3
            fill(s, OUTLINE, x - 3, top - 1, 6, h - top - 14)
            fill(s, GOLD[1 + (n % 2)], x - 2, top, 4, h - top - 16)
            fill(s, GOLD[3], x - 2, top, 1, h - top - 20)
    _slab(s, OAK, cx - 18, 10, 36, h - 14)
    fill(s, CLOTH[2], cx - 13, 16, 26, h - 26)
    fill(s, CLOTH[3], cx - 13, 16, 26, 2)


MAKERS = {
    "cliff_face": cliff_face, "brink": brink, "flood": flood, "gulf": gulf, "rope_bridge": rope_bridge,
    "canopy": canopy, "cedar": cedar, "deck": deck, "tree_stairs": tree_stairs,
    "cave_opening": _picture(_opening, cliff_face),
    "arch": _picture(_arch(False), _wall), "arch_shut": _picture(_arch(True), _wall),
    "stone_door": _picture(_stone_door, _wall), "open_door": _picture(_open_door, _wall),
    "basin": _picture(_basin, _floor), "cup_shelf": _picture(_cup_shelf, _wall), "wine": _picture(_wine, _floor),
    **{name: _picture(_cup(name), _floor) for name in CUPS},
    "owl_door": _picture(_owl_door, cedar), "owl_window": _picture(_owl_window, cedar),
    "oak_doors": _picture(_oak_doors, cedar), "throne": _picture(_throne, _wall),
}
tiles.MAKERS.update(MAKERS)
tiles.WHOLE_MAP |= MAKERS.keys()
interiors.FLOORS.add("flood")
interiors.FLOOR_MAKERS["flood"] = flood
tiles.ANIMATED |= {"flood", "rope_bridge", "basin", "wine"}
interiors.LIGHTS.update({"stone_door": (COOL, 90), "arch": (COOL, 70), "arch_shut": (COOL, 60), "basin": (COOL, 100),
                         "wine": (WARM, 110), "cup_wood": (WARM, 50)})
