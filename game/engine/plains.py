"""Tiles for Hinshawt: the grass beyond the snow, its streams, and the volcano.

These join the others in `tiles.MAKERS`, drawn the same way (see tiles.py and interiors.py).
"""
import math

import pygame

from game.engine import interiors, tiles, wilds
from game.engine.interiors import EMBER, _picture
from game.engine.pixel import ellipse_pixels, fill, outline, rnd
from game.engine.tiles import BARK, K, ROCK, SNOW, T, _hash, _put

GRASS = [(26, 34, 30), (38, 50, 38), (52, 66, 46), (66, 82, 54), (86, 100, 64), (118, 126, 82)]
LEAF = [(14, 24, 22), (24, 38, 30), (36, 54, 38), (52, 72, 46), (74, 94, 56), (104, 118, 72)]
TRAIL = [(44, 38, 36), (62, 54, 48), (82, 72, 60), (100, 88, 72), (118, 106, 86)]
STREAM = [(16, 26, 38), (24, 38, 52), (34, 54, 68), (48, 74, 88), (84, 116, 126), (150, 176, 180)]
SMOKE = [(24, 22, 28), (36, 33, 38), (50, 46, 50), (68, 62, 62)]
HAZE = [(58, 66, 86), (72, 80, 98), (90, 96, 110), (112, 112, 118), (140, 130, 124)]
WET = ("stream", "ford")


def _wave(wx, wy, seed):
    """Smooth ground noise from -1 to 1 that repeats every 4 tiles."""
    return 0.5 * math.sin(K * (3 * wx + 2 * wy) + seed) + 0.5 * math.sin(K * (5 * wy - 2 * wx) + 2 * seed)


