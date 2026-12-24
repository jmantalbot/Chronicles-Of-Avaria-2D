"""Tiles for the great cities: Liva and its palace, Koraq, and the pirate city of Atalanata.

These join the others in `tiles.MAKERS`, drawn the same way (see tiles.py and interiors.py).
"""
import math

import pygame

from game.engine import interiors, plains, tiles
from game.engine.city import _nothing
from game.engine.interiors import CLOTH, COOL, DAY, OAK, WARM, _floor, _floor_shadow, _picture, _slab, _wall
from game.engine.pixel import OUTLINE, ellipse_pixels, fill, outline, rnd
from game.engine.plains import GRASS, LEAF
from game.engine.tiles import BARK, GLASS, GLOW, GOLD, IRON, STONE, T, _hash, _put

MARBLE = [(72, 72, 88), (112, 112, 124), (148, 146, 152), (178, 174, 172), (204, 200, 192), (226, 222, 210)]
MIST = [(120, 134, 150), (138, 150, 162), (156, 166, 174), (176, 184, 188)]
SAND = [(76, 66, 62), (104, 92, 80), (128, 114, 96), (148, 134, 110), (168, 154, 126)]
ROSE = [(62, 18, 32), (112, 30, 46), (162, 52, 66), (204, 104, 108)]
VERDIGRIS = [(24, 44, 42), (42, 74, 66), (66, 106, 90), (98, 138, 116), (140, 170, 144)]
PLANK = [(34, 28, 30), (56, 46, 44), (78, 64, 56), (98, 82, 68), (120, 102, 82)]
# (wall, roof, how the wall is built)
STYLES = {
    "liva": ([(84, 76, 80), (128, 116, 108), (164, 150, 132), (190, 176, 152), (210, 198, 174)],
             [(56, 24, 26), (92, 40, 34), (124, 58, 44), (150, 78, 56), (176, 106, 76)], "plaster"),
    "koraq": ([(36, 38, 50), (58, 62, 76), (82, 86, 100), (106, 110, 120), (132, 134, 140)], VERDIGRIS, "stone"),
    "shack": (PLANK, [(26, 24, 30), (42, 38, 42), (58, 52, 54), (76, 68, 66), (96, 86, 80)], "boards"),
}
# Liva stands where four coloured rivers meet.
CANALS = {
    "canal_clear": [(30, 58, 74), (44, 80, 94), (62, 104, 114), (96, 142, 146), (164, 196, 190)],
    "canal_grey": [(44, 48, 58), (62, 66, 76), (82, 86, 94), (112, 116, 122), (164, 166, 166)],
    "canal_black": [(10, 10, 18), (18, 20, 30), (28, 30, 42), (48, 52, 66), (96, 100, 114)],
    "canal_red": [(56, 18, 26), (84, 28, 34), (112, 42, 44), (150, 70, 64), (198, 130, 110)],
}


# ------------------------------------------------------------------ ground

