"""Tiles for the dwarven cities, Qantan and Fenitas: cobbles, stone houses, the market, and what the shops keep.

These join the others in `tiles.MAKERS`, drawn the same way (see tiles.py and interiors.py).
"""
import pygame

from game.engine import interiors, tiles
from game.engine.interiors import BONE, COAL, EMBER, OAK, _flames, _floor, _picture, _wall
from game.engine.pixel import OUTLINE, ellipse_pixels, fill, outline, rnd
from game.engine.tiles import BARK, GLOW, IRON, SLATE, T, _hash, _put

COBBLE = [(28, 28, 36), (46, 46, 54), (62, 61, 68), (78, 76, 80), (98, 95, 96)]
BLOCK = [(34, 32, 40), (58, 55, 62), (82, 78, 82), (104, 99, 98), (130, 124, 118)]
CLOTHS = {"red": [(70, 26, 28), (116, 44, 40), (152, 70, 54), (190, 170, 140)],
          "green": [(26, 48, 42), (42, 78, 62), (66, 106, 78), (190, 176, 144)]}
STRAW = [(66, 50, 32), (104, 82, 46), (142, 114, 62), (176, 146, 84)]
FRONT = {"house_front", "house_door", "house_dark"}


def cobble(s, c):
    wx0, wy0 = c.x * T, c.y * T
    for y in range(T):
        for x in range(T):
            wx, wy = wx0 + x, wy0 + y
            row, k = wy // 8, wy % 8
            q = wx + row % 2 * 5 + int(4 * _hash(row, 0, 320))
            n, e = q // 11, q % 11
            tone = _hash(n, row, 321)
            i = 3 if tone > 0.7 else 1 if tone < 0.22 else 2
            if k == 7 or e == 10 or (k in (0, 6) and e in (0, 9)):
                i = 0
            elif k == 0 or e == 0:
                i = min(4, i + 1)
            s.set_at((x, y), COBBLE[i])
    interiors._floor_shadow(s, c)


# ------------------------------------------------------------------ houses

def _blocks(o, w, y0, y1, seed):
    for y in range(y0, y1):
        row, k = y // 11, y % 11
        for x in range(w):
            q = x + row % 2 * 12 + int(8 * _hash(row, seed, 322))
            n, e = q // 24, q % 24
            tone = _hash(n, row, 323 + seed)
            i = 3 if tone > 0.75 else 1 if tone < 0.25 else 2
            if k == 10 or e == 23:
                i = 0
            elif k == 0 or e == 0:
                i = min(4, i + 1)
            elif _hash(x, y, 324) < 0.06:
                i -= 1
            o.set_at((x, y), BLOCK[max(0, i)])


