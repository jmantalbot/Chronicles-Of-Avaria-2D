"""Tiles for the road past the village: the mountains, the camps, the Sofia Pont and Jason's visions.

These join the others in `tiles.MAKERS`, drawn the same way (see tiles.py and interiors.py).
"""
import math

import pygame

from game.engine import interiors, tiles
from game.engine.interiors import COAL, EMBER, FLOORS, OAK, _flames, _picture
from game.engine.pixel import OUTLINE, ellipse_pixels, fill, outline, rnd
from game.engine.tiles import BARK, IRON, PINE, ROCK, SNOW, STONE, T, _hash, _put

MIST = [(18, 22, 38), (26, 32, 50), (38, 46, 66), (54, 62, 84), (76, 86, 108)]
SKY = [(8, 10, 24), (12, 16, 34), (18, 24, 48), (28, 36, 64)]
ASHES = [(30, 28, 32), (44, 41, 45), (56, 52, 56), (68, 64, 66)]
BRIDGE = [(84, 54, 24), (132, 90, 36), (182, 132, 52), (222, 176, 78), (250, 220, 132), (255, 246, 200)]
CANVAS = [(52, 44, 40), (84, 72, 60), (116, 102, 82), (146, 132, 106), (174, 162, 134)]
BRIDGES = ("golden_bridge", "gold_line")
DROP = ("chasm", "cliff_pine")
MARBLE = [(58, 60, 72), (92, 96, 108), (128, 132, 142), (162, 166, 172), (194, 196, 196)]


def _under(s, c):
    """Whatever the map's ground is: ash, a deck, rooftops, a floor or snow."""
    names = {n for row in c.grid for n in row}
    if "ash" in names:
        ash(s, c)
    elif "deck" in names:
        tiles.MAKERS["deck"](s, c)
    elif "alley" in names:
        tiles.MAKERS["alley"](s, c)
    elif names & FLOORS:
        interiors._floor(s, c)
    else:
        tiles._ground(s, c)


# --------------------------------------------------------------- mountains

