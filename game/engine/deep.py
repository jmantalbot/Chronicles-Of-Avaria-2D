"""Tiles for the Amptian Bay: ships, and the back of the Leviathan.

These join the others in `tiles.MAKERS`, drawn the same way (see tiles.py and interiors.py).
"""
import math
from itertools import pairwise

import pygame

from game.engine import tiles
from game.engine.capital import ROSE
from game.engine.interiors import OAK, _picture
from game.engine.pixel import OUTLINE, ellipse_pixels, fill, outline
from game.engine.tiles import GOLD, SEA, T, _hash, _put

SCALE = [(24, 44, 36), (42, 74, 54), (66, 106, 72), (98, 140, 90), (142, 176, 116), (190, 208, 150)]
FIN = [(30, 52, 48), (50, 86, 70), (78, 122, 92), (116, 156, 112), (168, 194, 142)]
HORN = [(70, 62, 54), (112, 100, 82), (154, 140, 112), (190, 176, 142), (222, 212, 182)]
SAIL = [(96, 86, 80), (136, 124, 110), (172, 160, 140), (200, 188, 164), (222, 212, 190)]
BACK = {"scales", "fin", "horn"}


def scales(s, c):
    """Each scale is a foot deep, and sharp. They run toward the tail."""
    for y in range(T):
        for x in range(T):
            wx, wy = c.x * T + x, c.y * T + y
            row, k = wy // 8, wy % 8
            q = wx + row % 2 * 11
            u, tone = q % 22, _hash(q // 22, row, 600)
            rim = (u - 20 + abs(k - 3.5) * 1.8) > 0
            i = 0 if rim or k == 7 else 4 if u < 3 and k < 4 else 3 if k < 3 else 2
            s.set_at((x, y), SCALE[max(0, i + (tone > 0.8) - (tone < 0.2 and i > 1))])
    for dy in (-1, 1):
        if c.n(0, dy) not in (*BACK, None):  # her sides curve away into the water
            for n in range(12):
                y = n if dy < 0 else T - 1 - n
                for x in range(T):
                    if n < 3 or (n < 8 and (x + y) % 2) or (n < 12 and (x + y) % 4 == 0):
                        s.set_at((x, y), SCALE[0 if dy > 0 or n < 2 else 1])


def _fin(s, w, h, f):
    """Part of the sail along her back: long spines swept toward her tail, with skin stretched between them."""
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    count = 3 + (w > 40) + (w > 70)
    spines = []  # the root and the tip of each, from the tail end forward
    for n in range(count):
        along = n / (count - 1)
        rise = (h - 12) * (0.42 + 0.58 * math.sin(math.pi * (0.16 + 0.62 * along)))
        spines.append(((w * (0.34 + 0.5 * along), h - 5 - 2 * math.sin(math.pi * along)),
                       (3 + w * 0.76 * along, h - 5 - rise)))
    for n, ((r0, t0), (r1, t1)) in enumerate(pairwise(spines)):
        for i in range(w * 2):
            u = i / (w * 2)
            slack = 1 - 0.24 * math.sin(math.pi * u)  # the skin hangs between their points
            for j in range(h * 2):
                v = j / (h * 2)
                if v > slack or (v > slack - 0.16 and _hash(n, i // 5, w + 604) > 0.86):  # torn in old wars
                    continue
                x = (r0[0] + (r1[0] - r0[0]) * u) * (1 - v) + (t0[0] + (t1[0] - t0[0]) * u) * v
                y = (r0[1] + (r1[1] - r0[1]) * u) * (1 - v) + (t0[1] + (t1[1] - t0[1]) * u) * v
                x, y = round(x), round(y)
                lit = 0.9 + 2.1 * v + 0.6 * u + (0.5 if (x + y) % 2 else 0)  # thin enough for light at the edge
                vein = abs(u - 0.5 - 0.12 * math.sin(v * 9)) < 0.05 and v < slack - 0.12
                _put(o, x, y, FIN[max(0, min(3, int(lit)) - vein)])
    for (rx, ry), (tx, ty) in spines:
        for i in range(h * 2):
            v = i / (h * 2)
            x, y = rx + (tx - rx) * v + 2 * math.sin(math.pi * v), ry + (ty - ry) * v
            thick = 3 if v < 0.35 else 2
            for k in range(thick):
                _put(o, round(x) + k, round(y), HORN[4 if v > 0.86 else 3] if k == 0 else HORN[1 if k == 2 else 2])
    s.blit(outline(o), (0, 0))


def _horn(s, w, h, f):
    """A horn like a tower, with words cut into it."""
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(2, h - 2):
        t = (y - 2) / (h - 4)
        cx = w * (0.28 + 0.24 * math.sin(t * 1.7))
        half = 2 + t * w * 0.3
        for x in range(round(cx - half), round(cx + half)):
            u = (x - cx) / half
            i = 4 if u < -0.5 else 3 if u < 0 else 2 if u < 0.6 else 1
            _put(o, x, y, HORN[max(0, i - ((y + int(4 * u * u)) % 13 == 0))])
    for y in range(h // 2, h - 14, 6):  # Dona A Praetia
        cx = round(w * (0.28 + 0.24 * math.sin((y - 2) / (h - 4) * 1.7)))
        for x in range(cx - 6, cx + 7, 3):
            if _hash(x, y, 601) > 0.2:
                fill(o, GOLD[2], x, y, 2, 3 if _hash(x, y, 602) > 0.4 else 2)
    s.blit(outline(o), (0, 0))


def far_sea(s, c):
    """The ocean from so high that it looks like a painted sheet."""
    for y in range(T):
        for x in range(T):
            wx, wy = c.x * T + x, c.y * T + y
            cloud = (math.sin(wx * 0.021 - c.frame * math.pi / 2 + 1.4 * math.sin(wy * 0.04))
                     + math.sin(wy * 0.06 + wx * 0.012) + 0.3 * _hash(wx // 3, wy // 2, 603))
            i = 6 if cloud > 1.75 else 5 if cloud > 1.45 else 4 if (wx // 2 + wy) % 37 == 0 else 3 if cloud > 0 else 2
            s.set_at((x, y), SEA[i])


def _ship(flag):
    def paint(s, w, h, f):
        """A ship that could carry a thousand people: three masts and a carved hull."""
        o = pygame.Surface((w, h), pygame.SRCALPHA)
        deck = h - 58
        for n, cx in enumerate((w * 0.24, w * 0.5, w * 0.76)):
            top = 14 if n == 1 else 30
            fill(o, OAK[1], round(cx) - 2, top - 10, 5, deck - top + 14)
            fill(o, OAK[3], round(cx) - 2, top - 10, 1, deck - top + 14)
            for y0, y1, half in ((top, top + (deck - top) * 0.42, w * 0.1),
                             (top + (deck - top) * 0.47, deck - 6, w * 0.125)):
                for y in range(round(y0), round(y1)):
                    t = (y - y0) / (y1 - y0)
                    wide = half * (0.86 + 0.2 * math.sin(math.pi * t))
                    for x in range(round(cx - wide), round(cx + wide)):
                        u = (x - cx) / wide
                        i = 4 if u < -0.5 else 3 if u < 0.1 else 2 if u < 0.7 else 1
                        o.set_at((x, y), SAIL[max(0, i - (t > 0.86) - (x % 17 == 0))])
                fill(o, OAK[1], round(cx - half), round(y0) - 2, round(2 * half), 3)
            ramp = ROSE if flag == "pirate" else GOLD
            for x in range(16):
                sway = round(1.6 * math.sin(x * 0.5 - f * math.pi / 2))
                fill(o, ramp[2 if x % 5 else 1], round(cx) + 2 + x, top - 10 + sway, 1, 8)
        for x in range(3, w - 3):  # the hull, high at the stern
            u = x / w
            y0 = deck + 10 - round(20 * max(0, 0.22 - u) / 0.22) - round(10 * max(0, u - 0.8) / 0.2)
            y1 = h - 8 - round(30 * max(0, u - 0.82) / 0.18) - round(16 * max(0, 0.07 - u) / 0.07)
            for y in range(y0, y1):
                k = (y - y0) % 7
                i = 4 if y - y0 < 2 else 0 if k == 6 else 3 if k == 0 else 2 if y < y1 - 14 else 1
                o.set_at((x, y), GOLD[2] if y - y0 in (8, 9) and flag != "pirate" else OAK[i])
            if x % 22 == 10 and 0.1 < u < 0.84:
                fill(o, OUTLINE, x - 4, deck + 26, 9, 8)
                fill(o, (54, 52, 60), x - 2, deck + 28, 5, 4)
        s.blit(outline(o), (0, 0))
        for x in range(4, w - 10):  # where she meets the water
            if (x + f * 3) % 9 < 5:
                fill(s, SEA[5], x, h - 8 + (x // 9 + f) % 2, 1, 2)
    return paint


def _wreck(s, w, h, f):
    """Broken planks and a cask, still burning a little."""
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.line(o, OAK[3], (3, h - 12), (w - 6, h - 20), 5)
    pygame.draw.line(o, OAK[2], (8, h - 6), (w - 10, h - 9), 4)
    for x, y in ellipse_pixels(w * 0.6, h - 16, 6, 5):
        o.set_at((x, y), OAK[4 if y < h - 17 else 1])
    s.blit(outline(o), (0, 0))
    for n in range(5):
        x = w // 2 - 4 + n * 2
        tall = 5 + int(7 * _hash(n, f, 604))
        fill(s, (224, 110, 40), x, h - 20 - tall, 2, tall)
        fill(s, (250, 190, 92), x, h - 20 - tall // 2, 2, tall // 2)


MAKERS = {"scales": scales, "far_sea": far_sea, "fin": _picture(_fin, scales, over=12),
          "horn": _picture(_horn, scales, over=16), "wreck": _picture(_wreck, tiles.water),
          "ship": _picture(_ship("trade"), tiles.water), "pirate_ship": _picture(_ship("pirate"), tiles.water)}
tiles.MAKERS.update(MAKERS)
tiles.WHOLE_MAP |= MAKERS.keys()
tiles.AFLOAT |= {"wreck", "ship", "pirate_ship"}
tiles.ANIMATED |= {"far_sea", "wreck", "ship", "pirate_ship"}