def _house(lit):
    def paint(s, w, h, f):
        """A front of squared blocks, low and heavy, with small deep windows."""
        _blocks(s, w, 0, h, w // T)
        fill(s, OUTLINE, 0, 0, 1, h)
        fill(s, OUTLINE, w - 1, 0, 1, h)
        for x in range(w):  # the eave's shadow, and street dirt splashed up the foot
            for y in range(7):
                if y < 5 or (x + y) % 2:
                    s.set_at((x, y), BLOCK[0])
            for y in range(h - 2 - int(6 * _hash(x // 3, 0, 325)), h):
                s.set_at((x, y), BLOCK[0] if (x + y) % 2 else BLOCK[1])
        for y in range(h - 25, 0, -T):
            for x in range(T // 2, w, 2 * T):
                fill(s, OUTLINE, x - 7, y - 1, 14, 16)
                fill(s, BLOCK[4], x - 8, y - 3, 16, 2)
                fill(s, BLOCK[3], x - 8, y + 15, 16, 2)
                glass = GLOW[1] if lit else (22, 24, 34)
                fill(s, glass, x - 5, y + 1, 10, 12)
                if lit:
                    fill(s, GLOW[2], x - 4, y + 5, 5, 7)
                fill(s, IRON[1], x - 1, y + 1, 1, 12)
                fill(s, IRON[1], x - 5, y + 6, 10, 1)
                if not lit and x // T % 4 == 0:  # boarded over
                    pygame.draw.line(s, BARK[3], (x - 8, y + 3), (x + 7, y + 10), 3)
                    pygame.draw.line(s, BARK[1], (x - 8, y + 5), (x + 7, y + 12), 1)
    return paint


def _nothing(s, c):
    """Under a picture that fills its tiles."""


_lit_front = _picture(_house(True), _nothing, names=FRONT)


def house_door(s, c):
    _lit_front(s, c)
    fill(s, OUTLINE, 5, 2, 22, 30)
    fill(s, BLOCK[4], 5, 1, 22, 2)
    for x in range(7, 25):
        for y in range(5, T):
            s.set_at((x, y), OAK[1 if x % 6 == 0 else 3 if x % 6 == 1 else 2])
    for y in (9, 22):
        fill(s, IRON[1], 7, y, 18, 3)
        fill(s, IRON[2], 7, y, 18, 1)
    fill(s, GLOW[2], 21, 16, 2, 3)
    fill(s, OUTLINE, 15, 5, 2, 5)


def _roof(s, w, h, f):
    """Slates, heavy and low, the ridge along the top."""
    for y in range(h):
        row, k = y // 7, y % 7
        for x in range(w):
            q = x + row % 2 * 5
            n, e = q // 10, q % 10
            tone = _hash(n, row, 330)
            i = (3 if tone > 0.7 else 1 if tone < 0.25 else 2) - (y > h * 0.7)
            if k == 6 or e == 9:
                i = 0
            elif k == 0:
                i += 1
            if y < 4:
                i = 4 if y == 1 else 2
            s.set_at((x, y), SLATE[max(0, min(4, i))])
    for x, y0, y1 in ((0, 0, h), (w - 1, 0, h)):
        fill(s, OUTLINE, x, y0, 1, y1)
    fill(s, OUTLINE, 0, 0, w, 1)
    fill(s, OUTLINE, 0, h - 2, w, 2)
    if w >= 3 * T:  # a squat chimney
        interiors._slab(s, BLOCK, w - 34, 4, 16, 20)
        fill(s, COAL[0], w - 31, 6, 10, 4)


# ------------------------------------------------------------------ street

def _stall(color):
    def paint(s, w, h, f):
        """A market stall: a striped awning over a counter of metal goods."""
        ramp, r = CLOTHS[color], rnd("stall", color, w)
        fill(s, OAK[0], 2, 14, 3, h - 16)
        fill(s, OAK[0], w - 5, 14, 3, h - 16)
        interiors._slab(s, OAK, 1, h - 20, w - 2, 18)
        for x in range(6, w - 8, 7):  # pots, blades, buckles
            tone = r.choice((IRON[2], (150, 120, 66), (150, 152, 162), (128, 74, 50)))
            tall = r.randint(3, 7)
            fill(s, OUTLINE, x - 1, h - 20 - tall, 6, tall + 1)
            fill(s, tone, x, h - 19 - tall, 4, tall)
            fill(s, tuple(min(255, v + 50) for v in tone), x, h - 19 - tall, 1, tall)
        for x in range(w):
            band = x // 8 % 2
            drop = 19 + (3 if x % 8 in (0, 7) else 5)
            for y in range(1, drop):
                i = 3 if band else (2 if y < 8 else 1)
                col = ramp[i] if y < 14 else tuple(v * 3 // 4 for v in ramp[i])
                s.set_at((x, y), OUTLINE if y in (1, drop - 1) or x in (0, w - 1) else col)
    return paint


def _lamp(s, w, h, f):
    fill(s, OUTLINE, 14, 14, 5, h - 18)
    fill(s, IRON[2], 15, 14, 1, h - 18)
    fill(s, IRON[1], 16, 14, 2, h - 18)
    interiors._slab(s, SLATE, 11, h - 7, 11, 5)
    fill(s, OUTLINE, 10, 0, 13, 15)
    fill(s, GLOW[2], 12, 3, 9, 9)
    fill(s, GLOW[4], 14, 5, 5, 6)
    fill(s, IRON[1], 16, 2, 1, 11)


def _rubbish(s, w, h, f):
    r = rnd("rubbish", w)
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    for _ in range(26 * (w // T)):
        x = r.gauss(w / 2, w / 6)
        y = r.uniform(h * 0.35 + abs(x - w / 2) * 0.5, h - 5)
        tone = r.choice((COAL[2], BARK[2], BARK[3], (92, 84, 70), (70, 76, 62), (108, 98, 84)))
        pygame.draw.rect(o, tone, (int(x) - 4, int(y) - 3, r.randint(4, 10), r.randint(3, 6)))
    s.blit(outline(o), (0, 0))


def _blaze(s, w, h, f):
    """A house front with the fire inside it."""
    _blocks(s, w, 0, h, w // T)
    s.fill((120, 90, 84), special_flags=pygame.BLEND_RGB_MULT)
    for n, x in enumerate(range(T // 2, w, T)):
        fill(s, OUTLINE, x - 8, h - 28, 16, 22)
        fill(s, EMBER[2], x - 6, h - 26, 12, 20)
        _flames(s, x, h - 8, 14, 40, (f + n) % 4, n)


# ------------------------------------------------------------------- shops

def _hay(s, w, h, f):
    r = rnd("hay", w, h)
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    for x, y in ellipse_pixels(w / 2, h - 13, w / 2 - 3, 11):
        o.set_at((x, y), STRAW[1 + (y < h - 14)])
    for _ in range(40 * w // T):
        x, y = r.randrange(4, w - 5), r.randrange(h - 22, h - 4)
        if o.get_at((x, y))[3]:
            pygame.draw.line(o, STRAW[r.choice((0, 2, 3))], (x, y), (x + r.randint(-4, 4), y + r.randint(-3, 3)))
    s.blit(outline(o), (0, 0))


def _rail(s, w, h, f):
    for y in (8, 19):
        fill(s, OUTLINE, 0, y - 1, w, 7)
        fill(s, OAK[3], 0, y, w, 2)
        fill(s, OAK[2], 0, y + 2, w, 3)
    for x in range(0, w, T):
        interiors._slab(s, OAK, x + 1, 3, 7, h - 5)


def _pot(s, w, h, f):
    """A black pot two feet across, with foam on whatever is in it."""
    _flames(s, 16, h - 2, 16, 9, f)
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    for x, y in ellipse_pixels(16, h - 14, 12, 10):
        o.set_at((x, y), COAL[2 if x < 12 else 1])
    for x, y in ellipse_pixels(16, h - 21, 11, 4):
        o.set_at((x, y), COAL[3])
    for x, y in ellipse_pixels(16, h - 21, 9, 3):
        o.set_at((x, y), (150, 160, 128) if _hash(x // 2 + f, y, 340) > 0.35 else (92, 104, 82))
    s.blit(outline(o), (0, 0))


def _skulls(s, w, h, f):
    """Shelves of jars and bones."""
    r = rnd("skulls", w)
    interiors._slab(s, OAK, 2, 4, w - 4, h - 8)
    for y in range(24, h - 6, 19):
        fill(s, COAL[0], 5, y - 15, w - 10, 16)
        for x in range(8, w - 12, 12):
            if r.random() < 0.45:
                fill(s, BONE[2], x, y - 8, 8, 6)
                fill(s, BONE[3], x + 1, y - 9, 5, 2)
                fill(s, BONE[1], x + 2, y - 2, 5, 2)
                fill(s, OUTLINE, x + 1, y - 6, 2, 2)
                fill(s, OUTLINE, x + 5, y - 6, 2, 2)
            else:
                tone = r.choice(((70, 96, 72), (108, 60, 58), (94, 86, 50)))
                fill(s, (46, 54, 58), x, y - 11, 7, 11)
                fill(s, tone, x + 1, y - 7, 5, 6)
                fill(s, (150, 160, 156), x + 1, y - 9, 1, 6)
        fill(s, OAK[3], 4, y, w - 8, 2)


def _armour_stand(s, w, h, f):
    steel = interiors.FLAG
    o = pygame.Surface((w, h), pygame.SRCALPHA)
    fill(o, OAK[2], 15, 10, 3, h - 14)
    fill(o, OAK[1], 8, h - 6, 17, 3)
    for x, y in ellipse_pixels(16, h - 24, 9, 12):
        o.set_at((x, y), steel[4 if x < 12 else 3 if x < 18 else 2])
    for x, y in ellipse_pixels(16, h - 41, 5, 6):
        o.set_at((x, y), steel[4 if x < 15 else 2])
    fill(o, OUTLINE, 13, h - 41, 7, 2)
    for x in (7, 25):
        for px, py in ellipse_pixels(x, h - 31, 4, 4):
            _put(o, px, py, steel[3])
    s.blit(outline(o), (0, 0))


def _slates(s, c):
    """A rooftop to walk on."""
    for y in range(T):
        for x in range(T):
            wy = c.y * T + y
            row, k = wy // 9, wy % 9
            q = c.x * T + x + row % 2 * 7
            tone = _hash(q // 14, row, 341)
            i = 0 if k == 8 or q % 14 == 13 else 3 if k == 0 else 2 if tone > 0.3 else 1
            s.set_at((x, y), SLATE[i])


interiors.FLOORS.add("cobble")
interiors.FLOOR_MAKERS["cobble"] = cobble
tiles.MAKERS.update({
    "cobble": cobble, "slates": _slates,
    "house_front": _lit_front, "house_door": house_door,
    "house_dark": _picture(_house(False), _nothing, names=FRONT), "house_roof": _picture(_roof, _nothing),
    "stall_red": _picture(_stall("red"), _floor, over=16), "stall_green": _picture(_stall("green"), _floor, over=16),
    "street_lamp": _picture(_lamp, _floor, over=18), "rubbish": _picture(_rubbish, _floor),
    "blaze": _picture(_blaze, _nothing),
    "hay": _picture(_hay, _floor), "rail": _picture(_rail, _floor), "pot": _picture(_pot, _floor),
    "skull_shelf": _picture(_skulls, _wall), "armour_stand": _picture(_armour_stand, _floor, over=18),
})
tiles.WHOLE_MAP |= {"house_front", "house_door", "house_dark", "house_roof", "stall_red", "stall_green", "street_lamp",
                    "rubbish", "blaze", "hay", "rail", "pot", "skull_shelf", "armour_stand", "cobble"}
tiles.ANIMATED |= {"blaze", "pot"}
interiors.LIGHTS.update({"pot": (interiors.WARM, 120), "street_lamp": (interiors.WARM, 150),
                         "house_front": (interiors.WARM, 110), "blaze": (interiors.WARM, 330)})