def chasm(s, c):
    """A drop: broken rock under the edge, sinking into mist."""
    edge = next((d for d in range(3) if c.n(0, -d - 1) not in DROP), 3)
    deep = 3 if c.n(0, -edge - 1) in (None, *BRIDGES) else edge  # tiles below the rock's edge
    for y in range(T):
        for x in range(T):
            wx, wy = (c.x % 4) * T + x, (c.y % 4) * T + y
            v = deep * T + y
            wisp = math.sin(wy * math.tau / 32 + 0.8 * math.sin(wx * math.tau / 128)) + math.sin(wx * math.tau / 128)
            i = 2 if wisp > 1.55 + (x + y) % 2 * 0.25 else 1
            col = MIST[i]
            rock = 40 + 14 * _hash(wx // 5, 0, 200) + 5 * _hash(wx // 2, 1, 200)
            if v < rock:
                crack = _hash(wx // 6, (v + wx // 3) // 9, 201)
                j = 3 if crack > 0.7 else 2 if crack > 0.35 else 1
                if (v + wx // 3) % 9 == 0 or wx % 6 == int(5 * crack):
                    j -= 1
                col = ROCK[max(0, j - v // 24)]
            if v < 2:
                col = SNOW[4 - v]
            s.set_at((x, y), col)
    if c.n(0, 1) not in (None, *DROP, *BRIDGES):  # the far lip
        for x in range(T):
            h = 2 + int(3 * _hash(((c.x % 4) * T + x) // 4, 2, 202))
            for y in range(T - h, T):
                s.set_at((x, y), SNOW[3] if y == T - h else SNOW[2])


def cliff_pine(s, c):
    """A small pine rooted in the rock face, below the path."""
    chasm(s, c)
    for x, y in ellipse_pixels(16, 29, 13, 7):
        if y < T:
            s.set_at((x, y), ROCK[3] if y < 25 else ROCK[2] if x < 18 else ROCK[1])
    tree = pygame.Surface((T, 2 * T), pygame.SRCALPHA)
    fill(tree, BARK[2], 15, 50, 3, 9)
    for tip, base, half in ((26, 38, 6), (32, 46, 9), (39, 54, 11)):
        for y in range(tip, base):
            w = round((y - tip + 1) / (base - tip) * half + 1.5 * _hash(y, tip, 203))
            for x in range(16 - w, 17 + w):
                lit = 3 if x < 14 else 2
                tree.set_at((x, y), SNOW[4] if y - tip < 3 or x < 16 - w + 2 and y % 3 else PINE[lit - (y == base - 1)])
    tree = outline(tree, tiles.PINE_LINE)
    s.blit(tree, (0, -T))
    front = pygame.Surface((T, T), pygame.SRCALPHA)
    front.blit(tree, (0, 0))
    return front


def stars(s, c):
    """The night sky beyond a ridge, with the far range black against it."""
    wx0, wy0 = c.x * T, c.y * T
    last = c.n(0, 1) != "stars"
    for y in range(T):
        for x in range(T):
            wx, wy = wx0 + x, wy0 + y
            band = 1 - abs(wy - 0.22 * wx - 24 + 10 * math.sin(wx * 0.03)) / 34  # the milky way
            i = 1 + (band > 0.25 + (x + y) % 2 * 0.25) + (band > 0.7 + (x + y) % 2 * 0.2)
            col = SKY[i]
            star = _hash(wx, wy, 210)
            if star > 0.996 - max(0, band) * 0.012:
                col = (226, 230, 240) if star > 0.9975 else (120, 130, 166)
            if last:
                peak = 11 + 6 * math.sin(wx * 0.05) + 4 * math.sin(wx * 0.13 + 2) + 2 * _hash(wx // 3, 0, 211)
                if y > peak:
                    col = SNOW[0] if y < peak + 4 and _hash(wx // 2, y, 212) < 0.6 else (16, 18, 32)
            s.set_at((x, y), col)


def furrow(s, c):
    """A line drawn in the snow by hand."""
    tiles._ground(s, c)
    for x in range(T):
        y = 15 + int(1.5 * math.sin((c.x * T + x) * 0.14))
        fill(s, SNOW[5], x, y - 1)
        fill(s, SNOW[0], x, y, 1, 2)
        fill(s, SNOW[2], x, y + 2)


# ------------------------------------------------------------------- camps

def campfire(s, c):
    _under(s, c)
    for x, y in ellipse_pixels(15.5, 24, 12, 6):
        s.set_at((x, y), COAL[1] if (x + y) % 3 else COAL[2])
    for n in range(9):  # a ring of stones
        a = n * math.tau / 9
        x, y = round(15.5 + 12 * math.cos(a)), round(24 + 6 * math.sin(a))
        fill(s, OUTLINE, x - 3, y - 2, 6, 5)
        fill(s, ROCK[2], x - 2, y - 1, 4, 3)
        fill(s, ROCK[4], x - 2, y - 1, 3, 1)
    for x0, x1 in ((7, 23), (24, 9)):
        pygame.draw.line(s, OAK[0], (x0, 27), (x1, 21), 4)
        pygame.draw.line(s, EMBER[1], (x0, 26), (x1, 20))
    _flames(s, 15.5, 25, 15, 22, c.frame)


def _tent(s, w, h, f):
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    cx, top = w // 2, 8
    for y in range(top, h - 3):
        v = (y - top) / (h - 3 - top)
        half = 2 + v ** 0.85 * (w / 2 - 5)
        for x in range(int(cx - half), int(cx + half) + 1):
            u = (x - cx) / half
            i = 3 if u < -0.35 else 2 if u < 0.45 else 1
            if abs(math.sin(u * 7)) < 0.12:
                i -= 1
            col = CANVAS[i]
            if v < 0.34 + 0.12 * math.sin(x * 0.4) and u < 0.75:
                col = SNOW[4] if u < 0 else SNOW[3]
            o.set_at((x, y), col)
    for y in range(top + 20, h - 3):  # the open flap
        half = (y - top - 20) * 0.32
        for x in range(int(cx - half), int(cx + half) + 1):
            o.set_at((x, y), (14, 12, 20))
        _put(o, int(cx + half) + 1, y, CANVAS[4])
    fill(o, BARK[3], cx - 1, 2, 2, 8)
    s.blit(outline(o), (0, 0))


def _log(s, w, h, f):
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(12, 25):
        for x in range(3, w - 3):
            i = 3 if y < 16 else 2 if y < 20 else 1
            if _hash(x // 5, y // 2, 220) < 0.25:
                i -= 1
            o.set_at((x, y), SNOW[4] if y < 14 and _hash(x // 7, 0, 221) < 0.55 else BARK[i])
    for x, y in ellipse_pixels(w - 6, 18, 4, 6):  # its rotten end
        o.set_at((x, y), OAK[0] if abs(x - w + 6) + abs(y - 18) < 5 else OAK[3])
    s.blit(outline(o), (0, 0))


# -------------------------------------------------------------- Sofia Pont

def golden_bridge(s, c):
    """It has the knots and rings of oak and the shine of gold."""
    wx0, wy0 = c.x * T, c.y * T
    for y in range(T):
        for x in range(T):
            wx, wy = wx0 + x, wy0 + y
            board, k = wx // 16, wx % 16
            grain = math.sin((k + 2.2 * math.sin(wy * 0.11 + board * 2)) * 1.3 + board)
            i = 3 if grain > 0.55 else 2 if grain > -0.6 else 1
            ky = _hash(board, wy // 48, 230) * 40 + 4
            ring = math.hypot((k - 8) * 1.4, wy % 48 - ky)  # a knot
            if ring < 5 and _hash(board, wy // 48, 231) < 0.4:
                i = 1 if int(ring) % 2 else 3
            if k == 0:
                i = 0
            elif k == 1:
                i = 4
            sheen = (wx + wy * 2 + c.frame * 40) % 320
            if sheen < 14 and k > 1 and (x + y) % 2:
                i = min(i + 2, 5)
            s.set_at((x, y), BRIDGE[i])
    if not c.same(0, -1, BRIDGES):  # the far rail
        fill(s, BRIDGE[0], 0, 0, T, 9)
        fill(s, BRIDGE[5], 0, 1, T, 1)
        fill(s, BRIDGE[3], 0, 2, T, 2)
        fill(s, BRIDGE[1], 0, 4, T, 1)
        for x in range(3, T, 8):
            fill(s, BRIDGE[2], x, 4, 2, 5)
    if not c.same(0, 1, BRIDGES):  # the near rail
        fill(s, BRIDGE[4], 0, T - 9, T, 1)
        fill(s, BRIDGE[2], 0, T - 8, T, 3)
        fill(s, BRIDGE[1], 0, T - 5, T, 3)
        fill(s, BRIDGE[0], 0, T - 2, T, 2)


def gold_line(s, c):
    golden_bridge(s, c)
    for x in range(-6, 7):
        col = (255, 252, 226) if abs(x) < 2 else BRIDGE[5] if abs(x) < 4 else BRIDGE[4]
        for y in range(T):
            if abs(x) < 4 or (x + y) % 2:
                s.set_at((15 + x, y), col)


# ----------------------------------------------------------------- visions

def ash(s, c):
    for y in range(T):
        for x in range(T):
            wx, wy = (c.x % 4) * T + x, (c.y % 4) * T + y
            a = math.sin(wx * math.tau / 128 * 3 + wy * math.tau / 64) + math.sin(wy * math.tau / 128 * 5)
            a += (_hash(wx // 3, wy // 2, 240) - 0.5) * 1.4
            i = 3 if a > 1.2 else 1 if a < -0.9 else 2
            s.set_at((x, y), ASHES[i])
    r = rnd("ash", c.x, c.y)
    for _ in range(2):
        x, y = r.randrange(2, 28), r.randrange(2, 28)
        fill(s, ASHES[0], x, y + 1, 3, 1)
        fill(s, EMBER[1] if r.random() < 0.3 else STONE[2], x, y, 2, 1)


def _ruin(s, w, h, f):
    """What is left of a house: a broken wall with dead windows."""
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    r = rnd("ruin", w, h)
    top = 6 + r.random() * h * 0.2
    for x in range(1, w - 1):
        if x % 5 == 0:
            top = max(3, min(h * 0.62, top + r.uniform(-9, 9)))
        for y in range(int(top), h - 2):
            row = y // 7
            brick = (x + row % 2 * 6) % 13
            i = 1 if y % 7 == 0 or brick == 0 else 3 if _hash((x + row % 2 * 6) // 13, row, 250) > 0.7 else 2
            if y < top + 3:
                i = 4
            o.set_at((x, y), tuple(v * 3 // 5 for v in STONE[i]))
    for x in range(14, w - 14, 30):
        for y in range(h // 2, h // 2 + 16):
            for dx in range(9):
                if o.get_at((x + dx, y))[3]:
                    o.set_at((x + dx, y), (8, 7, 10) if y > h // 2 + 2 or _hash(x, 0, 251) < 0.5 else EMBER[0])
    s.blit(outline(o, (10, 9, 14)), (0, 0))


def _mast(s, w, h, f):
    """A pillar that runs from the keel up through the deck, with a chain about it."""
    for y in range(h - 4):
        for x in range(7, 25):
            u = (x - 16) / 9
            i = 3 if u < -0.4 else 2 if u < 0.3 else 1
            if _hash(x, y // 9, 260) < 0.18:
                i -= 1
            s.set_at((x, y), OAK[i])
    fill(s, OUTLINE, 6, 0, 1, h - 4)
    fill(s, OUTLINE, 25, 0, 1, h - 4)
    fill(s, OUTLINE, 7, h - 4, 18, 1)
    for y in (h - 26, h - 20):
        for x in range(6, 26, 4):
            fill(s, IRON[2], x, y + x % 8 // 4, 3, 2)
            fill(s, IRON[0], x, y + 2 + x % 8 // 4, 3, 1)


def bars(s, c):
    interiors._floor(s, c)
    fill(s, (10, 10, 16), 0, 0, T, 6)
    for x in range(2, T, 7):
        fill(s, IRON[0], x, 0, 4, T)
        fill(s, IRON[2], x + 1, 0, 1, T)
        fill(s, IRON[1], x + 2, 0, 1, T)
    fill(s, IRON[1], 0, 8, T, 3)
    fill(s, IRON[2], 0, 8, T, 1)


def _fountain(s, w, h, f):
    cx = w / 2 - 0.5
    for x, y in ellipse_pixels(cx, h - 24, cx - 2, 20):
        s.set_at((x, y), OUTLINE)
    for x, y in ellipse_pixels(cx, h - 26, cx - 3, 19):
        s.set_at((x, y), MARBLE[2] if x < cx else MARBLE[1])
    for x, y in ellipse_pixels(cx, h - 29, cx - 4, 17):
        s.set_at((x, y), MARBLE[4])
    for x, y in ellipse_pixels(cx, h - 28, cx - 8, 14):
        ring = int(math.hypot(x - cx, (y - h + 28) * 2.4) - f * 2) % 9
        s.set_at((x, y), (150, 186, 206) if ring == 0 else (74, 118, 150) if ring < 5 else (58, 98, 132))
    fill(s, OUTLINE, int(cx) - 5, 20, 12, h - 48)
    fill(s, MARBLE[3], int(cx) - 4, 20, 4, h - 48)
    fill(s, MARBLE[2], int(cx), 20, 6, h - 48)
    for x, y in ellipse_pixels(cx, 22, 17, 6):
        s.set_at((x, y), MARBLE[1] if y > 23 else MARBLE[4])
    for side in (-1, 1):  # water falling from the bowl
        for n in range(26):
            x = cx + side * (6 + n * 0.62)
            y = 8 + (n - 7) ** 2 * 0.11
            if (n + f) % 4:
                fill(s, (196, 220, 232), int(x), int(y), 2, 3)


tiles.MAKERS.update({
    "chasm": chasm, "cliff_pine": cliff_pine, "stars": stars, "furrow": furrow, "campfire": campfire,
    "golden_bridge": golden_bridge,
    "gold_line": gold_line, "ash": ash, "bars": bars,
    "tent": _picture(_tent, _under, over=10), "log": _picture(_log, _under),
    "ruin": _picture(_ruin, _under, over=14), "mast": _picture(_mast, _under, over=20),
    "fountain": _picture(_fountain, _under, over=20),
})
tiles.WHOLE_MAP |= {"stars", "campfire", "tent", "log", "ruin", "mast", "bars", "fountain", "golden_bridge",
                    "gold_line"}
tiles.ANIMATED |= {"campfire", "fountain", "golden_bridge", "gold_line"}
interiors.LIGHTS["campfire"] = (interiors.WARM, 230)
