"""Tiles for the dungeons: the fire caves under the Hinshawt Volcano, and the ice caves of the switchbacks.

These join the others in `tiles.MAKERS`, drawn the same way (see tiles.py and interiors.py). Their floors
and walls are the ordinary cave's in other colours (`interiors.ROCKS`).
"""
import math

import pygame

from game.engine import interiors, plains, tiles
from game.engine.interiors import CAVE, OAK, _floor, _picture, _wall
from game.engine.pixel import ellipse_pixels, fill, outline
from game.engine.tiles import GOLD, T, _hash, _put

LAVA = [(58, 18, 20), (112, 30, 22), (176, 54, 24), (224, 98, 34), (248, 158, 58), (255, 218, 124)]
MELT = [(20, 38, 62), (30, 58, 88), (44, 84, 116), (70, 120, 150), (128, 178, 200), (206, 234, 240)]

CRUST = [(20, 15, 19), (34, 26, 31), (50, 39, 42), (64, 50, 50), (92, 54, 44), (132, 66, 44)]


def _pool(ramp, speed):
    """Something slow and deep: plates of crust with light between them, darker where it meets the shore."""
    def maker(s, c):
        shore = [c.n(0, -1) != c.name, c.n(-1, 0) != c.name, c.n(1, 0) != c.name, c.n(0, 1) != c.name]
        drift = c.frame * math.pi / 2
        for y in range(T):
            for x in range(T):
                wx, wy = c.x * T + x, c.y * T + y
                a = math.sin(wx * 0.11 + 2.2 * math.sin(wy * 0.07) + speed * math.sin(drift))
                b = math.sin(wy * 0.15 + 2 * math.sin(wx * 0.06 + 1) + speed * math.cos(drift))
                v = abs(a + b)  # thin bright seams where the plates part
                i = 5 if v < 0.07 else 4 if v < 0.2 else 3 if v < 0.45 else 2 if v < 1.1 else 1
                if i < 3 and _hash(wx // 2, wy // 2, 700) > 0.93:
                    i += 1
                edge = min(y if shore[0] else 99, x if shore[1] else 99, T - 1 - x if shore[2] else 99,
                           T - 1 - y if shore[3] else 99) + 2 * _hash(wx // 3, wy // 3, 701)
                s.set_at((x, y), ramp[0] if edge < 3 else ramp[max(1, i - 1)] if edge < 6 else ramp[i])
    return maker


def _hole(s, w, h, f):
    """A way through the rock, dark inside."""
    for x, y in ellipse_pixels(w / 2 - 0.5, h - 1, w / 2 - 3, h - 12):
        if 0 <= y < h:
            rim = math.hypot((x - w / 2 + 0.5) / (w / 2 - 3), (y - h + 1) / (h - 12))
            s.set_at((x, y), (8, 8, 14) if rim < 0.8 else CAVE[1] if rim < 0.92 else CAVE[3 if x < w / 2 else 2])


def _spike(ramp):
    def paint(s, w, h, f):
        o = pygame.Surface((w, h), pygame.SRCALPHA)
        for cx, top, half in ((11, 4, 8), (23, h - 30, 6)):
            for y in range(top, h - 3):
                wide = half * ((y - top) / (h - 3 - top)) ** 0.8
                for x in range(round(cx - wide), round(cx + wide) + 1):
                    _put(o, x, y, ramp[5 if x < cx - wide * 0.5 else 3 if x < cx + wide * 0.2 else 2])
        s.blit(outline(o, ramp[0]), (0, 0))
    return paint


def _chest(opened):
    def paint(s, w, h, f):
        """Oak and brass, left by whoever came this far before."""
        o = pygame.Surface((w, h), pygame.SRCALPHA)
        top = 16
        fill(o, OAK[2], 4, top, 24, 15)
        fill(o, OAK[1], 4, top + 10, 24, 5)
        if opened:
            fill(o, OAK[3], 4, top - 10, 24, 7)
            fill(o, OAK[0], 5, top - 3, 22, 7)
        else:
            fill(o, OAK[3], 4, top - 5, 24, 8)
            fill(o, OAK[4], 5, top - 6, 22, 2)
            fill(o, GOLD[2], 14, top, 4, 6)
        for x in (6, 23):
            fill(o, GOLD[1], x, top - (10 if opened else 5), 3, 7)
            fill(o, GOLD[1], x, top + 4, 3, 11)
        s.blit(outline(o), (0, 0))
    return paint


def _glaze(s, c):
    """Ice worn as smooth as a window, with the light lying across it."""
    for y in range(T):
        for x in range(T):
            wx, wy = c.x * T + x, c.y * T + y
            band = math.sin((wx + wy * 1.6) * 0.045) + 0.35 * math.sin((wx - wy) * 0.021)
            i = 5 if band > 1.2 else 4 if band > 0.8 or _hash(wx // 9, (wx + wy) // 2, 710) > 0.985 else 3
            s.set_at((x, y), MELT[i])


def _plug(s, w, h, f):
    """A boulder wedged in a crack, with the lava showing round it."""
    for x, y in ellipse_pixels(w / 2, h - 7, 15, 6):
        s.set_at((x, y), LAVA[4 if y < h - 6 else 3])
    o, rock = pygame.Surface((w, h), pygame.SRCALPHA), interiors.ROCKS["basalt"]
    for x, y in ellipse_pixels(w / 2 - 0.5, h / 2 + 1, 12, 13):
        lit = (w / 2 - x) * 0.6 + (h / 2 - y)
        _put(o, x, y, rock[5 if lit > 9 else 4 if lit > 1 else 3 if lit > -9 else 2])
    for x, y in ((12, 14), (13, 15), (13, 16), (14, 17), (19, 22), (20, 23), (21, 23)):
        _put(o, x, y, rock[1])
    s.blit(outline(o, rock[0]), (0, 0))


def _fire_cave(s, c):
    """A hole at the foot of the volcano, and its glow."""
    hill = next(name for row in c.grid for name in row if name in plains.VOLCANO)
    tiles.MAKERS[hill](s, c)
    for x, y in ellipse_pixels(T / 2 - 0.5, T, 14, 26):
        if 0 <= y < T:
            rim = math.hypot((x - T / 2 + 0.5) / 14, (y - T) / 26)
            deep = LAVA[2 if y > 22 + 3 * math.sin(x) else 1]
            s.set_at((x, y), CAVE[2] if rim > 0.86 else CAVE[0] if rim > 0.5 else deep)


tiles.MAKERS.update({
    "glaze": _glaze, "crust": _pool(CRUST, 0), "plug": _picture(_plug, _floor),
    "lava": _pool(LAVA, 0.5), "melt": _pool(MELT, 0.25), "passage": _picture(_hole, _wall),
    "cliff_cave": _picture(_hole, tiles.cliff), "fire_cave": _fire_cave,
    "ember_spike": _picture(_spike(interiors.ROCKS["basalt"]), _floor, over=14),
    "ice_spike": _picture(_spike(interiors.ROCKS["rime"]), _floor, over=14),
    "chest": _picture(_chest(False), _floor), "chest_open": _picture(_chest(True), _floor),
})
NEW = {"lava", "melt", "passage", "cliff_cave", "fire_cave", "ember_spike", "ice_spike", "chest", "chest_open",
       "glaze", "crust", "plug"}
tiles.WHOLE_MAP |= NEW
tiles.ANIMATED |= {"lava", "melt", "fire_cave"}