def marble(s, c):
    """Polished squares, light and grey, that hold a little of whatever stands on them."""
    for y in range(T):
        for x in range(T):
            wx, wy = c.x * T + x, c.y * T + y
            light = (wx // 32 + wy // 32) % 2
            vein = math.sin(wx * 0.11 + 2.2 * math.sin(wy * 0.07 + wx * 0.03)) > 0.97
            i = (3 if light else 2) - vein
            if x == 0 or y == 0:
                i = 1
            elif x == 1 or y == 1:
                i += 1
            s.set_at((x, y), MARBLE[i])
    _floor_shadow(s, c)


def sand(s, c):
    for y in range(T):
        for x in range(T):
            wx, wy = c.x * T + x, c.y * T + y
            ripple = math.sin(wy * 0.42 + 1.8 * math.sin(wx * 0.05)) + 1.2 * (_hash(wx // 2, wy, 500) - 0.5)
            s.set_at((x, y), SAND[3 if ripple > 0.9 else 1 if ripple < -1.2 else 2])
    _floor_shadow(s, c)


def _canal(name):
    ramp = CANALS[name]

    def maker(s, c):
        for y in range(T):
            for x in range(T):
                wx, wy = c.x * T + x, c.y * T + y
                v = math.sin(wx * 0.09 + 1.6 * math.sin(wy * 0.11) + c.frame * math.pi / 2) + math.sin(wy * 0.31)
                s.set_at((x, y), ramp[3 if v > 1.55 else 2 if v > 0.4 else 1 if v > -1 else 0])
                if v > 1.8 and _hash(wx // 5, wy, 501) > 0.5:
                    s.set_at((x, y), ramp[4])
        banks = [d for d in ((0, -1), (0, 1), (-1, 0), (1, 0)) if c.n(*d) not in (*CANALS, "canal_bridge", None)]
        for dx, dy in banks:  # a kerb of cut stone
            wide = 11 if dy < 0 else 4
            for n in range(T):
                for k in range(wide):
                    x, y = (n, k if dy < 0 else T - 1 - k) if dy else (k if dx < 0 else T - 1 - k, n)
                    joint = (n + (k // 5) * 7) % 15 == 0
                    s.set_at((x, y), MARBLE[0 if joint or k == wide - 1 else 3 if k < 2 else 1 if dy < 0 else 2])
    return maker


def canal_bridge(s, c):
    """A humped bridge of pale stone, with parapets where the water is."""
    wet = {d: c.n(*d) in CANALS for d in ((0, -1), (0, 1), (-1, 0), (1, 0))}
    across = c.n(-1, 0) not in CANALS and c.n(1, 0) not in CANALS  # walked from left to right
    for y in range(T):
        for x in range(T):
            wx, wy = c.x * T + x, c.y * T + y
            a, b = (wx, wy) if across else (wy, wx)
            i = 1 if a % 8 == 0 else 4 if a % 8 == 1 else 3 if _hash(a // 8, b // 13, 502) > 0.4 else 2
            s.set_at((x, y), MARBLE[i])
    for (dx, dy), here in wet.items():
        if here:
            rect = (0, 0 if dy < 0 else T - 7, T, 7) if dy else (0 if dx < 0 else T - 7, 0, 7, T)
            fill(s, OUTLINE, *rect)
            fill(s, MARBLE[4], rect[0], rect[1], rect[2] - (not dy), rect[3] - (not dx))
            fill(s, MARBLE[2], rect[0] + (0 if dy else 3), rect[1] + (3 if dy else 0), rect[2] - 1,
                 rect[3] - 1 - (3 if dy else 0))


def roses(s, c):
    """Roses twice the size of any that grow in the north."""
    plains.grass(s, c)
    r = rnd("roses", c.x % 5, c.y % 5)
    for _ in range(7):
        x, y = r.randrange(2, 28), r.randrange(4, 28)
        for lx, ly in ((-3, 2), (3, 3), (0, 4), (-1, 5)):
            fill(s, LEAF[r.choice((2, 3, 4))], x + lx, y + ly, 3, 2)
        pale = r.random() < 0.25
        ramp = [ROSE[1], (170, 150, 140), (206, 190, 176), (232, 222, 208)] if pale else ROSE
        for px, py in ellipse_pixels(x + 1, y + 1, 3, 3):
            _put(s, px, py, ramp[2 if px + py < x + y + 2 else 1])
        _put(s, x, y, ramp[3])
        _put(s, x + 1, y + 1, ramp[0])


def hedge(s, c):
    """A clipped hedge, taller than it is deep."""
    top = c.n(0, -1) != "hedge"
    for y in range(T):
        for x in range(T):
            wx, wy = c.x * T + x, c.y * T + y
            face = c.n(0, 1) != "hedge" and y > 14
            i = (1 if face else 3) + (_hash(wx // 2, wy // 2, 503) > 0.7) - (_hash(wx // 3, wy // 2, 504) > 0.75)
            s.set_at((x, y), LEAF[max(0, min(5, i))])
        if top and y < 2:
            fill(s, LEAF[5], 0, y, T, 1)
    if c.n(0, 1) != "hedge":
        fill(s, OUTLINE, 0, T - 2, T, 2)


def alley(s, c):
    """The ground between two houses, seen from their roofs at night."""
    for y in range(T):
        for x in range(T):
            wx, wy = c.x * T + x, c.y * T + y
            s.set_at((x, y), (30, 28, 36) if _hash(wx // 3, wy // 2, 508) > 0.8 else (22, 20, 30))
    for side in (-1, 1):  # the plank walls going down
        if c.n(side, 0) not in ("alley", "campfire", None):
            for x in range(7):
                fill(s, PLANK[0 if x % 5 == 4 else 1], x if side < 0 else T - 1 - x, 0, 1, T)


def _falls(s, w, h, f):
    """A whole river going over the edge, and the mist it throws up."""
    ramp = CANALS["canal_clear"]
    for x in range(w):
        lane = _hash(x // 3, 0, 505)
        for y in range(h):
            v = math.sin((y * (0.06 + 0.02 * lane) - f * math.pi / 2) + lane * 9 + x * 0.05)
            i = 4 if v > 0.72 else 3 if v > 0 else 2 if lane > 0.2 else 1
            s.set_at((x, y), ramp[i])
            if y > h - 60 and _hash(x // 4, (y + f * 5) // 4, 506) > (h - y) / 60:
                s.set_at((x, y), (206, 214, 214) if (x + y) % 2 else (176, 190, 194))
    for n in range(max(1, w // 90)):  # rocks the water breaks on
        x = int(w * (0.2 + 0.6 * _hash(n, w, 507)))
        for px, py in ellipse_pixels(x, h * 0.45 + 20 * n, 9, 14):
            _put(s, px, py, STONE[1 if px > x else 2])


# ------------------------------------------------------------------ houses

def _course(ramp, how, x, y):
    """One pixel of wall."""
    if how == "plaster":
        return ramp[2 if _hash(x // 5, y // 4, 510) > 0.86 else 3]
    if how == "boards":
        k, n = x % 9, x // 9
        return ramp[0 if k == 8 else 3 if k == 0 else 1 if _hash(n, y // 11, 511) < 0.3 else 2]
    row, k = y // 10, y % 10
    q = x + row % 2 * 10
    return ramp[0 if k == 9 or q % 20 == 19 else 4 if k == 0 else 3 if _hash(q // 20, row, 512) > 0.6 else 2]


def _front(style):
    ramp, roof, how = STYLES[style]

    def paint(s, w, h, f):
        for y in range(h):
            for x in range(w):
                s.set_at((x, y), _course(ramp, how, x, y) if y > 5 else ramp[0] if y < 4 or (x + y) % 2 else ramp[1])
        fill(s, OUTLINE, 0, 0, 1, h)
        fill(s, OUTLINE, w - 1, 0, 1, h)
        fill(s, ramp[1], 0, h - 4, w, 4)
        for y in range(h - 26, 0, -T):
            for x in range(T // 2, w, T):
                if style == "shack" and _hash(x, y, 513) < 0.45:
                    continue
                fill(s, OUTLINE, x - 6, y, 12, 17)
                lit = _hash(x, y + w, 514) > 0.4
                fill(s, GLOW[1] if lit else (30, 34, 50), x - 5, y + 1, 10, 15)
                if lit:
                    fill(s, GLOW[2], x - 4, y + 7, 5, 8)
                fill(s, ramp[1], x - 1, y + 1, 1, 15)
                fill(s, ramp[1], x - 5, y + 7, 10, 1)
                if style == "liva":  # an arched head, green shutters, a box of roses
                    fill(s, ramp[3], x - 6, y - 1, 2, 2)
                    fill(s, ramp[3], x + 4, y - 1, 2, 2)
                    for side in (-10, 6):
                        fill(s, VERDIGRIS[1], x + side, y + 1, 4, 15)
                        fill(s, VERDIGRIS[2], x + side, y + 1, 1, 15)
                    fill(s, OAK[1], x - 7, y + 17, 14, 3)
                    for n in range(-6, 7, 3):
                        fill(s, ROSE[2 if n % 2 else 3], x + n, y + 15, 2, 2)
                elif style == "koraq":
                    fill(s, ramp[4], x - 8, y - 3, 16, 2)
                    fill(s, GOLD[2], x - 1, y - 3, 2, 2)
    return paint


def _door(style):
    names = {f"{style}_front", f"{style}_door"}
    front = _picture(_front(style), _nothing, names=names)

    def maker(s, c):
        front(s, c)
        ramp = STYLES[style][0]
        fill(s, ramp[4], 5, 1, 22, 31)
        fill(s, OUTLINE, 7, 3, 18, 29)
        for x in range(8, 24):
            for y in range(4, T):
                s.set_at((x, y), OAK[1 if x % 5 == 0 else 3 if x % 5 == 1 else 2])
        fill(s, GOLD[3], 20, 17, 2, 3)
    return front, maker


def _roof(style):
    ramp = STYLES[style][1]

    def paint(s, w, h, f):
        for y in range(h):
            for x in range(w):
                if style == "koraq":  # sheets of copper, gone green
                    k = x % 16
                    i = 0 if k == 15 else 4 if k == 0 else 3 if _hash(x // 16, y // 9, 520) > 0.7 else 2
                elif style == "shack":
                    k, row = y % 8, y // 8
                    q = x + int(9 * _hash(row, 1, 521))
                    i = 0 if k == 7 or q % 23 == 22 else 3 if k == 0 else 1 if _hash(q // 23, row, 522) < 0.4 else 2
                else:  # round tiles in rows
                    k = x % 6
                    i = (4, 3, 3, 2, 1, 0)[k] - (y % 9 == 8)
                s.set_at((x, y), ramp[max(0, i - (y > h * 0.75))])
        fill(s, ramp[4], 0, 1, w, 2)
        fill(s, OUTLINE, 0, 0, w, 1)
        fill(s, OUTLINE, 0, h - 2, w, 2)
        fill(s, OUTLINE, 0, 0, 1, h)
        fill(s, OUTLINE, w - 1, 0, 1, h)
    return paint


def _city_wall(s, w, h, f):
    ramp = STYLES["liva"][0]
    for y in range(h):
        for x in range(w):
            s.set_at((x, y), _course([MARBLE[0], *ramp[1:]], "stone", x, y))
    for x in range(0, w, 22):  # battlements
        s.fill((0, 0, 0, 0), (x + 13, 0, 9, 10))
        fill(s, OUTLINE, x + 12, 0, 1, 10)
    fill(s, ramp[0], 0, 22, w, 3)
    fill(s, OUTLINE, 0, h - 2, w, 2)


def _city_gate(s, w, h, f):
    _city_wall(s, w, h, f)
    cx = w // 2
    for y in range(18, h):
        half = 25 if y > 42 else int(25 * math.sqrt(max(0, 1 - ((42 - y) / 24) ** 2)))
        fill(s, MARBLE[4], cx - half - 4, y, 2 * half + 8, 1)
        for x in range(cx - half, cx + half):
            s.set_at((x, y), OAK[0 if (x - cx) % 9 == 0 or x in (cx - 1, cx) else 2 if (x - cx) % 9 == 1 else 1])
    for y in (46, 68):
        fill(s, IRON[1], cx - 24, y, 48, 3)
        fill(s, IRON[2], cx - 24, y, 48, 1)
    for side in (-13, 9):
        fill(s, GOLD[2], cx + side, 56, 4, 6)
        fill(s, GOLD[3], cx + side, 56, 1, 6)


# ------------------------------------------------------------- the palace

def _marble_face(s, wx0, Y0):
    """Panels of pale marble in thin gold frames."""
    for y in range(T):
        Y = Y0 + y
        for x in range(T):
            p = (wx0 + x) % 48
            vein = math.sin((wx0 + x) * 0.09 + 2 * math.sin(Y * 0.08)) > 0.96
            s.set_at((x, y), MARBLE[1 if p == 0 else 5 if p == 1 else 3 if vein else 4])
            if p in (6, 43) and 12 < Y < 54 or Y in (13, 53) and 6 <= p <= 43:
                s.set_at((x, y), GOLD[2])


def _palace(s, w, h, f):
    """The Placa do Praetia et Paetiara: storey on storey of windows, pillars and statues."""
    for y in range(h):
        for x in range(w):
            s.set_at((x, y), MARBLE[3 if _hash(x // 12, y // 8, 530) > 0.35 else 2])
    fill(s, GOLD[2], 0, 0, w, 3)
    fill(s, GOLD[3], 0, 0, w, 1)
    for y0 in range(3, h - 20, 48):
        fill(s, MARBLE[5], 0, y0, w, 3)
        fill(s, MARBLE[1], 0, y0 + 3, w, 2)
        for x in range(T // 2, w, T):
            for y in range(y0 + 9, min(h, y0 + 43)):  # a tall arched window
                half = 7 if y > y0 + 15 else int(7 * math.sqrt(max(0, 1 - ((y0 + 15 - y) / 7) ** 2)))
                fill(s, OUTLINE, x - half - 1, y, 2 * half + 2, 1)
                for px in range(x - half, x + half):
                    s.set_at((px, y), DAY[0 if (px + y) % 9 < 5 else 1] if (px - x) % 5 and y % 9 else MARBLE[1])
            for px, i in ((x + 13, 5), (x + 14, 4), (x + 15, 3), (x + 16, 2), (x + 17, 1)):  # the pillar beside it
                if px < w:
                    fill(s, MARBLE[i], px, y0 + 6, 1, 39)
    fill(s, MARBLE[1], 0, h - 3, w, 3)


def _palace_door(s, w, h, f):
    _palace(s, w, h, f)
    _slab(s, GOLD, 4, 6, w - 8, h - 6)
    for x in range(9, w - 9):
        for y in range(11, h):
            s.set_at((x, y), OAK[1 if x % 8 == 0 else 3 if x % 8 == 1 else 2])
    fill(s, OUTLINE, w // 2 - 1, 11, 2, h - 11)
    for side in (-9, 5):
        fill(s, GOLD[3], w // 2 + side, h // 2 + 4, 4, 5)


def _spires(s, w, h, f):
    """The Royal Cathedral: three golden spires over a wall of coloured glass."""
    base = h - 130
    for y in range(base):  # mist from the falls
        for x in range(w):
            s.set_at((x, y), MIST[min(3, int(y / base * 4 + ((x + y) % 2) * 0.5))])
    _palace(s.subsurface((0, base, w, 130)), w, 130, f)
    for cx, top, half in ((w // 5, 60, 15), (w - w // 5, 60, 15), (w // 2, 2, 20)):
        fill(s, OUTLINE, cx - half - 1, base - 40, 2 * half + 2, h - base + 40)
        for y in range(base - 40, h):
            for x in range(cx - half, cx + half):
                u = (x - cx) / half
                i = 5 if u < -0.7 else 4 if u < -0.2 else 3 if u < 0.4 else 2
                s.set_at((x, y), MARBLE[i - (y % 12 == 0)])
        for y in range(top, base - 38):  # the spire
            wide = max(1, round((half + 3) * (y - top) / (base - 38 - top)))
            for x in range(cx - wide, cx + wide):
                i = 3 if x < cx - wide * 0.2 else 2 if x < cx + wide * 0.4 else 1
                s.set_at((x, y), GOLD[max(0, i - (y % 9 == 0))])
            _put(s, cx - wide - 1, y, OUTLINE)
            _put(s, cx + wide, y, OUTLINE)
        fill(s, GOLD[3], cx - 1, top - 2 if top > 2 else 0, 2, 8)
        for y in range(base - 28, base + 6):  # the bells
            fill(s, OUTLINE, cx - 6, y, 12, 1)
        for y in range(base - 20, base - 6):
            fill(s, GOLD[2], cx - 2 - (y - base + 20) // 5, y, 5 + 2 * ((y - base + 20) // 5), 1)
    cx, cy = w // 2, base + 44  # the rose window
    for x, y in ellipse_pixels(cx, cy, 17, 17):
        d, a = math.hypot(x - cx, y - cy), math.atan2(y - cy, x - cx)
        lead = d > 15 or abs(d - 8) < 0.8 or abs(math.sin(a * 4)) < 0.12
        s.set_at((x, y), OUTLINE if lead else GLASS[int((a + math.pi) * 1.27 + (d > 8)) % 5])
    fill(s, OUTLINE, cx - 13, h - 46, 26, 46)
    fill(s, OAK[2], cx - 11, h - 44, 22, 44)
    fill(s, OUTLINE, cx - 1, h - 44, 2, 44)


def _painting(s, w, h, f):
    """A lake, a field, a cottage by a river: whichever this one is, in a gold frame."""
    n = w // T
    _slab(s, GOLD, 3, 8, w - 6, h - 20)
    x0, y0, pw, ph = 7, 12, w - 14, h - 28
    horizon = y0 + ph // 2
    for y in range(y0, y0 + ph):
        for x in range(x0, x0 + pw):
            hill = horizon - 6 + 5 * math.sin(x * 0.13 + n) + 3 * math.sin(x * 0.31)
            if y < hill:
                col = DAY[min(3, (y - y0) // 5)]
            elif y < horizon + 2:
                col = GRASS[2 if (x + y) % 3 else 3] if n % 2 else STONE[3]
            else:
                lake = abs(x - x0 - pw / 2) < pw * 0.36 and n > 1
                water = CANALS["canal_clear"][3 if (x // 3 + y) % 4 == 0 else 2]
                col = water if lake else GRASS[4 if (x + y) % 5 else 5]
            s.set_at((x, y), col)
    if n == 1:
        fill(s, MARBLE[4], x0 + 5, horizon - 2, 7, 5)
        fill(s, CLOTH[3], x0 + 4, horizon - 5, 9, 3)


def _inner_door(s, w, h, f):
    _slab(s, GOLD, 2, 5, w - 4, h - 5)
    for x in range(5, w - 5):
        for y in range(8, h):
            s.set_at((x, y), MARBLE[5 if x % 12 in (0, 1) else 4])
    for x in range(8, w - 8, 12):
        for y in (12, h // 2 + 6):
            pygame.draw.rect(s, GOLD[2], (x, y, 8, h // 2 - 12), 1)
    fill(s, GOLD[1], w - 11, h // 2, 3, 5)


def _figure(o, cx, base, tall, robed):
    """One marble figure on a plinth: a king with his sword, or a queen."""
    _slab(o, MARBLE[1:5], cx - 11, base - 12, 22, 12)
    feet, head = base - 12, base - 12 - tall
    for y in range(head + 9, feet):
        t = (y - head - 9) / max(1, feet - head - 9)
        half = 6 + 3 * t if robed else 7 - 2 * t
        for x in range(round(cx - half), round(cx + half)):
            u = (x - cx) / half
            fold = math.sin(x * 1.3 + t * 2) > 0.6 and t > 0.35
            o.set_at((x, y), MARBLE[max(1, (5 if u < -0.5 else 4 if u < 0.1 else 3 if u < 0.6 else 2) - fold)])
    for x, y in ellipse_pixels(cx, head + 5, 4, 5):
        o.set_at((x, y), MARBLE[5 if x < cx else 3])
    if not robed:
        for y in range(head + 7, head + 14):  # his beard
            fill(o, MARBLE[3 if y % 2 else 4], cx - 4 + (y - head - 7) // 3, y, 8 - 2 * ((y - head - 7) // 3), 1)
        fill(o, MARBLE[2], cx + 7, head + 14, 2, feet - head - 14)
        fill(o, MARBLE[4], cx + 5, head + 18, 6, 2)
    else:
        for side in (-5, 4):
            fill(o, MARBLE[3], cx + side, head + 4, 2, 11)
    for n in range(-4, 5):
        fill(o, GOLD[3 if n % 2 == 0 else 2], cx + n, head - 2 - (n % 2 == 0) * 2, 1, 4)


def _statue(s, w, h, f):
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    if w > T:  # the Great Emperor and the Great Empress, side by side
        _figure(o, w // 2 - 13, h - 2, h - 24, False)
        _figure(o, w // 2 + 13, h - 2, h - 30, True)
    else:
        _figure(o, w // 2, h - 2, h - 22, False)
    s.blit(outline(o), (0, 0))


def _statue_queen(s, w, h, f):
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    _figure(o, w // 2, h - 2, h - 25, True)
    s.blit(outline(o), (0, 0))


def _column(s, w, h, f):
    _slab(s, MARBLE[1:5], 5, h - 9, 22, 8)
    for x in range(8, 24):
        i = (5, 4, 4, 2, 4, 3, 3, 2, 3, 3, 2, 1, 2, 2, 1, 1)[x - 8]
        fill(s, MARBLE[i], x, 6, 1, h - 14)
    _slab(s, GOLD, 5, 0, 22, 7)


def _balustrade(s, w, h, f):
    fill(s, OUTLINE, 0, 6, w, 26)
    for x in range(4, w, 9):
        for y in range(11, 28):
            half = 2 + (13 < y < 22)
            fill(s, MARBLE[4], x - half, y, half, 1)
            fill(s, MARBLE[2], x, y, half, 1)
    fill(s, MARBLE[4], 0, 7, w, 4)
    fill(s, MARBLE[5], 0, 7, w, 1)
    fill(s, MARBLE[3], 0, 27, w, 4)


def crowd(s, c):
    """A quarter of a million people, from the top storey."""
    tones = ((92, 78, 74), (118, 96, 84), (74, 82, 96), (138, 124, 108), (96, 58, 56), (66, 74, 62))
    s.fill((38, 38, 48))
    for gy in range(6):
        for gx in range(8):
            x, y = gx * 4 + (gy % 2) * 2, gy * 5 + 1
            seed = (c.x * 8 + gx, c.y * 6 + gy)
            stir = _hash(*seed, 540) > 0.6 and c.frame % 2
            fill(s, tones[int(_hash(*seed, 541) * 6)], x, y + 2 - stir, 3, 3)
            fill(s, (196, 160, 136) if _hash(*seed, 542) > 0.3 else (128, 98, 78), x, y - stir, 2, 2)


# -------------------------------------------------------------- Atalanata

def _bell_tower(s, w, h, f):
    """A great green bell, hung over the middle of the camp."""
    for x in (4, w - 12):
        _slab(s, OAK, x, 10, 8, h - 12)
    for y in range(h - 24, 60, -34):
        pygame.draw.line(s, OAK[2], (8, y), (w - 9, y - 28), 4)
        pygame.draw.line(s, OAK[1], (w - 9, y), (8, y - 28), 4)
    _slab(s, OAK, 0, 8, w, 7)
    cx = w // 2
    for y in range(15, 52):
        t = (y - 15) / 37
        half = round(7 + 5 * t + 7 * t ** 5)
        for x in range(cx - half, cx + half):
            u = (x - cx) / half
            rust = _hash(x // 2, y // 2, 550) > 0.86
            s.set_at((x, y), (104, 66,
                              48) if rust else VERDIGRIS[4 if u < -0.6 else 3 if u < -0.1 else 2 if u < 0.6 else 1])
        _put(s, cx - half - 1, y, OUTLINE)
        _put(s, cx + half, y, OUTLINE)
    fill(s, VERDIGRIS[0], cx - 19, 51, 38, 2)
    fill(s, IRON[1], cx - 2, 52, 4, 6)
    fill(s, (150, 130, 96), cx, 58, 1, h - 70)


def _flag(s, w, h, f):
    """The pirates' red flag, seen from too far off to make out the sign on it."""
    fill(s, OUTLINE, 5, 0, 4, h)
    fill(s, OAK[3], 6, 0, 2, h)
    for x in range(9, 31):
        sway = round(2 * math.sin(x * 0.35 - f * math.pi / 2) * (x - 9) / 22)
        for y in range(4, 24):
            mark = 9 < y < 18 and 15 < x < 24 and (x + y) % 3 == 0
            shade = 2 if math.sin(x * 0.35 - f * math.pi / 2) > 0 else 1
            _put(s, x, y + sway, (30, 18, 22) if mark else ROSE[shade] if 4 < y < 23 and x < 30 else OUTLINE)


def _grave(s, w, h, f):
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    for x, y in ellipse_pixels(16, h - 8, 14, 6):
        o.set_at((x, y), BARK[3 if _hash(x // 2, y // 2, 551) > 0.5 else 2])
    for x in range(7, 25):
        top = 4 + int(((x - 16) / 9) ** 2 * 5)
        for y in range(top, h - 9):
            o.set_at((x, y), STONE[4 if x < 9 or y == top else 3 if _hash(x // 3, y // 2, 552) > 0.3 else 2])
    for y in range(12, h - 13, 4):  # more words than a gravestone usually has
        for x in range(10, 22, 2):
            if _hash(x, y, 553) > 0.25:
                _put(o, x, y, STONE[0])
    s.blit(outline(o), (0, 0))


MAKERS = {
    "marble": marble, "sand": sand, "roses": roses, "hedge": hedge, "crowd": crowd, "alley": alley,
"canal_bridge": canal_bridge,
    **{name: _canal(name) for name in CANALS}, "falls": _picture(_falls, _nothing),
    "marble_wall": _wall, "city_wall": _picture(_city_wall, plains.grass),
    "city_gate": _picture(_city_gate, _nothing),
    "palace_front": _picture(_palace, _nothing), "palace_door": _picture(_palace_door, _nothing),
    "cathedral_front": _picture(_spires, _nothing),
    "painting": _picture(_painting, _wall), "inner_door": _picture(_inner_door, _wall),
    "statue": _picture(_statue, _floor, over=22), "statue_queen": _picture(_statue_queen, _floor, over=22),
    "column": _picture(_column, _floor, over=22), "balustrade": _picture(_balustrade, _floor),
    "bell_tower": _picture(_bell_tower, _floor), "pirate_flag": _picture(_flag, _floor, over=22),
    "grave": _picture(_grave, _floor, over=8),
}
for _style in STYLES:
    MAKERS[f"{_style}_front"], MAKERS[f"{_style}_door"] = _door(_style)
    MAKERS[f"{_style}_roof"] = _picture(_roof(_style), _nothing)
MAKERS["shack_top"] = MAKERS["shack_roof"]  # one that can be walked on
tiles.MAKERS.update(MAKERS)
tiles.WHOLE_MAP |= MAKERS.keys()
tiles.ANIMATED |= {*CANALS, "falls", "crowd", "pirate_flag"}
interiors.FLOORS |= {"marble", "sand"}
interiors.WALLS.add("marble_wall")
interiors.FACES["marble_wall"] = _marble_face
interiors.FLOOR_MAKERS.update({"marble": marble, "sand": sand})
interiors.LIGHTS.update({"liva_front": (WARM, 110), "koraq_front": (WARM, 110), "shack_front": (WARM, 120),
                         "painting": (WARM, 60), "statue": (COOL, 60)})