def _grass_at(wx, wy):
    a = _wave(wx, wy, 1) + (_hash(wx // 2, wy // 3, 300) - 0.5) * 1.5
    i = 3 if a > 0.75 else 1 if a < -0.8 else 2
    if _hash(wx, wy // 3, 301) > 0.93:  # a blade that catches the light
        i += 1
    return GRASS[i]


def grass(s, c):
    snow_side = [(dx, dy) for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)) if c.n(dx, dy) in ("snow", "drift", "path")]
    wx0, wy0 = (c.x % 4) * T, (c.y % 4) * T
    for y in range(T):
        for x in range(T):
            s.set_at((x, y), _grass_at(wx0 + x, wy0 + y))
            for dx, dy in snow_side:  # the last of the snow lies in patches
                far = {(0, -1): y, (0, 1): T - 1 - y, (-1, 0): x, (1, 0): T - 1 - x}[dx, dy]
                if far < 14 * _hash((wx0 + x) // 5, (wy0 + y) // 4, 302):
                    s.set_at((x, y), SNOW[4 if (x + y) % 3 else 3])


def tall_grass(s, c):
    grass(s, c)
    r = rnd("tall", c.x % 4, c.y % 4)
    for _ in range(26):
        x, y, h = r.randrange(1, 31), r.randrange(10, 32), r.randint(7, 13)
        lean = r.choice((-2, -1, 1, 2))
        tone = r.choice((3, 4, 4, 5))
        for k in range(h):
            _put(s, x + round(lean * (k / h) ** 2), y - k, GRASS[0] if k < 2 else GRASS[tone - (k < h // 2)])


def trail(s, c):
    grass(s, c)
    wx0, wy0 = (c.x % 4) * T, (c.y % 4) * T
    edges = [n for n, d in enumerate(((0, -1), (0, 1), (-1, 0), (1, 0))) if c.n(*d) not in ("trail", None, "path")]
    for y in range(T):
        for x in range(T):
            wx, wy = wx0 + x, wy0 + y
            wear = min([99] + [(y, T - 1 - y, x, T - 1 - x)[n] for n in edges])
            if wear < 3 + 5 * _hash((wx if wear in (y, T - 1 - y) else wy) // 4, 0, 303):
                continue
            a = _wave(wx, wy, 4) + (_hash(wx // 2, wy // 2, 304) - 0.5) * 1.6
            i = 3 if a > 0.7 else 1 if a < -0.8 else 2
            s.set_at((x, y), TRAIL[4 if _hash(wx, wy, 305) > 0.985 else i])


def stream(s, c):
    """Clear water between grass banks: the far bank throws a shadow, the near one catches the light."""
    grass(s, c)
    wx0, wy0 = c.x * T, c.y * T
    dry = [n for n, d in enumerate(((0, -1), (0, 1), (-1, 0), (1, 0))) if c.n(*d) not in (*WET, None)]
    still = "ford" in {n for row in c.grid for n in row}  # the pool Jason stands in never ripples
    for y in range(T):
        for x in range(T):
            wx, wy = wx0 + x, wy0 + y
            near = [(y, T - 1 - y, x, T - 1 - x)[n] for n in dry]
            bank = 4 + 3 * _hash(wx // 5 + wy // 5, 0, 306)
            if near and min(near) < bank:
                if min(near) > bank - 2:
                    s.set_at((x, y), TRAIL[0])
                continue
            deep = min(near) if near else 16
            i = 3 if deep < bank + 3 else 2 if deep < bank + 8 else 1
            flow = 0 if still else c.frame * 8
            ripple = math.sin((wx - flow) * math.tau / 32 + 2 * math.sin(wy * 0.35)) + math.sin(wy * 0.9)
            if ripple > (1.86 if still else 1.5):
                i += 1
            if 0 in dry and y < bank + 4:
                i = 0
            s.set_at((x, y), STREAM[i])
    if still:
        r = rnd("still", c.x, c.y)
        for _ in range(3):  # the stars, on water that does not move
            fill(s, STREAM[5], r.randrange(8, 24), r.randrange(10, 24))


def broadleaf(s, c):
    """A tree in leaf, two tiles tall; its crown stands in front of whoever walks behind it."""
    grass(s, c)
    for x, y in ellipse_pixels(18, 28, 13, 5):
        if y < T:
            s.set_at((x, y), GRASS[0] if (x + y) % 2 else GRASS[1])
    tree = pygame.Surface((T, 2 * T), pygame.SRCALPHA)
    for y in range(40, 61):
        for x in range(14 - (y > 57), 19 + (y > 57)):
            tree.set_at((x, y), BARK[3 if x < 16 else 2 if x < 18 else 1])
    kind = c.variant
    for n, (cx, cy, rx, ry) in enumerate(((16, 34, 13, 11), (10, 24, 9, 9), (22, 23, 9, 9), (16, 15, 10, 9))):
        for x, y in ellipse_pixels(cx, cy, rx, ry):
            if 0 <= x < T:
                u, v = (x - cx) / rx, (y - cy) / ry
                i = 2.6 - 1.4 * (u + v) + (_hash((x + 7 * kind) // 2, y // 2, 307 + n) - 0.5) * 2.2
                tree.set_at((x, y), LEAF[max(1, min(5, round(i)))])
    tree = outline(tree, LEAF[0])
    s.blit(tree, (0, -T))
    front = pygame.Surface((T, T), pygame.SRCALPHA)
    front.blit(tree, (0, 0))
    return front


def stone(s, c):
    """A bare boulder in the grass."""
    wilds._under(s, c)
    o = pygame.Surface((T, T), pygame.SRCALPHA)
    for x, y in ellipse_pixels(16, 18, 13, 11):
        u, v = (x - 16) / 13, (y - 18) / 11
        face = math.sin(x * 0.5 + y * 0.25 + c.variant) + math.sin(y * 0.55 - x * 0.2)
        o.set_at((x, y), ROCK[max(0, min(4, round(2.3 - 1.5 * (u + v) + 0.5 * face)))])
    for x in range(8, 22):
        if _hash(x, c.variant, 308) > 0.45:
            _put(o, x, 9 + (x - 15) ** 2 // 18, LEAF[3])
    s.blit(outline(o), (0, 0))


def _volcano(erupting):
    def paint(s, w, h, f):
        """The skyline: haze, and one mountain standing by itself on the plain."""
        cx, top, r = w * 0.5, h * 0.26, rnd("volcano")
        for y in range(h):
            for x in range(w):
                k = y / h + 0.05 * math.sin(x * 0.03) + (x + y) % 2 * 0.05
                s.set_at((x, y), SMOKE[min(3, int(k * 4))] if erupting else HAZE[min(4, int(k * 5))])
        ridge = [r.uniform(-3, 3) for _ in range(w // 6 + 2)]
        for x in range(w):
            off = abs(x - cx)
            rough = ridge[x // 6]
            peak = top + max(0, off - 26) ** 0.86 * 0.62 + rough + (4 * math.cos(off / 8) if off < 26 else 0)
            for y in range(max(0, int(peak)), h):
                side = (x - cx) / (w / 2) + 0.4 * math.sin((x + y * 0.7) * 0.12)
                i = 3 if side < -0.35 else 2 if side < 0.15 else 1
                if y < peak + 2:
                    i = min(4, i + 1)
                tone = ROCK[i]
                if y > h - 26 + 5 * math.sin(x * 0.05):  # grass takes over at its foot
                    tone = GRASS[1 + ((x // 2 + y) % 3 == 0)]
                s.set_at((x, y), tone)
        plume = 9 if not erupting else 34
        for n in range(16 if not erupting else 70):
            t = (n * 0.137 + f * 0.25 / (1 if erupting else 4)) % 1
            x = cx + (1 - t) * 8 * math.sin(n * 5) - t * plume * (2.4 + math.sin(n * 2.7) * 3)
            y = top + 4 - t * (top + 10)
            size = (3 + plume * 0.8 * t) * (0.7 + 0.3 * math.sin(n * 9))
            tone = SMOKE[min(3, 1 + n % 3)] if erupting else HAZE[2 + n % 2]
            for px, py in ellipse_pixels(x, y, size, size * 0.7):
                if 0 <= px < w and 0 <= py < h and (erupting or (px + py) % 2):
                    s.set_at((px, py), tone)
        if erupting:
            for n in range(90):  # fire thrown from the mouth, and running down
                a, v = r.uniform(-1, 1), r.uniform(0.2, 1)
                y = top - 34 * v + 30 * (a * v) ** 2 + (f * 3) % 7
                fill(s, EMBER[2 + n % 3], int(cx + a * 60 * v), int(y), 2, 2)
            for lane in (-14, 3, 18):
                x = cx + lane
                for y in range(int(top) + 4, int(h * 0.75)):
                    x += math.sin(y * 0.3 + lane) * 0.7 + lane * 0.012
                    if (y + f * 5) % 13 > 1:
                        fill(s, EMBER[3 if (y // 3 + f) % 4 == 0 else 2], int(x), y, 3, 1)
    return paint


VOLCANO = {"volcano": _volcano(False), "eruption": _volcano(True)}
HILLS = {*VOLCANO, "fire_cave"}  # the picture carries on behind the cave in its side

interiors.FLOORS.add("grass")
interiors.FLOOR_MAKERS["grass"] = grass
tiles.MAKERS.update({
    "grass": grass, "tall_grass": tall_grass, "trail": trail, "stream": stream, "ford": stream,
    "broadleaf": broadleaf, "stone": stone,
    **{name: _picture(paint, lambda s, c: None, names=HILLS) for name, paint in VOLCANO.items()},
})
tiles.WHOLE_MAP |= {"volcano", "eruption", "stone", "stream", "ford"}
tiles.ANIMATED |= {"volcano", "eruption", "stream"}
