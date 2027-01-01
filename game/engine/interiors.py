"""Indoor and cave tiles, and the light that falls on them.

These join the outdoor tiles in `tiles.MAKERS`. Furniture is drawn as one
picture across every tile it covers (a table three tiles wide is one table),
so a map just repeats the tile's character. A room is a floor, two rows of
wall along its top, and "void" around it: the void next to a room draws the
cut edge of its walls, and the rest is black.

Rooms are painted in full light; `light` then darkens the whole scene down to
a map's ambient colour, except around hearths, candles, windows and lanterns.
"""
from functools import partial
import itertools
import math

import pygame

from game.engine import tiles
from game.engine.pixel import OUTLINE, ellipse_pixels, fill, outline, rnd
from game.engine.tiles import (GLOW, GOLD, GRASS, ICE, IRON, LOG, ROCK, SEA, SNOW, STONE, K, T, _hash,
                               _put, _surf)

# Darkest to lightest, like the master palette, but warmer: these are only ever seen by firelight.
OAK = [(26, 17, 17), (42, 28, 24), (62, 42, 33), (86, 59, 44), (114, 82, 60)]
BOARDS = [(38, 28, 26), (60, 45, 38), (82, 62, 50), (98, 76, 60), (120, 96, 76)]
DARK_BOARDS = [(28, 20, 20), (44, 31, 28), (62, 45, 38), (76, 56, 46), (96, 73, 58)]
TABLE = [(32, 21, 19), (58, 39, 31), (92, 64, 48), (122, 88, 64), (150, 114, 84)]
FLAG = [(28, 28, 36), (46, 47, 58), (66, 67, 78), (82, 83, 92), (102, 102, 108)]
COAL = [(12, 11, 16), (24, 23, 30), (40, 39, 48), (66, 64, 74)]
EMBER = [(70, 20, 18), (150, 48, 22), (224, 110, 40), (250, 190, 92), (255, 238, 186)]
CLOTH = [(44, 20, 24), (70, 30, 30), (98, 42, 38), (126, 62, 50)]
BONE = [(96, 88, 78), (140, 130, 112), (180, 170, 148), (208, 200, 178)]
CAVE = [(14, 15, 24), (24, 27, 38), (38, 43, 56), (54, 60, 74), (74, 82, 96), (100, 110, 122)]
NIGHT = [(8, 10, 24), (14, 20, 42), (24, 34, 62), (40, 54, 88), (178, 192, 214)]

BASALT = [(14, 11, 16), (28, 21, 26), (44, 34, 38), (62, 48, 50), (86, 66, 62), (116, 88, 76)]
RIME = [(22, 32, 54), (40, 58, 88), (64, 90, 124), (94, 126, 158), (134, 166, 190), (190, 214, 226)]
ROCKS = {"cave_floor": CAVE, "cave_wall": CAVE, "basalt": BASALT, "basalt_wall": BASALT, "rime": RIME,
         "rime_wall": RIME}

FLOORS = {"boards", "dark_boards", "flags", "cave_floor", "basalt", "rime"}
WALLS = {"log_wall", "oak_wall", "stone_wall", "cave_wall", "basalt_wall", "rime_wall"}
DAY = ((150, 178, 206), (174, 196, 216), (200, 212, 222), (222, 224, 220))  # sky in a window, top to sill
ANIMATED = {"hearth", "forge_fire", "table", "bar", "tide_pool", "sea_window", "altar", "candelabra"}
_pictures = {}


def _find(c, names):
    """Which of these tiles this map uses: a room has one kind of floor and one kind of wall."""
    return next((n for row in c.grid for n in row if n in names), None)


def _region(c, names=None):
    """This tile's place in the block of the same tile: (column, row, width, height)."""
    names = names or {c.name}
    i = j = 0
    while c.n(-i - 1, 0) in names:
        i += 1
    while c.n(0, -j - 1) in names:
        j += 1
    w, h = i + 1, j + 1
    while c.n(w - i, 0) in names:
        w += 1
    while c.n(0, h - j) in names:
        h += 1
    return i, j, w, h


def _picture(paint, base, over=0, names=None):
    """A tile maker for a thing that may span several tiles.

    `paint(surface, w, h, frame)` draws it once, in pixels, on a canvas with
    `over` extra rows on top that stand in front of whoever is behind it.
    """
    def maker(s, c):
        base(s, c)
        i, j, w, h = _region(c, names)
        key = (paint, w, h, c.frame)
        if key not in _pictures:
            canvas = pygame.Surface((w * T, h * T + over), pygame.SRCALPHA)
            paint(canvas, w * T, h * T + over, c.frame)
            _pictures[key] = canvas
        img = _pictures[key]
        s.blit(img, (-i * T, -j * T - over))
        if j or not over:
            return None
        front = _surf()
        front.blit(img, (-i * T, T - over))
        return front
    return maker


def _slab(s, ramp, x, y, w, h):
    """An outlined block lit from the upper left."""
    fill(s, OUTLINE, x, y, w, h)
    fill(s, ramp[2], x + 1, y + 1, w - 2, h - 2)
    fill(s, ramp[3], x + 1, y + 1, w - 2, 1)
    fill(s, ramp[3], x + 1, y + 1, 1, h - 2)
    fill(s, ramp[1], x + 1, y + h - 2, w - 2, 1)
    fill(s, ramp[1], x + w - 2, y + 1, 1, h - 2)


def _grain(s, ramp, x, y, w, h, seed, across=True):
    """Planks with grain, seams and the odd knot; `across` runs them left to right."""
    for yy in range(h):
        for xx in range(w):
            a, b = (yy, xx) if across else (xx, yy)
            plank, k = a // 7, a % 7
            col = ramp[2]
            if k == 0:
                col = ramp[3]
            elif k == 6:
                col = ramp[1]
            elif _hash(b // 6, plank * 7 + k, seed) < 0.16:
                col = ramp[1] if k > 3 else ramp[3]
            _put(s, x + xx, y + yy, col)


def _stones(s, ramp, x, y, w, h, seed, course=8):
    """Rough courses of cut stone."""
    for yy in range(h):
        row, k = yy // course, yy % course
        for xx in range(w):
            q = xx + (row % 2) * 7
            n = q // 14
            edge = q % 14
            tone = _hash(n, row, seed)
            i = 3 if tone > 0.7 else 1 if tone < 0.2 else 2
            if k == course - 1 or edge == 13:
                i = 0
            elif k == 0 or edge == 0:
                i = min(i + 1, 4)
            elif _hash(xx, yy, seed + 1) < 0.06:
                i = max(i - 1, 1)
            _put(s, x + xx, y + yy, ramp[i])


def _flames(s, cx, base, w, h, frame, seed=0):
    """Tongues of fire: white-hot at the root, red at the tips."""
    for x in range(int(cx - w / 2), int(cx + w / 2) + 1):
        u = (x - cx) / (w / 2 + 0.5)
        tongue = 0.62 + 0.38 * math.sin(x * 1.05 + seed + frame * 1.9)
        reach = h * max(0.0, 1 - u * u) ** 0.7 * tongue
        for k in range(int(reach)):
            v = k / max(reach, 1) + abs(u) * 0.35
            i = 4 if v < 0.22 else 3 if v < 0.48 else 2 if v < 0.78 else 1
            _put(s, x, base - k, EMBER[i])
    for n in range(3):  # sparks
        sx = int(cx - w / 2 + _hash(n, frame, seed + 5) * w)
        _put(s, sx, base - h - int(_hash(n, frame, seed + 6) * 6), EMBER[3])


# -------------------------------------------------------------------- floors

def _floor_shadow(s, c):
    """Things standing on the floor shade it below and to the right of them."""
    def tall(dx, dy):
        n = c.n(dx, dy)
        return n is not None and n not in FLOORS and n not in ("rug", "mat", "bench", "ledge", "tide_pool",
                                                              "glaze", "crust")

    for y in range(T):
        for x in range(T):
            d = min(y if tall(0, -1) else 99, x + 2 if tall(-1, 0) and c.n(-1, 0) != "void" else 99)
            if d < 4 or (d < 7 and (x + y) % 2):
                r, g, b = s.get_at((x, y))[:3]
                s.set_at((x, y), (r * 5 // 9, g * 5 // 9, b * 6 // 9))


def _boards(ramp):
    def maker(s, c):
        wx0, wy0 = c.x * T, c.y * T
        for y in range(T):
            wy = wy0 + y
            row, k = wy // 8, wy % 8
            for x in range(T):
                wx = wx0 + x + int(_hash(row, 0, 3) * 90)
                end = wx % 74
                tone = _hash(wx // 74, row, 4)
                i = 3 if tone > 0.72 else 2
                if k == 7:
                    i = 0
                elif k == 0:
                    i = min(i + 1, 4)
                elif end == 0:
                    i = 0
                elif end in (3, 71) and k in (2, 5):
                    i = 1  # nail heads
                elif _hash(wx // 9, wy, 5) < 0.13:
                    i -= 1
                s.set_at((x, y), ramp[i])
        _floor_shadow(s, c)
    return maker


def _flagstones(s, c):
    wx0, wy0 = c.x * T, c.y * T
    for y in range(T):
        for x in range(T):
            wx, wy = wx0 + x, wy0 + y
            row, k = wy // 16, wy % 16
            q = wx + (row % 2) * 11 + int(_hash(row, 1, 60) * 8)
            stone, e = q // 22, q % 22
            tone = _hash(stone, row, 61)
            i = 3 if tone > 0.75 else 1 if tone < 0.18 else 2
            if k == 15 or e == 21:
                i = 0
            elif k == 0 or e == 0:
                i = min(i + 1, 4)
            elif _hash(wx, wy, 62) < 0.05:
                i = max(i - 1, 1)
            col = FLAG[i]
            if _hash(wx // 2, wy // 2, 63) < 0.012:
                col = COAL[1]  # cinders trodden into the floor
            s.set_at((x, y), col)
    _floor_shadow(s, c)


def _cave_floor(s, c):
    rock = ROCKS[_find(c, FLOORS)]
    wx0, wy0 = c.x * T, c.y * T
    for y in range(T):
        for x in range(T):
            wx, wy = wx0 + x, wy0 + y
            a = 0.5 * math.sin(K * (3 * wx + 4 * wy) + 1) + 0.5 * math.sin(K * (7 * wx - 3 * wy))
            a += (_hash(wx // 3, wy // 2, 70) - 0.5) * 0.7
            i = 3 if a > 0.62 else 1 if a < -0.72 else 2
            s.set_at((x, y), rock[i])
    r = rnd("cave-floor", c.x, c.y)
    for _ in range(3):  # wet sheen and pebbles
        x, y = r.randrange(3, 27), r.randrange(3, 28)
        if r.random() < 0.5:
            fill(s, rock[4], x, y, r.randint(2, 5), 1)
            fill(s, rock[1], x + 1, y + 1, 4, 1)
        else:
            fill(s, rock[4], x, y, 2, 1)
            fill(s, rock[3], x, y + 1, 3, 1)
            fill(s, rock[0], x, y + 2, 3, 1)
    _floor_shadow(s, c)


FLOOR_MAKERS = {"boards": _boards(BOARDS), "dark_boards": _boards(DARK_BOARDS), "flags": _flagstones,
                "cave_floor": _cave_floor, "basalt": _cave_floor, "rime": _cave_floor}


def _floor(s, c):
    FLOOR_MAKERS[_find(c, FLOORS)](s, c)


# --------------------------------------------------------------------- walls

def _log_face(s, wx0, Y0):
    for y in range(T):
        ly = (Y0 + y) % 9
        i = (3, 4, 3, 3, 2, 2, 2, 1, 0)[ly]
        for x in range(T):
            wx = wx0 + x
            j = i
            if 0 < ly < 7 and _hash(wx // 7, (Y0 + y), 80) < 0.14:
                j = max(i - 1, 1)
            s.set_at((x, y), OAK[j])


def _oak_face(s, wx0, Y0):
    """Dark oak panelling between carved posts: Sven Ayton's best work."""
    for y in range(T):
        Y = Y0 + y
        for x in range(T):
            wx = wx0 + x
            p = wx % 64
            i = 2
            if p < 9:  # a post
                i = (0, 3, 4, 3, 2, 2, 2, 1, 0)[p]
                if Y in (18, 19, 48, 49) and 0 < p < 8:
                    i = 4 if Y in (18, 48) else 1
            elif Y in (34, 35, 36):
                i = (4, 3, 0)[Y - 34]  # the rail between upper and lower panels
            else:
                k = (p - 9) % 11
                i = 0 if k == 0 else 3 if k == 1 else 2
                if _hash(wx, Y // 5, 81) < 0.12 and k > 1:
                    i = 1
            s.set_at((x, y), OAK[max(i - (0 if p < 9 else 1 if i > 2 else 0), 0)])


def _stone_face(s, wx0, Y0):
    for y in range(T):
        row, k = (Y0 + y) // 9, (Y0 + y) % 9
        for x in range(T):
            q = wx0 + x + (row % 2) * 9 + int(_hash(row, 2, 82) * 6)
            n, e = q // 18, q % 18
            tone = _hash(n, row, 83)
            i = 3 if tone > 0.72 else 1 if tone < 0.25 else 2
            if k == 8 or e == 17:
                i = 0
            elif k == 0 or e == 0:
                i = min(i + 1, 4)
            elif _hash(wx0 + x, Y0 + y, 84) < 0.06:
                i = max(i - 1, 1)
            s.set_at((x, y), STONE[i])


def _cave_face(s, wx0, Y0, rock=CAVE):
    for y in range(T):
        for x in range(T):
            wx, Y = wx0 + x, Y0 + y
            a = 0.55 * math.sin(K * 5 * wx + Y * 0.05) + 0.35 * math.sin(K * 13 * wx + Y * 0.11 + 2)
            a += 0.35 * math.sin(Y * 0.32 + math.sin(K * 3 * wx) * 2.4)
            a += (_hash(wx // 2, Y // 3, 85) - 0.5) * 0.5
            i = 4 if a > 0.85 else 3 if a > 0.35 else 2 if a > -0.25 else 1 if a > -0.8 else 0
            if Y < 14 and (Y < 8 or (x + y) % 2):
                i = max(i - 1, 0)
            s.set_at((x, y), rock[i])


FACES = {"log_wall": _log_face, "oak_wall": _oak_face, "stone_wall": _stone_face, "cave_wall": _cave_face,
         "basalt_wall": partial(_cave_face, rock=BASALT), "rime_wall": partial(_cave_face, rock=RIME)}


def _wall(s, c):
    """A wall seen from inside: ceiling beam at the top, skirting at the bottom."""
    kind = _find(c, WALLS)
    rock = ROCKS.get(kind)
    top = 0
    while c.n(0, top - 1) not in (None, "void"):
        top -= 1
    Y0 = -top * T
    FACES[kind](s, c.x * T, Y0)
    if top == 0:
        for y in range(9):
            for x in range(T):
                if rock:
                    if y < 3 + 3 * _hash((c.x * T + x) // 3, 0, 86):
                        s.set_at((x, y), rock[0])
                else:
                    s.set_at((x, y), OAK[(3, 2, 2, 1, 0)[y]] if y < 5 else OAK[0] if (x + y) % 2 or y < 7
                             else s.get_at((x, y)))
    below = c.n(0, 1)
    if below is not None and (below in FLOORS or c.y + 1 < len(c.grid) and Y0 == T):
        if rock:
            for x in range(T):
                h = 2 + int(3 * _hash((c.x * T + x) // 4, 1, 87))
                fill(s, rock[1], x, T - h, 1, h)
                if x % 2:
                    _put(s, x, T - h - 1, rock[1])
        elif kind == "stone_wall":
            fill(s, STONE[3], 0, T - 6, T, 1)
            fill(s, STONE[1], 0, T - 5, T, 4)
            fill(s, OUTLINE, 0, T - 1, T, 1)
        else:
            fill(s, OAK[4], 0, T - 7, T, 1)
            fill(s, OAK[2], 0, T - 6, T, 4)
            fill(s, OAK[0], 0, T - 2, T, 2)


def _void(s, c):
    """Black, with the cut top of the wall where it meets a room."""
    s.fill((0, 0, 0))
    cave = _find(c, WALLS) in ROCKS
    around = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if c.n(dx, dy) not in (None, "void")]
    if not around:
        return
    ramp = CAVE if cave else STONE if _find(c, WALLS) == "stone_wall" else OAK
    for y in range(T):
        for x in range(T):
            d, side = min((max(max(dx * T - x, x - dx * T - T + 1, 0), max(dy * T - y, y - dy * T - T + 1, 0)),
                           (dx, dy)) for dx, dy in around)
            deep = 10
            if cave:
                deep = 9 + int(4 * _hash((c.x * T + x) // 4 + (c.y * T + y) // 4, 3, 88))
            if d > deep:
                continue
            i = 1 if d < deep - 1 else 0
            if d == 1:
                i = 3 if side[1] >= 0 else 2
            elif d == 2:
                i = 2
            elif d == deep:
                i = 0
            elif _hash((c.x * T + x) // (5 if side[1] else 2), (c.y * T + y) // (2 if side[1] else 5), 89) < 0.15:
                i = 2
            s.set_at((x, y), ramp[i])


# ----------------------------------------------------------- against the wall

def _hearth(s, w, h, f):
    """A stone fireplace with an oak mantel and a pot over the flames."""
    _stones(s, STONE, 6, 0, w - 12, 26, 90)                      # chimney breast
    fill(s, OUTLINE, 5, 0, 1, 26)
    fill(s, OUTLINE, w - 6, 0, 1, 26)
    _stones(s, STONE, 1, 26, w - 2, h - 28, 91)
    fill(s, OUTLINE, 0, 24, 1, h - 26)
    fill(s, OUTLINE, w - 1, 24, 1, h - 26)
    _slab(s, OAK, 0, 20, w, 7)                                    # mantel
    fill(s, OAK[4], 1, 21, w - 2, 1)
    cx = w / 2 - 0.5
    for x, y in ellipse_pixels(cx, 42, w / 2 - 10, 11):          # the arch
        if y < 43:
            _put(s, x, y, (16, 9, 10))
    fill(s, (16, 9, 10), 10, 42, w - 20, h - 44)
    for y in range(44, h - 2):                                    # firelight on the back bricks
        for x in range(12, w - 12):
            if (x + y) % 2 == 0 and abs(x - cx) < (y - 40):
                _put(s, x, y, EMBER[0])
    for k in range(3):                                            # logs
        fill(s, LOG[1], 15 + k * 3, h - 6 - k * 2, w - 30 - k * 6, 2)
        fill(s, LOG[3], 15 + k * 3, h - 6 - k * 2, w - 30 - k * 6, 1)
    _flames(s, cx, h - 7, w - 28, 21, f, 1)
    fill(s, EMBER[2], 16, h - 4, w - 32, 1)
    fill(s, EMBER[1], 13, h - 3, w - 26, 1)
    fill(s, IRON[0], int(cx), 33, 1, 5)                           # the pot on its hook
    for x, y in ellipse_pixels(cx, 41, 6, 4.4):
        _put(s, x, y, IRON[2] if x < cx - 2 and y < 41 else IRON[1] if y < 43 else IRON[0])
    fill(s, IRON[2], int(cx) - 6, 37, 13, 1)
    # On the mantel: a candle, a cross and a jug.
    fill(s, BONE[3], 10, 14, 2, 6)
    fill(s, EMBER[3], 10, 11, 2, 2)
    _put(s, 10 + f % 2, 10, EMBER[4])
    fill(s, GOLD[2], int(cx), 9, 2, 11)
    fill(s, GOLD[2], int(cx) - 3, 12, 8, 2)
    fill(s, GOLD[3], int(cx), 9, 1, 11)
    fill(s, STONE[3], w - 16, 13, 6, 7)
    fill(s, STONE[4], w - 16, 13, 2, 7)
    fill(s, OUTLINE, w - 15, 12, 4, 1)
    fill(s, STONE[4], 1, h - 2, w - 2, 1)                         # hearthstone
    fill(s, STONE[1], 1, h - 1, w - 2, 1)


def _forge_fire(s, w, h, f):
    """The smith's hearth: a waist-high bed of coals under a sooty hood, with bellows at its side."""
    cx = w // 2
    for y in range(0, 30):                                        # the hood, widening downward
        half = 15 + y * (cx - 20) // 30
        for x in range(cx - half, cx + half):
            t = (x - cx + half) / (2 * half)
            i = 3 if t < 0.18 else 2 if t < 0.6 else 1
            if y % 10 == 9 or (x + y // 10 * 7) % 15 == 0:
                i = 0
            if y > 20 and _hash(x, y, 95) < (y - 20) / 14:
                i = 0
            s.set_at((x, y), STONE[i])
        s.set_at((cx - half, y), OUTLINE)
        s.set_at((cx + half - 1, y), OUTLINE)
    fill(s, IRON[2], 6, 29, w - 12, 1)
    fill(s, IRON[1], 6, 30, w - 12, 2)
    fill(s, OUTLINE, 6, 32, w - 12, 1)
    fill(s, (14, 9, 12), 8, 33, w - 16, 12)
    for y in range(33, 45):
        for x in range(12, w - 12):
            if (x + y) % 2 == 0 and abs(x - cx) < 10 + (y - 32) * 2:
                s.set_at((x, y), EMBER[0])
    for x in range(10, w - 10):                                   # coals heaped in the bed
        top = 43 - int(5 * math.sin((x - 10) / (w - 20) * math.pi)) - int(_hash(x // 3, 0, 96) * 2)
        for y in range(top, 48):
            near = 1 - abs(x - cx) / (cx - 8)
            hot = _hash(x // 2, y // 2 + f, 97) * 0.7 + near * 0.7
            s.set_at((x, y), EMBER[4] if hot > 1.18 else EMBER[3] if hot > 0.98 else EMBER[2] if hot > 0.75
                     else EMBER[1] if hot > 0.5 else COAL[1])
    _flames(s, cx, 41, 40, 11, f, 2)
    _stones(s, STONE, 2, 47, w - 4, h - 48, 98, course=6)
    fill(s, STONE[4], 2, 46, w - 4, 1)
    fill(s, OUTLINE, 1, 46, 1, h - 46)
    fill(s, OUTLINE, w - 2, 46, 1, h - 46)
    fill(s, OUTLINE, 1, h - 1, w - 2, 1)
    for x in range(20, w - 20):                                   # its glow on the stone lip
        if x % 2:
            s.set_at((x, 46), EMBER[2])
        elif x % 4:
            s.set_at((x, 47), EMBER[1])
    bx = 4                                                        # bellows
    for k in range(5):
        fill(s, OAK[3] if k % 2 else OAK[1], bx + k, 36 + k, 14 - k, 2)
    fill(s, OAK[4], bx, 35, 15, 1)
    fill(s, IRON[2], bx + 12, 41, 7, 2)
    fill(s, OUTLINE, bx, 34, 15, 1)


def _weapon_rack(s, w, h, f):
    """Blades hung in a row, with a shield at the end."""
    fill(s, OUTLINE, 2, 19, w - 4, 6)
    fill(s, OAK[3], 3, 20, w - 6, 1)
    fill(s, OAK[2], 3, 21, w - 6, 3)
    n = (w - 26) // 9
    for k in range(n):
        x = 7 + k * 9
        length = 27 + int(_hash(k, w, 99) * 9)
        fill(s, OUTLINE, x - 1, 12, 5, 9)
        fill(s, OAK[3] if k % 2 else CLOTH[2], x, 13, 3, 7)
        fill(s, GOLD[2], x, 12, 3, 2)
        fill(s, OUTLINE, x - 3, 19, 9, 3)
        fill(s, IRON[2], x - 2, 20, 7, 1)
        fill(s, OUTLINE, x - 1, 22, 5, length)
        fill(s, (104, 108, 122), x, 22, 3, length - 2)
        fill(s, (150, 156, 168), x, 22, 1, length - 2)
        fill(s, (66, 70, 84), x + 2, 22, 1, length - 2)
        fill(s, (150, 156, 168), x + 1, 22 + length - 2, 1, 1)
    cx = w - 11
    for x, y in ellipse_pixels(cx, 33, 9, 10):
        d = ((x - cx) / 9) ** 2 + ((y - 33) / 10) ** 2
        s.set_at((x, y), IRON[2] if d > 0.72 else CLOTH[3] if x < cx - 2 else CLOTH[2])
    for x, y in ellipse_pixels(cx, 33, 2.5, 2.5):
        s.set_at((x, y), GOLD[3] if x < cx else GOLD[1])


def _tools(s, w, h, f):
    """Tongs, hammers and horseshoes on pegs, over a bench cluttered with work."""
    pale = (134, 138, 150)
    fill(s, OUTLINE, 1, 13, w - 2, 5)
    fill(s, OAK[4], 2, 14, w - 4, 1)
    fill(s, OAK[2], 2, 15, w - 4, 2)
    for k, x in enumerate(range(6, w - 8, 11)):
        if k % 3 == 0:    # tongs
            for y in range(17, 41):
                gap = abs(y - 25) // 5
                fill(s, OUTLINE, x - gap - 1, y, 4 + gap * 2, 1)
                fill(s, pale, x - gap, y, 1, 1)
                fill(s, IRON[2], x + 1 + gap, y, 1, 1)
        elif k % 3 == 1:  # a hammer
            fill(s, OUTLINE, x, 25, 4, 16)
            fill(s, OAK[4], x + 1, 25, 2, 15)
            fill(s, OUTLINE, x - 3, 18, 10, 8)
            fill(s, IRON[2], x - 2, 19, 8, 6)
            fill(s, pale, x - 2, 19, 8, 1)
            fill(s, pale, x - 2, 19, 1, 5)
        else:             # a horseshoe
            for a in range(20):
                t = math.pi * (0.72 + a / 19 * 1.56)
                px, py = round(x + 2 + 4.4 * math.cos(t)), round(25 + 5 * math.sin(t))
                fill(s, OUTLINE, px, py, 3, 3)
            for a in range(20):
                t = math.pi * (0.72 + a / 19 * 1.56)
                px, py = round(x + 2 + 4.4 * math.cos(t)), round(25 + 5 * math.sin(t))
                fill(s, pale if a < 11 else IRON[2], px + 1, py + 1, 1, 1)
    _slab(s, TABLE, 0, 44, w, 8)                                  # the bench
    for x in (3, w - 9):
        _slab(s, OAK, x, 51, 6, h - 51)
    fill(s, (18, 14, 18), 9, 52, w - 18, h - 53)
    for x in range(12, w - 14, 7):                                # bar stock stored beneath
        fill(s, IRON[2], x, 56, 5, 5)
        fill(s, pale, x, 56, 5, 1)
    fill(s, OUTLINE, w // 2 - 3, 40, 14, 5)
    fill(s, pale, w // 2 - 2, 41, 12, 1)
    fill(s, IRON[2], w // 2 - 2, 42, 12, 2)


def _shelf(s, w, h, f):
    """A dresser: plates and jars above, cupboard doors below."""
    _slab(s, OAK, 2, 6, w - 4, h - 8)
    fill(s, OAK[0], 5, 9, w - 10, 24)
    for y in (19, 32):
        fill(s, OAK[4], 4, y, w - 8, 1)
        fill(s, OAK[2], 4, y + 1, w - 8, 1)
        fill(s, OUTLINE, 4, y + 2, w - 8, 1)
    for k, x in enumerate(range(6, w - 11, 8)):
        kind = int(_hash(k, w, 101) * 3)
        if kind == 0:   # a plate on edge
            for px, py in ellipse_pixels(x + 3, 14.5, 3.4, 4.2):
                s.set_at((px, py), BONE[2] if px < x + 3 else BONE[1])
        elif kind == 1:  # a jar
            fill(s, STONE[2], x + 1, 12, 5, 7)
            fill(s, STONE[4], x + 1, 12, 1, 7)
            fill(s, CLOTH[2], x + 1, 11, 5, 2)
        else:           # a copper pan
            fill(s, (150, 88, 56), x, 14, 6, 5)
            fill(s, (190, 124, 80), x, 14, 6, 1)
        if k % 2:
            fill(s, (64, 80, 62), x + 1, 24, 3, 8)   # bottles
            fill(s, (104, 122, 94), x + 1, 24, 1, 8)
            fill(s, (64, 80, 62), x + 2, 21, 1, 3)
        else:
            fill(s, BONE[1], x, 27, 6, 5)              # bowls
            fill(s, BONE[3], x, 27, 6, 1)
    half = (w - 8) // 2
    for x in (4, 4 + half):
        _slab(s, OAK, x, 37, half, h - 41)
        fill(s, OAK[1], x + 4, 41, half - 8, h - 49)
        fill(s, GOLD[2], x + (half - 5 if x == 4 else 3), 47, 2, 2)


def _casement(s, w, h, f, day=False):
    """A small frosted window with the night, or a pale winter morning, behind it."""
    _slab(s, OAK, 3, 10, w - 6, 32)
    for y in range(13, 38):
        for x in range(6, w - 6):
            i = 1 if y < 24 else 2
            if _hash(x, y, 104) < 0.02 and y < 28:
                i = 4
            s.set_at((x, y), DAY[min(y - 13, 23) // 6] if day else NIGHT[i])
    for x in range(6, w - 6):                                     # frost creeping up from the sill
        top = 37 - int(6 * abs(x - w / 2 + 0.5) / (w / 2) + 3 * _hash(x, 0, 105))
        for y in range(top, 38):
            s.set_at((x, y), ICE[4] if y == top or (x + y) % 2 else ICE[3])
    fill(s, OAK[3], w // 2 - 1, 12, 2, 26)
    fill(s, OAK[3], 5, 24, w - 10, 2)
    fill(s, OUTLINE, 2, 41, w - 4, 5)
    fill(s, OAK[4], 3, 42, w - 6, 1)
    fill(s, OAK[2], 3, 43, w - 6, 2)
    for side in (0, 1):                                           # curtains
        for k in range(28 - 4):
            half = 5 - (k // 7)
            x = 3 if side == 0 else w - 3 - half
            fill(s, CLOTH[2], x, 12 + k, half, 1)
            fill(s, CLOTH[3] if side == 0 else CLOTH[1], x, 12 + k, 1, 1)
    fill(s, GOLD[1], 1, 10, w - 2, 1)


def _casement_day(s, w, h, f):
    _casement(s, w, h, f, day=True)


def _stairs(s, w, h, f):
    """Steps climbing into the dark of the upper floor."""
    fill(s, OUTLINE, 1, 2, w - 2, h - 2)
    fill(s, (10, 8, 12), 2, 3, w - 4, h - 4)
    steps = 8
    rise = (h - 10) // steps
    for k in range(steps):
        y = h - 3 - (k + 1) * rise
        x = 3 + k * 2
        ww = w - 6 - k * 2
        ramp = [OAK[max(i - k // 3, 0)] for i in range(5)]
        fill(s, ramp[4], x, y, ww, 1)
        fill(s, ramp[3], x, y + 1, ww, 2)
        fill(s, ramp[1], x, y + 3, ww, rise - 3)
        for px in range(x + 5, x + ww - 3, 17):
            _put(s, px, y + 2, ramp[1])
    for k in range(steps * rise):                                 # the banister
        x = 3 + k * 2 // rise
        y = h - 4 - k
        fill(s, OAK[3], x, y - 12 if y > 16 else 4, 2, 1)
        if k % 12 == 0 and y > 16:
            fill(s, OAK[2], x, y - 12, 2, 13)
            fill(s, OAK[4], x, y - 12, 1, 13)
    _slab(s, OAK, 1, h - 25, 6, 24)


def _casks(s, w, h, f):
    """Ale casks racked on their sides, two high."""
    r = 13
    for row in range(2):
        cy = h - 18 - row * 27
        for cx in range(16, w, 32):
            for x, y in ellipse_pixels(cx, cy, r + 1, r + 1):
                _put(s, x, y, OUTLINE)
            for x, y in ellipse_pixels(cx, cy, r, r):
                d = math.hypot(x - cx, y - cy)
                i = 3 if (x // 4) % 2 else 2
                if x > cx + 5:
                    i -= 1
                col = OAK[i]
                if (x - cx) % 5 == 0:
                    col = OAK[1]
                if d > r - 2.4:
                    col = IRON[2] if x + y < cx + cy else IRON[1]
                _put(s, x, y, col)
            fill(s, GOLD[3], cx - 1, cy + 5, 2, 2)                 # the tap
            fill(s, GOLD[1], cx - 1, cy + 7, 2, 3)
        fill(s, OUTLINE, 0, cy + r + 1, w, 4)
        fill(s, OAK[3], 0, cy + r + 1, w, 1)
        fill(s, OAK[2], 0, cy + r + 2, w, 1)


# ----------------------------------------------------------------- furniture

def _mug(s, x, y):
    fill(s, OUTLINE, x - 1, y - 1, 6, 7)
    fill(s, OAK[4], x, y, 4, 5)
    fill(s, OAK[2], x + 3, y, 1, 5)
    fill(s, BONE[3], x, y - 1, 4, 1)
    fill(s, IRON[2], x, y + 3, 4, 1)
    fill(s, OUTLINE, x + 5, y + 1, 1, 3)


def _bowl(s, x, y):
    fill(s, OUTLINE, x, y, 11, 5)
    fill(s, OUTLINE, x + 1, y - 1, 9, 7)
    fill(s, BONE[2], x + 1, y, 9, 3)
    fill(s, BONE[3], x + 1, y, 2, 2)
    fill(s, CLOTH[3], x + 3, y, 5, 2)
    fill(s, BONE[1], x + 2, y + 3, 7, 2)


def _candle(s, x, base, f):
    """A tallow candle in a pewter dish; the flame leans with the draught."""
    fill(s, OUTLINE, x - 5, base - 2, 12, 3)
    fill(s, STONE[4], x - 4, base - 2, 10, 1)
    fill(s, BONE[2], x, base - 8, 3, 7)
    fill(s, BONE[3], x, base - 8, 1, 7)
    lean = (0, 1, 0, -1)[f]
    fill(s, EMBER[2], x, base - 11, 3, 3)
    fill(s, EMBER[4], x + 1, base - 11, 1, 3)
    _put(s, x + 1 + lean, base - 13, EMBER[2])
    _put(s, x + 1, base - 12, EMBER[3])


def _table(s, w, h, f):
    """A trestle table laid with a candle, mugs and bowls."""
    top_h = h - 13
    for x in (4, w - 10):                                         # legs
        _slab(s, OAK, x, top_h + 2, 6, h - top_h - 3)
    fill(s, (18, 12, 14), 10, top_h + 4, w - 20, 5)
    fill(s, OAK[1], 10, top_h + 6, w - 20, 2)
    fill(s, OUTLINE, 0, 0, w, top_h + 5)
    _grain(s, TABLE, 1, 1, w - 2, top_h - 1, 110)
    fill(s, TABLE[4], 1, 1, w - 2, 1)
    fill(s, TABLE[2], 1, top_h, w - 2, 3)
    fill(s, TABLE[1], 1, top_h + 3, w - 2, 1)
    if w > T:
        _candle(s, w // 2 - 1, top_h // 2 + 6, f)
        _mug(s, 7, 7)
        _bowl(s, w - 18, top_h - 9)
        if w > 2 * T:
            _bowl(s, 20, top_h - 10)
            _mug(s, w - 28, 6)
    else:
        _mug(s, 13, 9)


def _bench(s, w, h, f):
    for x in (3, w - 8):
        fill(s, OUTLINE, x, 21, 6, 9)
        fill(s, OAK[2], x + 1, 21, 4, 8)
    fill(s, OUTLINE, 0, 13, w, 11)
    _grain(s, TABLE, 1, 14, w - 2, 7, 111)
    fill(s, TABLE[1], 1, 21, w - 2, 2)


def _bar(s, w, h, f):
    """The inn's long counter, with mugs drying along it."""
    fill(s, OUTLINE, 0, 0, w, h - 1)
    _grain(s, TABLE, 0, 1, w, 13, 112)
    fill(s, TABLE[4], 0, 1, w, 1)
    fill(s, TABLE[3], 0, 14, w, 2)
    fill(s, OUTLINE, 0, 16, w, 1)
    for x in range(0, w, 16):
        _slab(s, OAK, x, 17, 16, h - 20)
        fill(s, OAK[1], x + 4, 21, 8, h - 28)
        fill(s, OAK[3], x + 4, h - 8, 8, 1)
    fill(s, OAK[0], 0, h - 3, w, 2)
    for x in range(8, w - 8, 25):
        _mug(s, x, 4 + int(_hash(x, 0, 113) * 3))
    _candle(s, w // 2 - 6, 14, f)
    if w > 2 * T:
        fill(s, BONE[2], w // 2 + 4, 6, 9, 4)                      # a folded cloth
        fill(s, BONE[1], w // 2 + 4, 9, 9, 2)


def _anvil(s, w, h, f):
    cx = 16
    for x, y in ellipse_pixels(cx + 2, h - 5, 13, 4):
        _put(s, x, y, FLAG[0])
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    fill(o, OAK[2], 7, h - 17, 18, 13)                             # the stump
    fill(o, OAK[3], 7, h - 17, 5, 13)
    fill(o, OAK[1], 20, h - 17, 5, 13)
    for x in (10, 14, 18):
        fill(o, OAK[1], x, h - 15, 1, 10)
    fill(o, IRON[2], 7, h - 9, 18, 1)
    y = h - 32                                                    # the anvil itself
    steel = [(34, 35, 46), (58, 60, 74), (88, 92, 108), (132, 138, 152), (188, 194, 202)]
    for k in range(7):
        fill(o, steel[2] if k < 5 else steel[1], 8, y + k, 19 - k // 3, 1)
        horn = 7 - k
        fill(o, steel[2] if k < 3 else steel[1], 8 - horn, y + k, horn, 1)
    fill(o, steel[4], 3, y, 23, 1)
    fill(o, steel[3], 4, y + 1, 21, 1)
    for k in range(5):
        half = (6, 5, 5, 6, 8)[k]
        fill(o, steel[1], cx - half, y + 7 + k, half * 2, 1)
        fill(o, steel[2], cx - half, y + 7 + k, 3, 1)
    fill(o, steel[2], 7, y + 12, 18, 3)
    fill(o, steel[0], 7, y + 14, 18, 1)
    fill(o, EMBER[3], 13, y - 2, 12, 2)                            # a bar of hot iron on its face
    fill(o, EMBER[4], 15, y - 2, 6, 1)
    fill(o, EMBER[1], 24, y - 2, 3, 2)
    s.blit(outline(o), (0, 0))


def _barrel_body(s, w, h, water):
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    top = h - 34
    for y in range(top, h - 3):
        v = (y - top) / (h - 3 - top)
        half = 10 + int(2.6 * math.sin(v * math.pi))
        for x in range(16 - half, 16 + half):
            t = (x - 16 + half) / (2 * half)
            i = 3 if t < 0.25 else 2 if t < 0.65 else 1
            if (x - 16) % 5 == 0:
                i = max(i - 1, 0)
            col = OAK[i]
            if y - top in (8, 9, 23, 24):
                col = IRON[2] if t < 0.5 else IRON[1]
            o.set_at((x, y), col)
    for x, y in ellipse_pixels(15.5, top + 1, 10, 3.4):
        col = OAK[4] if x < 14 else OAK[3]
        if ((x - 15.5) / 8) ** 2 + ((y - top - 1) / 2.2) ** 2 < 1:
            col = (SEA[4] if (x + y) % 5 else SEA[6]) if water else OAK[2]
        o.set_at((x, y), col)
    s.blit(outline(o), (0, 0))


def _barrel(s, w, h, f):
    _barrel_body(s, w, h, False)


def _quench(s, w, h, f):
    _barrel_body(s, w, h, True)


def _crate(s, w, h, f):
    """A box of split firewood."""
    for k in range(9):
        cx = 7 + (k % 5) * 4.5
        cy = 8 + (k // 5) * 4
        for x, y in ellipse_pixels(cx, cy, 2.6, 2.6):
            _put(s, x, y, TABLE[4] if x + y < cx + cy else TABLE[2])
    _slab(s, OAK, 3, 13, w - 6, h - 16)
    for y in (18, 24):
        fill(s, OAK[1], 4, y, w - 8, 1)
        fill(s, OAK[3], 4, y + 1, w - 8, 1)
    for x in (6, w - 8):
        fill(s, IRON[2], x, 15, 1, 1)
        fill(s, IRON[2], x, 27, 1, 1)


def _coal(s, w, h, f):
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    r = rnd("coal")
    for _ in range(46):
        a, d = r.random() * math.tau, r.random() ** 0.6
        x, y = 16 + math.cos(a) * d * 11, 21 + math.sin(a) * d * 6 - (1 - d) * 7
        rr = r.uniform(1.6, 3)
        for px, py in ellipse_pixels(x, y, rr, rr * 0.8):
            lit = (px - x) + (py - y)
            _put(o, px, py, COAL[3] if lit < -1.6 else COAL[2] if lit < 0 else COAL[1] if lit < 1.6 else COAL[0])
    s.blit(outline(o), (0, 0))


def _rug(s, w, h, f):
    """A woven rug, red gone to rust, with a tallow-coloured border."""
    for y in range(3, h - 3):
        for x in range(4, w - 4):
            edge = min(x - 4, w - 5 - x, y - 3, h - 4 - y)
            col = CLOTH[2]
            if edge < 2:
                col = CLOTH[1]
            elif edge == 3 or edge == 4:
                col = BONE[0] if (x + y) % 4 < 2 else BONE[1]
            elif edge > 6:
                u, v = (x - w // 2) % 24 - 12, (y - h // 2) % 24 - 12
                d = abs(u) + abs(v)
                col = CLOTH[3] if d in (10, 11) else BONE[0] if d < 3 else CLOTH[1] if d == 7 else CLOTH[2]
            if (x * 3 + y) % 5 == 0:
                col = tuple(max(0, v - 8) for v in col)
            s.set_at((x, y), col)
    for y in range(4, h - 4, 2):                                  # fringes
        fill(s, BONE[1], 2, y, 2, 1)
        fill(s, BONE[0], w - 4, y, 2, 1)
    fill(s, (30, 20, 20), 4, h - 3, w - 8, 1)


def _mat(s, c):
    """The way out: a straw mat in the doorway, or bare rock where a cave opens."""
    _floor(s, c)
    if _find(c, FLOORS) == "cave_floor":
        for y in range(T):                                        # moonlit snow blown into the passage
            for x in range(T):
                if _hash((c.x * T + x) // 2, y, 120) < (y - 8) / 30:
                    s.set_at((x, y), SNOW[2] if (x + y) % 2 else SNOW[1])
        return
    fill(s, OUTLINE, 3, 7, 26, 19)
    for y in range(8, 25):
        for x in range(4, 28):
            col = GRASS[3] if ((x // 3) + (y // 3)) % 2 else GRASS[2]
            if x in (4, 27) or y in (8, 24):
                col = GRASS[1]
            s.set_at((x, y), col)
    for x in range(4, 28, 2):
        fill(s, GRASS[1], x, 25, 1, 2)
    for x, y in ((9, 13), (10, 14), (19, 18), (20, 18)):          # snow off somebody's boots
        fill(s, SNOW[4], x, y, 2, 1)


# ---------------------------------------------------------------------- cave

def _sea_window(s, w, h, f):
    """The cave's mouth on the sea: stars, a low moon and its road on the water."""
    cx = w / 2 - 0.5
    horizon = h - 24
    moon = (int(w * 0.66), 17)
    for y in range(h):
        for x in range(w):
            edge = 7 * _hash(x // 4, 0, 130) + 3 * math.sin(x * 0.3)
            u = abs(x - cx) / (w / 2)
            roof = 4 + edge * 0.5 + 26 * u ** 5
            wall = 2 + 4 * _hash(0, y // 5, 131) + 2 * math.sin(y * 0.4)
            if y < roof or x < wall or x > w - 1 - wall:
                if y > roof - 2 or x > wall - 2 or x < w + 1 - wall:
                    if (0 <= y - roof + 2 < 2) or (0 <= x - wall + 2 < 2) or (0 <= w + 1 - wall - x < 2):
                        s.set_at((x, y), CAVE[0])
                continue
            if y < horizon:
                i = 0 if y < 14 else 1 if y < 30 else 2
                if y in (13, 29) and (x + y) % 2:
                    i += 1
                col = NIGHT[i]
                star = _hash(x, y, 132)
                if star < 0.012:
                    col = NIGHT[4] if star < 0.004 or (x + f) % 4 else NIGHT[3]
                d = math.hypot(x - moon[0], y - moon[1])
                if d < 5.5:
                    col = (222, 226, 226) if d < 4.6 else (168, 178, 192)
                    if math.hypot(x - moon[0] - 2, y - moon[1] + 1) < 1.6:
                        col = (190, 196, 204)
                elif d < 9 and (x + y) % 2:
                    col = NIGHT[3]
            else:
                depth = y - horizon
                col = SEA[2] if depth < 6 else SEA[3]
                if (y + (x + f * 2) // 9) % 5 == 0:
                    col = SEA[4]
                road = 2 + depth * 0.5
                if abs(x - moon[0]) < road and _hash(x // 3, y + f * 7, 133) < 0.55:
                    col = (150, 164, 180) if depth % 3 else (206, 212, 216)
                if depth == 0:
                    col = SEA[5]
            s.set_at((x, y), col)
    for x0, top, ww in ((int(w * 0.2), horizon - 12, 9), (int(w * 0.36), horizon - 5, 6)):
        for y in range(top, horizon + 5):                         # rocks like sharks' teeth
            half = max(1, (y - top) * ww // (horizon + 5 - top) // 2 + 1)
            for x in range(x0 - half, x0 + half + 1):
                _put(s, x, y, CAVE[3] if x > x0 + half - 2 else CAVE[0])
        fill(s, SEA[6] if f % 2 else SEA[5], x0 - ww // 2 - 1, horizon + 5, ww + 3, 1)


def _tide_pool(s, c):
    """Still water let in by the tide, joined to the sea where it meets the opening."""
    _cave_floor(s, c)
    wx0, wy0 = c.x * T, c.y * T
    wet = ("tide_pool", "sea_window")
    m = tiles._bank_mask(c, wet, base=5)
    for y in range(T):
        for x in range(T):
            wx, wy = wx0 + x, wy0 + y
            if m[y][x]:
                near = any(0 <= x + a < T and 0 <= y + b < T and not m[y + b][x + a]
                           for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                if near:
                    s.set_at((x, y), CAVE[4] if y < 16 else CAVE[5])
                continue
            shore = any(0 <= x - k < T and m[y][x - k] or 0 <= y - k < T and m[y - k][x] for k in (1, 2, 3))
            i = 1 if shore else 3
            swell = math.sin(K * (4 * wx + 6 * wy) + c.frame * math.pi / 2)
            if not shore and swell > 0.86:
                i = 4
            col = SEA[i]
            if not shore and _hash(wx // 4, wy + c.frame * 3, 135) < 0.02:
                col = (150, 164, 180)
            s.set_at((x, y), col)
    r = rnd("pool", c.x, c.y)
    if r.random() < 0.5:                                          # a sea star on the bottom
        x, y = r.randrange(9, 22), r.randrange(10, 20)
        if not m[y][x]:
            for a, b in ((0, 0), (0, -1), (0, -2), (1, 0), (2, 0), (-1, 0), (-2, 0), (1, 1), (2, 2), (-1, 1), (-2, 2)):
                _put(s, x + a, y + b, (128, 66, 56))


def _ledge(s, w, h, f):
    """A shelf of rock worn smooth by the sea, low enough to sit on."""
    for y in range(2, h):
        for x in range(w):
            cut = 3 if x < 3 or x > w - 4 else 0
            if y < 2 + cut + int(2 * _hash(x // 5, 0, 136)):
                continue
            if y < h - 9:
                i = 4 if _hash(x // 4, y // 2, 137) > 0.25 else 3
                if y < 5 + cut:
                    i = 5
            else:
                i = 2 if (x + int(3 * _hash(y, 0, 138))) % 9 else 1
                if y > h - 3:
                    i = 0
            s.set_at((x, y), CAVE[i])


def _stalagmite(s, w, h, f):
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    for cx, top, half in ((12, 5, 7), (22, h - 26, 6)):
        for y in range(top, h - 4):
            v = (y - top) / (h - 4 - top)
            hw = max(1, half * v ** 0.7)
            for x in range(int(cx - hw), int(cx + hw) + 1):
                t = (x - cx) / (hw + 0.5)
                i = 4 if t < -0.4 else 3 if t < 0.2 else 2 if t < 0.65 else 1
                if (y + x // 2) % 6 == 0:
                    i = max(i - 1, 0)
                _put(o, x, y, CAVE[i])
    s.blit(outline(o, CAVE[0]), (0, 0))


# ------------------------------------------------------------------ outdoors

def _crag(s, w, h, f):
    """A shoulder of black volcanic rock; its middle opens into the sea cave."""
    cx = w / 2 - 0.5
    for x in range(w):                                            # its shadow on the snow
        for y in range(h - 9, h):
            if x > w - 16 and x - (w - 16) < (y - h + 12) and (x + y) % 2:
                s.set_at((x, y), SNOW[1])
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    # Jagged and lopsided: it climbs out of the trees on the left and breaks down toward the shore.
    line = [(0, 30), (0.08, 20), (0.15, 24), (0.27, 5), (0.33, 12), (0.42, 3), (0.52, 17), (0.6, 14), (0.68, 34),
            (0.78, 38), (0.86, 62), (0.93, 66), (1, 86)]
    peak = []
    for x in range(w):
        u = x / (w - 1)
        (xa, ya), (xb, yb) = next(p for p in itertools.pairwise(line) if p[0][0] <= u <= p[1][0])
        peak.append((ya + (yb - ya) * (u - xa) / (xb - xa)) * h / 90 + 2 * _hash(x // 3, 0, 140))
    r = rnd("crag", w, h)
    faces = [(r.uniform(0, w), r.uniform(0, h), r.random()) for _ in range(w * h // 420)]
    for x in range(1, w - 1):
        for y in range(int(peak[x]), h - 2 - int(3 * _hash(x // 5, 3, 140))):
            # Broken faces: the nearest of the scattered points owns this pixel (tall ones, like basalt).
            (d1, tone), (d2, _) = sorted(((x - fx) ** 2 * 2.4 + (y - fy) ** 2 * 0.6, k) for fx, fy, k in faces)[:2]
            lit = 0.7 - x / w * 0.35 - (y / h) * 0.3 + (tone - 0.5) * 0.85
            i = 4 if lit > 0.72 else 3 if lit > 0.45 else 2 if lit > 0.12 else 1
            if d2 - d1 < 16:
                i = max(i - 1, 0)
            col = ROCK[i]
            d = y - peak[x]
            deep = 4 + 5 * _hash(x // 4, 1, 142)
            if d < deep:                                          # snow on its shoulders
                col = SNOW[5] if d < 2 and x < w * 0.45 else SNOW[4] if d < deep - 2 else SNOW[2]
            elif tone > 0.72 and d2 - d1 < 40 and _hash(x // 2, y // 2, 146) < 0.5:
                col = SNOW[3]                                     # and caught in its cracks
            o.set_at((x, y), col)
    for y in range(h - 44, h - 1):                                # the opening
        v = y - (h - 44)
        half = min(12, 2 + v * 0.62) + 2.5 * _hash(y // 4, 0, 143)
        for x in range(int(cx - half) - 2, int(cx + half) + 3):
            edge = abs(x - cx) - half
            col = (5, 6, 12) if edge < -1.5 else ROCK[0]
            if edge >= 0:
                col = ROCK[4] if x < cx else ROCK[1]
            elif v > 34 and (x + y) % 2 and edge < -3:
                col = ICE[1]
            o.set_at((x, y), col)
    for x in range(int(cx) - 7, int(cx) + 9, 3):                  # ice hanging from its lip
        fill(o, ICE[5], x, h - 42 + abs(x - int(cx)), 1, 5 + int(6 * _hash(x, 0, 144)))
    s.blit(outline(o, tiles.PINE_LINE), (0, 0))


def _snow_base(s, c):
    tiles._ground(s, c)


def _clock(s, w, h, f):
    """The town clock on its post, with snow on its little roof."""
    cx = 16
    for x, y in ellipse_pixels(cx + 4, h - 4, 11, 3):
        _put(s, x, y, SNOW[1])
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    fill(o, LOG[2], cx - 3, 26, 6, h - 30)
    fill(o, LOG[4], cx - 3, 26, 1, h - 30)
    fill(o, LOG[1], cx + 2, 26, 1, h - 30)
    fill(o, STONE[2], cx - 7, h - 9, 14, 5)
    fill(o, STONE[3], cx - 7, h - 9, 14, 1)
    fill(o, LOG[2], cx - 11, 8, 22, 21)
    fill(o, LOG[3], cx - 11, 8, 22, 1)
    fill(o, LOG[1], cx + 9, 8, 2, 21)
    for x, y in ellipse_pixels(cx - 0.5, 18.5, 8.6, 8.6):
        d = math.hypot(x - cx + 0.5, y - 18.5)
        o.set_at((x, y), GOLD[2] if d > 7.4 else GLOW[3] if d < 5 else GLOW[2])
    for a in range(12):
        t = a * math.tau / 12
        _put(o, round(cx - 0.5 + 6 * math.sin(t)), round(18.5 - 6 * math.cos(t)), LOG[0])
    for k in range(5):                                            # past six
        _put(o, cx, 19 + k, OUTLINE)
        _put(o, cx + k // 2, 18 - k, OUTLINE)
    for k in range(7):
        half = 14 - k * 2
        fill(o, SNOW[4] if k > 1 else SNOW[3], cx - half, 7 - k, half * 2, 1)
        fill(o, SNOW[5], cx - half, 7 - k, half, 1)
    fill(o, LOG[1], cx - 13, 8, 26, 1)
    s.blit(outline(o), (0, 0))


def _stained_glass(s, w, h, f):
    """A tall pointed window, blue and red, with a golden cross in it."""
    cx = w / 2 - 0.5
    for y in range(4, h - 8):
        for x in range(4, w - 4):
            d = abs(x - cx)
            arch = 11 if y > 18 else 11 * math.sqrt(max(0.0, 1 - ((18 - y) / 14) ** 2))
            if d > arch:
                continue
            if d > arch - 2.4 or y > h - 11 or (y < 18 and d > arch - 3):
                col = STONE[4] if x < cx else STONE[2]
            else:
                k = (x // 4 + y // 5) % 3
                col = ((44, 62, 112), (66, 92, 146), (96, 42, 58))[k]
                if d < 1.6 and 14 < y < h - 16 or abs(y - 25) < 1.6 and d < 6.5:
                    col = GOLD[-1 if x < cx else -2]
                elif x % 4 == 0 or y % 5 == 0:
                    col = (20, 20, 30)
            s.set_at((x, y), col)
    fill(s, OUTLINE, 2, h - 8, w - 4, 4)
    fill(s, STONE[4], 3, h - 8, w - 6, 1)


def _crucifix(s, w, h, f):
    """The Savior on the cross, arms outstretched, carved in pale wood."""
    cx = w // 2
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    fill(o, OAK[3], cx - 3, 1, 7, h - 4)
    fill(o, OAK[4], cx - 3, 1, 1, h - 4)
    fill(o, OAK[1], cx + 3, 1, 1, h - 4)
    fill(o, OAK[3], cx - 30, 13, 61, 6)
    fill(o, OAK[4], cx - 30, 13, 61, 1)
    fill(o, OAK[1], cx - 30, 18, 61, 1)
    for m in (-1, 1):                                              # the arms
        for k in range(22):
            y = 17 - round(k * 0.16)
            fill(o, BONE[2] if m < 0 else BONE[1], cx + m * (4 + k), y - 1, 1, 3 if k < 20 else 2)
            _put(o, cx + m * (4 + k), y - 1, BONE[3])
    for y in range(16, 53):                                        # the body, narrowing to the feet
        half = 5 if y < 21 else 4 if y < 32 else 5 if y < 38 else max(1.6, 4 - (y - 38) * 0.17)
        for x in range(int(cx - half), int(cx + half) + 1):
            col = BONE[3] if x < cx - 1 else BONE[2] if x < cx + 2 else BONE[1]
            if 31 <= y < 38:
                col = (206, 200, 190) if (x + y // 2) % 3 else (156, 150, 146)
            o.set_at((x, y), col)
    for y in (23, 26, 29):
        fill(o, BONE[1], cx - 2, y, 4, 1)
    fill(o, BONE[0], cx, 39, 1, 13)
    for x, y in ellipse_pixels(cx - 1, 11, 3.6, 4.4):              # the head, bowed
        o.set_at((x, y), BONE[2] if y > 9 else (92, 66, 50))
    fill(o, (92, 66, 50), cx - 4, 9, 1, 7)
    fill(o, (64, 48, 38), cx - 4, 8, 8, 1)
    s.blit(outline(o), (0, 0))


def _altar(s, w, h, f):
    """A stone table under white linen, with two candles and an open book."""
    _slab(s, STONE, 3, 13, w - 6, h - 15)
    for x in range(2, w - 2):
        drop = 21 + (2 if x % 9 < 5 else 0)
        for y in range(10, drop):
            s.set_at((x, y), (222, 218, 210) if y < 15 else (176, 172, 172) if x % 9 < 7 else (140, 138, 146))
    fill(s, GOLD[3], 2, 19, w - 4, 1)
    fill(s, (232, 226, 206), w // 2 - 8, 8, 16, 6)
    fill(s, (150, 140, 124), w // 2, 8, 1, 6)
    fill(s, CLOTH[2], w // 2 + 3, 13, 2, 5)
    _candle(s, 11, 12, f)
    _candle(s, w - 13, 12, f)


def _candelabra(s, w, h, f):
    """A tall iron stand of candles."""
    fill(s, IRON[1], 15, 14, 2, h - 18)
    fill(s, IRON[2], 15, 14, 1, h - 18)
    fill(s, OUTLINE, 10, h - 5, 12, 2)
    fill(s, IRON[1], 7, 16, 18, 2)
    for x in (7, 15, 23):
        fill(s, IRON[1], x, 13, 2, 4)
        _candle(s, x, 13 if x != 15 else 9, f)


def _pew(s, w, h, f):
    """Seen from behind: the high back hides the legs of whoever sits beyond it."""
    fill(s, OUTLINE, 0, 4, w, h - 8)
    _grain(s, OAK, 1, 6, w - 2, h - 13, 160)
    fill(s, OAK[4], 0, 4, w, 2)
    fill(s, OAK[3], 0, 6, w, 1)
    for x in range(0, w, 32):
        fill(s, OAK[1], x + 14, 9, 4, h - 18)
    for x in (0, w - 5):
        _slab(s, OAK, x, 2, 5, h - 3)


def _bed(s, w, h, f):
    """A narrow bed under a patched quilt."""
    _slab(s, OAK, 2, 0, w - 4, 12)
    fill(s, OUTLINE, 3, 10, w - 6, h - 14)
    fill(s, (196, 190, 180), 4, 10, w - 8, 13)
    fill(s, (222, 216, 204), 7, 12, w - 14, 8)
    for y in range(22, h - 8):
        for x in range(4, w - 4):
            k = (x // 6 + y // 7) % 3
            col = ((56, 66, 92), (84, 60, 62), (74, 80, 92))[k]
            if y < 25:
                col = (150, 146, 144)
            elif x % 6 == 0 or y % 7 == 0:
                col = (42, 44, 62)
            s.set_at((x, y), col)
    _slab(s, OAK, 2, h - 9, w - 4, 8)


CRAG = {"crag", "cave_mouth"}
tiles.MAKERS.update(FLOOR_MAKERS)
tiles.MAKERS.update({name: _wall for name in WALLS})
tiles.MAKERS.update({
    "void": _void, "mat": _mat, "tide_pool": _tide_pool,
    "hearth": _picture(_hearth, _wall), "forge_fire": _picture(_forge_fire, _wall),
    "weapon_rack": _picture(_weapon_rack, _wall), "tools": _picture(_tools, _wall),
    "shelf": _picture(_shelf, _wall), "casement": _picture(_casement, _wall),
    "casement_day": _picture(_casement_day, _wall),
    "stairs": _picture(_stairs, _wall), "casks": _picture(_casks, _wall),
    "sea_window": _picture(_sea_window, _wall),
    "table": _picture(_table, _floor, over=10), "bench": _picture(_bench, _floor),
    "bar": _picture(_bar, _floor, over=8), "anvil": _picture(_anvil, _floor, over=8),
    "barrel": _picture(_barrel, _floor, over=8), "quench": _picture(_quench, _floor, over=8),
    "stained_glass": _picture(_stained_glass, _wall), "crucifix": _picture(_crucifix, _wall),
    "altar": _picture(_altar, _floor), "candelabra": _picture(_candelabra, _floor, over=12),
    "pew": _picture(_pew, _floor, over=12), "bed": _picture(_bed, _floor),
    "crate": _picture(_crate, _floor), "coal": _picture(_coal, _floor), "rug": _picture(_rug, _floor),
    "ledge": _picture(_ledge, _floor), "stalagmite": _picture(_stalagmite, _floor, over=16),
    "crag": _picture(_crag, _snow_base, over=26, names=CRAG),
    "cave_mouth": _picture(_crag, _snow_base, over=26, names=CRAG),
    "clock": _picture(_clock, _snow_base, over=26),
})
tiles.WHOLE_MAP |= tiles.MAKERS.keys() - tiles.OUTDOORS
tiles.ANIMATED |= ANIMATED


# --------------------------------------------------------------------- light

WARM = (205, 122, 52)
COOL = (120, 156, 214)
DAYLIGHT = (150, 158, 164)
# What gives light: (colour, radius in pixels). A block of the same tile is one light.
LIGHTS = {
    "hearth": (WARM, 250), "forge_fire": (WARM, 290), "table": (WARM, 96), "bar": (WARM, 110), "door": (WARM, 70),
    "altar": (WARM, 170), "candelabra": (WARM, 130), "stained_glass": (COOL, 80),
    "sea_window": (COOL, 300), "casement": (COOL, 60), "casement_day": (DAYLIGHT, 150),
    "clock": (WARM, 54), "chapel_door": (WARM, 40),
}
# A pool lights the cave all along its length, not from its middle: (colour, radius) from every third tile.
POOLS = {"lava": (WARM, 78), "melt": (COOL, 62)}
_glows = {}


def _glow(color, radius):
    """A pool of light in dithered steps, brightest in the middle."""
    key = (color, radius)
    if key not in _glows:
        size = radius * 2
        check = pygame.Surface((size, size))
        cell = pygame.Surface((2, 2))
        for x, y in ((0, 0), (1, 1)):
            cell.set_at((x, y), (255, 255, 255))
        for y in range(0, size, 2):
            for x in range(0, size, 2):
                check.blit(cell, (x, y))
        steps, layers = 9, []
        for half in (0, 0.5):
            g = pygame.Surface((size, size))
            for n in range(steps):
                t = (n + half + 0.5) / steps
                rect = pygame.Rect(0, 0, round(size * (1 - t)), round(size * (1 - t) * 0.82))
                rect.center = (radius, radius)
                pygame.draw.ellipse(g, tuple(round(v * t ** 0.95) for v in color), rect)
            layers.append(g)
        layers[0].blit(check, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        check.scroll(1, 0)
        fill(check, (0, 0, 0), 0, 0, 1, size)
        layers[1].blit(check, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        layers[0].blit(layers[1], (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        _glows[key] = layers[0]
    return _glows[key]


def light(grid, ambient):
    """One surface per animation frame to multiply over a scene. Fires flicker; the moon doesn't."""
    size = (len(grid[0]) * T, len(grid) * T)
    sources = []
    for y, row in enumerate(grid):
        for x, name in enumerate(row):
            c = tiles.Ctx(grid, x, y)
            if name == "wall" and tiles._has_window(c):
                sources.append((WARM, 58, x * T + 16, y * T + 16))
            elif name in POOLS and (x + 2 * y) % 5 == 0:
                sources.append((*POOLS[name], x * T + 16, y * T + 16))
            elif name in LIGHTS:
                i, j, w, h = _region(c)
                if (i, j) == (0, 0):
                    color, radius = LIGHTS[name]
                    if name == "table" and w == 1:
                        continue  # no candle on a small table
                    sources.append((color, radius, x * T + w * T // 2, (y + h) * T - (6 if h > 1 else 18)))
    frames = []
    for f in range(tiles.WATER_FRAMES):
        s = pygame.Surface(size)
        s.fill(ambient)
        for color, radius, x, y in sources:
            r = radius + (0, 4, 1, -3)[f] if color == WARM else radius
            s.blit(_glow(color, r), (x - r, y - r), special_flags=pygame.BLEND_RGB_ADD)
        frames.append(s)
    return frames
