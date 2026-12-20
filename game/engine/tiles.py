"""Tile art, drawn in code until a PNG replaces it.

Each tile is drawn knowing its neighbours (a `Ctx`), so edges join up:
roads blend into snow, the sea foams against the shore, roofs get a snowy
ridge on top and an eave at the bottom, walls get corner posts and windows.
Tall things (pines) also return a "front" piece, drawn over characters.

A PNG at assets/tiles/<name>.png (32x32) replaces a tile entirely.
"""
import pygame

from game import settings
from game.engine.pixel import OUTLINE, dither, ellipse_pixels, fill, outline, rnd

T = settings.TILE
WATER_FRAMES = 4

# Palettes, darkest to lightest. Shadows lean blue, highlights lean warm.
SNOW = [(132, 150, 196), (176, 192, 228), (214, 226, 244), (238, 244, 252), (255, 255, 255)]
ICE = [(64, 118, 168), (104, 166, 206), (150, 204, 232), (198, 232, 246), (240, 252, 255)]
WATER = [(14, 30, 66), (22, 50, 98), (34, 76, 132), (58, 112, 168), (120, 170, 214), (210, 232, 248)]
PATH = [(96, 84, 86), (132, 118, 112), (164, 150, 138), (192, 180, 166), (214, 206, 194)]
PINE = [(10, 30, 38), (18, 52, 54), (30, 78, 66), (50, 108, 82), (84, 140, 100)]
BARK = [(44, 26, 28), (76, 46, 38), (110, 72, 50)]
ROCK = [(46, 48, 70), (74, 80, 104), (110, 118, 142), (152, 160, 184)]
LOG = [(58, 34, 30), (92, 58, 42), (126, 84, 56), (160, 114, 74), (190, 148, 100)]
ROOF = [(62, 20, 32), (100, 34, 42), (138, 52, 52), (170, 80, 66)]
SLATE = [(34, 38, 62), (54, 62, 92), (78, 90, 124), (108, 122, 156)]
PLASTER = [(138, 136, 158), (184, 182, 198), (218, 216, 222), (240, 238, 236)]
STONE = [(62, 62, 82), (96, 96, 116), (132, 132, 148)]
GLOW = [(120, 60, 24), (210, 140, 50), (250, 204, 104), (255, 240, 180)]
GLASS = [(40, 60, 140), (170, 40, 50), (220, 180, 60), (60, 140, 90)]
GOLD = [(120, 80, 20), (200, 150, 40), (250, 220, 110)]

SOLID_TALL = {"wall", "chapel", "door", "chapel_door", "pine", "rock"}
BUILDING = {"wall", "chapel", "door", "chapel_door", "roof"}


class Ctx:
    """Where a tile sits: its map position and what is around it."""

    def __init__(self, grid, x, y, frame=0):
        self.grid, self.x, self.y, self.frame = grid, x, y, frame
        self.name = grid[y][x]

    def n(self, dx, dy):
        x, y = self.x + dx, self.y + dy
        if 0 <= y < len(self.grid) and 0 <= x < len(self.grid[0]):
            return self.grid[y][x]
        return None

    def same(self, dx, dy, names=None):
        other = self.n(dx, dy)
        if other is None:
            return True  # the map edge continues whatever is at the edge
        return other in names if names else other == self.name

    @property
    def variant(self):
        return (self.x * 7 + self.y * 13 + (self.x * self.y) % 5) % 4

    def key(self):
        around = tuple(self.n(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
        frame = self.frame if self.name == "water" else 0
        if self.name in ("roof", "wall", "chapel", "door", "chapel_door"):
            # Buildings look at their whole column (chimney, chapel cross).
            return (self.name, around, self.x, self.y)
        return (self.name, around, self.variant, frame)


def _surf():
    return pygame.Surface((T, T), pygame.SRCALPHA)


# ------------------------------------------------------------------ ground

def snow(s, c, seed="snow"):
    r = rnd(seed, c.variant)
    s.fill(SNOW[2])
    # Soft wind-blown ridges in the lighter shade, dithered at the edges.
    for _ in range(3):
        cx, cy = r.randrange(T), r.randrange(T)
        w = r.randint(6, 12)
        for x in range(cx - w, cx + w):
            xx = x % T
            s.set_at((xx, cy % T), SNOW[3])
            if x % 2 == 0:
                s.set_at((xx, (cy + 1) % T), SNOW[1] if r.random() < 0.3 else SNOW[3])
    for _ in range(5):
        s.set_at((r.randrange(T), r.randrange(T)), SNOW[1])
    for _ in range(3):
        s.set_at((r.randrange(T), r.randrange(T)), SNOW[4])
    # Shadow cast by a tall thing to the north.
    if c.n(0, -1) in SOLID_TALL:
        fill(s, SNOW[1], 0, 0, T, 3)
        dither(s, SNOW[1], (0, 3, T, 3))


def drift(s, c):
    """Deep snow with dead grass poking through: wild battles happen here."""
    snow(s, c, "drift")
    r = rnd("drift", c.variant)
    spots = [(7, 9), (22, 7), (14, 22), (27, 24), (3, 25)]
    for i, (x, y) in enumerate(spots):
        if i == 4 and c.variant % 2:
            continue
        # The mound.
        for px, py in ellipse_pixels(x, y, 6, 3):
            if 0 <= px < T and 0 <= py < T:
                s.set_at((px, py), SNOW[3] if py <= y else SNOW[2])
        fill(s, SNOW[1], x - 5, y + 3, 11, 1)
        dither(s, SNOW[0], (x - 4, y + 3, 9, 1))
        # Frozen grass blades.
        for b in range(4):
            bx = x - 4 + b * 3 + r.randint(0, 1)
            h = r.randint(4, 7)
            color = (126, 112, 70) if b % 2 else (90, 98, 64)
            for k in range(h):
                lean = (k // 3) * (1 if b % 2 else -1)
                if 0 <= bx + lean < T and 0 <= y - k < T:
                    s.set_at((bx + lean, y - k), color)
            if 0 <= y - h < T:
                s.set_at((bx, y - h + 1), (176, 160, 104))


def path(s, c):
    r = rnd("path", c.variant)
    s.fill(PATH[2])
    for _ in range(40):
        s.set_at((r.randrange(T), r.randrange(T)), r.choice((PATH[1], PATH[3])))
    for _ in range(4):  # pebbles
        x, y = r.randrange(2, T - 3), r.randrange(2, T - 3)
        fill(s, PATH[0], x, y + 1, 3, 1)
        fill(s, PATH[1], x, y, 3, 1)
        s.set_at((x, y), PATH[4])
    # Wheel ruts along the road's direction.
    horizontal = not (c.same(0, -1, ("path",)) and c.same(0, 1, ("path",)))
    if horizontal:
        fill(s, PATH[1], 0, 10, T, 1)
        fill(s, PATH[1], 0, 21, T, 1)
    else:
        fill(s, PATH[1], 10, 0, 1, T)
        fill(s, PATH[1], 21, 0, 1, T)
    # Snow banks where the road meets snow.
    road = ("path", "door", "chapel_door", "pier", "ice")
    edges = {"up": not c.same(0, -1, road), "down": not c.same(0, 1, road),
             "left": not c.same(-1, 0, road), "right": not c.same(1, 0, road)}
    for side, on in edges.items():
        if not on:
            continue
        for i in range(T):
            depth = 3 + (r.randint(0, 2) if i % 5 else 0)
            for d in range(depth):
                px, py = {"up": (i, d), "down": (i, T - 1 - d), "left": (d, i), "right": (T - 1 - d, i)}[side]
                color = SNOW[3] if d < depth - 1 else SNOW[1]
                if d == depth - 1 and (i % 2):
                    color = PATH[3]
                s.set_at((px, py), color)


def ice(s, c):
    r = rnd("ice", c.variant)
    s.fill(ICE[2])
    # Diagonal glints, a nod to the striped ice tile drawn in Pixil.
    for k in range(-T, T, 12):
        off = k + r.randint(0, 3)
        for i in range(T):
            x, y = i, i + off
            if 0 <= y < T and (i // 3) % 3 != 2:
                s.set_at((x, y), ICE[3])
                if 0 <= y + 1 < T:
                    s.set_at((x, y + 1), ICE[3] if i % 2 else ICE[2])
    # A crack.
    x, y = r.randrange(4, 28), r.randrange(4, 12)
    for _ in range(10):
        if 0 <= x < T and 0 <= y < T:
            s.set_at((x, y), ICE[1])
        x += r.choice((-1, 0, 1))
        y += 1
    s.set_at((r.randrange(T), r.randrange(T)), ICE[4])
    # Snow lying on the ice where it meets snow above.
    if c.n(0, -1) in ("snow", "drift", "path", None) or c.n(0, -1) in SOLID_TALL:
        for i in range(T):
            depth = 2 + (i * 7 + c.x) % 3
            fill(s, SNOW[3], i, 0, 1, depth)
            s.set_at((i, depth), SNOW[1] if i % 2 else ICE[1])
    # The ice shelf's edge where it drops to open water.
    if c.n(0, 1) == "water":
        fill(s, ICE[1], 0, T - 6, T, 2)
        fill(s, ICE[0], 0, T - 4, T, 3)
        fill(s, OUTLINE, 0, T - 1, T, 1)
        for i in range(0, T, 4):  # icicles
            s.set_at((i + 1, T - 4), ICE[3])
            s.set_at((i + 1, T - 3), ICE[3])


def water(s, c):
    f = c.frame
    s.fill(WATER[2])
    r = rnd("water", c.variant)
    # Darker swells in diagonal bands.
    for y in range(T):
        for x in range(T):
            if ((x + y * 2 + c.x * 5 + c.y * 3) // 6) % 4 == 0 and (x + y) % 2 == 0:
                s.set_at((x, y), WATER[1])
    # Wave crests that drift with the frame.
    for i in range(4):
        wx = (r.randrange(T) + f * 2 + i * 9) % T
        wy = (r.randrange(T) + i * 8) % T
        fill(s, WATER[3], wx, wy, 5, 1)
        fill(s, WATER[4], wx + 1, wy, 2, 1)
        fill(s, WATER[1], wx + 1, wy + 1, 4, 1)
    if (f + c.variant) % WATER_FRAMES == 0:
        s.set_at((r.randrange(T), r.randrange(T)), WATER[5])
    # Shoreline: shadow under the bank, then animated foam.
    land = lambda n: n is not None and n != "water"  # noqa: E731
    if land(c.n(0, -1)):
        fill(s, WATER[0], 0, 0, T, 3)
        dither(s, WATER[1], (0, 3, T, 2))
        for x in range(T):
            if (x + f) % 6 < 4:
                s.set_at((x, 4 + ((x // 3 + f) % 2)), WATER[5])
            if (x + f) % 3 == 0:
                s.set_at((x, 6), WATER[4])
    for dx, xs in ((-1, range(0, 3)), (1, range(T - 3, T))):
        n = c.n(dx, 0)
        if n == "pier":
            for x in xs:
                fill(s, WATER[0], x, 0, 1, T)
        elif land(n):
            for y in range(T):
                if (y + f) % 5 < 3:
                    s.set_at((xs[1], y), WATER[5])


# ------------------------------------------------------------- tall things

def _pine_full(c):
    """A whole pine on a 32x64 canvas: the lower half is the tile, the upper half overhangs."""
    r = rnd("pine", c.variant)
    s = pygame.Surface((T, T * 2), pygame.SRCALPHA)
    base = T * 2 - 4
    fill(s, BARK[1], 14, base - 10, 4, 10)
    fill(s, BARK[2], 14, base - 10, 1, 10)
    fill(s, BARK[0], 17, base - 10, 1, 10)
    tiers = 4
    top = 8 + r.randint(0, 6)
    for i in range(tiers):
        t = i / (tiers - 1)
        y_top = int(top + t * (base - 22 - top))
        y_bot = y_top + 16 + i * 2
        half = int(5 + t * 10) + r.randint(0, 1)
        for y in range(y_top, y_bot):
            span = int(half * (y - y_top) / (y_bot - y_top)) + 1
            for x in range(16 - span, 16 + span):
                if x < 0 or x >= T:
                    continue
                color = PINE[2]
                if x >= 16 + span // 3:
                    color = PINE[1]
                if x < 16 - span + 2:
                    color = PINE[3]
                if y >= y_bot - 2:
                    color = PINE[0] if x >= 16 else PINE[1]
                s.set_at((x, y), color)
            # Snow lying on the upper side of each tier.
        for x in range(16 - half, 16 + 2):
            y = y_top + int((16 + 2 - x) * (y_bot - y_top) / max(1, half + 2) * 0.9) - 1
            snow_y = y_top + int((16 - x) * (y_bot - y_top - 2) / max(1, half)) if x < 16 else y_top
            for k in range(2):
                if 0 <= x < T and 0 <= snow_y + k < base:
                    s.set_at((x, snow_y + k), SNOW[3] if k == 0 else SNOW[2])
        s.set_at((16, y_top - 1), SNOW[4])
    return outline(s)


def pine(s, c):
    snow(s, c, "pine-ground")
    sh = pygame.Surface((T, 10), pygame.SRCALPHA)
    for x, y in ellipse_pixels(16, 5, 12, 4):
        if (x + y) % 2 == 0 or abs(x - 16) < 8:
            sh.set_at((x, y), (*SNOW[1], 255))
    s.blit(sh, (0, T - 10))
    full = _pine_full(c)
    s.blit(full, (0, -T))
    return full.subsurface((0, 0, T, T)).copy()  # the part above, drawn in front


def rock(s, c):
    snow(s, c, "rock-ground")
    r = rnd("rock", c.variant)
    b = pygame.Surface((T, T), pygame.SRCALPHA)
    w, h = 22 + r.randint(-2, 2), 16 + r.randint(-2, 2)
    x0, y0 = 16 - w // 2, 27 - h
    for x, y in ellipse_pixels(16, y0 + h / 2, w / 2, h / 2):
        rel = (x - x0) / w + (y - y0) / h
        b.set_at((x, y), ROCK[3] if rel < 0.55 else ROCK[2] if rel < 1.0 else ROCK[1])
    fill(b, ROCK[0], x0 + 4, y0 + h - 2, w - 8, 2)
    for x in range(x0 + 3, x0 + w - 3):  # snow cap
        depth = 3 + (x % 3 == 0)
        for k in range(depth):
            y = y0 + 1 + k + abs(x - 16) // 5
            if b.get_at((x, y))[3]:
                b.set_at((x, y), SNOW[4] if k == 0 else SNOW[3])
    for x, y in ellipse_pixels(16, 28, 12, 2):
        s.set_at((x, y), SNOW[1])
    s.blit(outline(b), (0, 0))


# ---------------------------------------------------------------- buildings

def _below(c, names):
    """The first non-roof tile below this one in the same column."""
    for dy in range(1, 6):
        n = c.n(0, dy)
        if n != "roof":
            return n, dy
    return None, 0


def roof(s, c):
    under, depth = _below(c, None)
    chapel = under in ("chapel", "chapel_door")
    pal = SLATE if chapel else ROOF
    top = c.n(0, -1) != "roof"
    bottom = c.n(0, 1) != "roof"
    left = c.n(-1, 0) != "roof"
    right = c.n(1, 0) != "roof"
    s.fill(pal[2])
    # Shingle courses.
    for row, y in enumerate(range(0, T, 6)):
        fill(s, pal[3], 0, y, T, 1)
        fill(s, pal[1], 0, y + 4, T, 1)
        fill(s, pal[0], 0, y + 5, T, 1)
        for x in range((row % 2) * 4 + c.x * 8 % 8, T, 8):
            fill(s, pal[1], x, y + 1, 1, 4)
    # Patches of snow on the slope.
    r = rnd("roof", c.x, c.y)
    for _ in range(2):
        x, y = r.randrange(0, T - 8), r.randrange(8, T - 6)
        fill(s, SNOW[3], x, y, r.randint(4, 8), 2)
        fill(s, SNOW[1], x + 1, y + 2, 4, 1)
    if top:  # a thick snow cap along the ridge
        for x in range(T):
            depth = 9 + (x * 5 + c.x) % 3
            fill(s, SNOW[3], x, 0, 1, depth)
            fill(s, SNOW[4], x, 0, 1, 2)
            s.set_at((x, depth), SNOW[1])
            if x % 2:
                s.set_at((x, depth + 1), SNOW[1])
        if not chapel and not left and not right and (c.x * 3 + c.y) % 4 == 1:
            # Chimney with a wisp of snow on top.
            fill(s, STONE[1], 10, 0, 8, 12)
            fill(s, STONE[2], 10, 0, 2, 12)
            fill(s, STONE[0], 16, 0, 2, 12)
            fill(s, OUTLINE, 9, 0, 1, 12)
            fill(s, OUTLINE, 18, 0, 1, 12)
            fill(s, SNOW[4], 9, 0, 10, 2)
    if chapel and top:
        door_below = any(c.n(0, dy) == "chapel_door" for dy in range(1, 6))
        if door_below:  # a gold cross on the chapel's ridge
            fill(s, OUTLINE, 14, 0, 5, 14)
            fill(s, OUTLINE, 11, 3, 11, 5)
            fill(s, GOLD[1], 15, 1, 3, 12)
            fill(s, GOLD[1], 12, 4, 9, 3)
            fill(s, GOLD[2], 15, 1, 1, 12)
            fill(s, GOLD[2], 12, 4, 9, 1)
    if bottom:  # the eave: a fascia board and a dark gap beneath
        fill(s, LOG[2], 0, T - 6, T, 3)
        fill(s, LOG[3], 0, T - 6, T, 1)
        fill(s, OUTLINE, 0, T - 3, T, 3)
        for x in range(2, T, 5):  # icicles
            fill(s, ICE[3], x, T - 3, 1, 2 + x % 3)
    if left:
        fill(s, LOG[2], 0, 0, 3, T)
        fill(s, OUTLINE, 0, 0, 1, T)
    if right:
        fill(s, LOG[1], T - 3, 0, 3, T)
        fill(s, OUTLINE, T - 1, 0, 1, T)


def _wall_base(s, c, plaster):
    if plaster:
        s.fill(PLASTER[2])
        r = rnd("plaster", c.x)
        for _ in range(12):
            s.set_at((r.randrange(T), r.randrange(T)), PLASTER[1])
        # Stone quoins at the corners.
        for side, x in (("left", 0), ("right", T - 6)):
            if c.n(-1 if side == "left" else 1, 0) not in ("chapel", "chapel_door"):
                for y in range(0, T, 6):
                    w = 6 if (y // 6) % 2 else 4
                    xx = x if side == "left" else T - w
                    fill(s, STONE[2], xx, y, w, 5)
                    fill(s, STONE[0], xx, y + 5, w, 1)
    else:
        for y in range(0, T, 8):  # stacked logs
            fill(s, LOG[2], 0, y, T, 8)
            fill(s, LOG[3], 0, y + 1, T, 1)
            fill(s, LOG[1], 0, y + 6, T, 1)
            fill(s, LOG[0], 0, y + 7, T, 1)
            r = rnd("log", c.x, y)
            for _ in range(3):
                fill(s, LOG[1], r.randrange(T - 4), y + r.randint(2, 4), r.randint(2, 4), 1)
        for side in (-1, 1):  # round log ends at the corners
            if c.n(side, 0) not in ("wall", "door"):
                x = 0 if side < 0 else T - 6
                for y in range(0, T, 8):
                    for px, py in ellipse_pixels(x + 3, y + 4, 3, 3.5):
                        if 0 <= px < T and 0 <= py < T:
                            s.set_at((px, py), LOG[4] if (px - x) + (py - y) < 6 else LOG[3])
                    s.set_at((x + 3, y + 4), LOG[1])
    # Shadow under the eave, foundation stones, and snow piled against the base.
    if c.n(0, -1) == "roof":
        fill(s, OUTLINE, 0, 0, T, 1)
        dither(s, (40, 28, 40), (0, 1, T, 3))
    fill(s, STONE[1], 0, T - 5, T, 5)
    for x in range(0, T, 8):
        fill(s, STONE[2], x + (c.x % 2) * 4, T - 5, 6, 1)
        fill(s, STONE[0], x + 6 + (c.x % 2) * 4, T - 5, 1, 5)
    for x in range(T):
        h = 2 + (x * 3 + c.x) % 3
        fill(s, SNOW[3], x, T - h, 1, h)


def _is_inner(c, names):
    return c.n(-1, 0) in names and c.n(1, 0) in names


def wall(s, c):
    _wall_base(s, c, plaster=False)
    if _is_inner(c, ("wall", "door")) and c.n(-1, 0) != "door" and c.n(1, 0) != "door" or (
            _is_inner(c, ("wall", "door")) and (c.x % 2 == 0)):
        # A shuttered window glowing with firelight.
        fill(s, OUTLINE, 7, 5, 18, 16)
        fill(s, GLOW[2], 9, 7, 14, 12)
        fill(s, GLOW[3], 9, 7, 6, 5)
        fill(s, GLOW[1], 9, 15, 14, 4)
        fill(s, LOG[0], 15, 7, 2, 12)
        fill(s, LOG[0], 9, 12, 14, 2)
        fill(s, LOG[1], 4, 5, 3, 16)   # shutters
        fill(s, LOG[1], 25, 5, 3, 16)
        fill(s, SNOW[4], 6, 21, 20, 2)  # snow on the sill
        fill(s, SNOW[1], 6, 23, 20, 1)


def chapel(s, c):
    _wall_base(s, c, plaster=True)
    if _is_inner(c, ("chapel", "chapel_door")) and c.n(-1, 0) != "chapel_door" and c.n(1, 0) != "chapel_door":
        # An arched window of stained glass.
        fill(s, OUTLINE, 10, 4, 12, 20)
        fill(s, OUTLINE, 11, 3, 10, 1)
        for y in range(5, 23):
            for x in range(11, 21):
                if y < 8 and abs(x - 15.5) > (y - 4) * 2:
                    continue
                s.set_at((x, y), GLASS[((x - 11) // 3 + (y - 5) // 4) % 4])
        fill(s, OUTLINE, 15, 5, 2, 18)
        fill(s, OUTLINE, 11, 13, 10, 1)
        fill(s, SNOW[4], 9, 24, 14, 2)


def door(s, c):
    _wall_base(s, c, plaster=False)
    fill(s, OUTLINE, 6, 3, 20, T - 3)
    fill(s, LOG[3], 7, 4, 18, 2)            # lintel
    for x in range(8, 24, 4):               # planks
        fill(s, LOG[1], x, 6, 4, T - 9)
        fill(s, LOG[2], x, 6, 1, T - 9)
    fill(s, LOG[0], 8, 14, 16, 1)
    fill(s, GOLD[1], 20, 17, 2, 2)
    fill(s, GOLD[2], 20, 17, 1, 1)
    fill(s, STONE[2], 4, T - 3, 24, 3)       # doorstep
    fill(s, STONE[0], 4, T - 1, 24, 1)
    # A lantern beside the door.
    fill(s, OUTLINE, 1, 6, 5, 7)
    fill(s, GLOW[2], 2, 7, 3, 5)
    fill(s, GLOW[3], 2, 7, 1, 2)


def chapel_door(s, c):
    _wall_base(s, c, plaster=True)
    for y in range(2, T - 2):
        for x in range(5, 27):
            if y < 9 and abs(x - 15.5) > 3 + (y - 2) * 1.7:
                continue
            edge = y < 9 and abs(x - 15.5) > 1.5 + (y - 2) * 1.7 or x in (5, 26)
            s.set_at((x, y), STONE[1] if edge else (LOG[1] if x != 15 and x != 16 else OUTLINE))
    fill(s, LOG[2], 8, 10, 1, T - 13)
    fill(s, LOG[2], 18, 10, 1, T - 13)
    fill(s, GOLD[1], 13, 18, 2, 2)
    fill(s, GOLD[1], 17, 18, 2, 2)
    fill(s, STONE[2], 3, T - 3, 26, 3)
    fill(s, STONE[0], 3, T - 1, 26, 1)


def pier(s, c):
    s.fill(LOG[2])
    for y in range(0, T, 6):  # boards across the pier
        fill(s, LOG[3], 0, y, T, 1)
        fill(s, LOG[1], 0, y + 4, T, 1)
        fill(s, OUTLINE, 0, y + 5, T, 1)
        r = rnd("pier", c.x, c.y, y)
        fill(s, LOG[1], r.randrange(4, 24), y + 2, 4, 1)
        s.set_at((2, y + 2), STONE[2])
        s.set_at((T - 3, y + 2), STONE[2])
    for x, n in ((0, c.n(-1, 0)), (T - 3, c.n(1, 0))):
        if n == "water":
            fill(s, LOG[0], x, 0, 3, T)
            fill(s, LOG[1], x + 1, 0, 1, T)
    if c.n(0, -1) not in ("pier",):
        fill(s, SNOW[3], 0, 0, T, 2)
    if c.n(0, 1) == "water":
        fill(s, LOG[0], 0, T - 3, T, 3)
        fill(s, OUTLINE, 0, T - 1, T, 1)
    # Snow lies at the edges of the boards.
    for y in range(1, T, 6):
        s.set_at((3, y), SNOW[3])
        s.set_at((T - 4, y + 2), SNOW[3])


def _missing(s, c):
    s.fill((255, 0, 255))
    fill(s, (0, 0, 0), 0, 0, T // 2, T // 2)
    fill(s, (0, 0, 0), T // 2, T // 2, T // 2, T // 2)


MAKERS = {
    "snow": snow, "drift": drift, "path": path, "ice": ice, "water": water,
    "pine": pine, "rock": rock, "roof": roof, "wall": wall, "chapel": chapel,
    "door": door, "chapel_door": chapel_door, "pier": pier,
}

_cache = {}
_png = {}


def _load_png(name):
    if name not in _png:
        path = settings.ASSETS / "tiles" / f"{name}.png"
        img = pygame.image.load(str(path)).convert_alpha() if path.exists() else None
        if img is not None and img.get_size() != (T, T):
            img = pygame.transform.scale(img, (T, T))
        _png[name] = img
    return _png[name]


def draw(c):
    """Returns (tile, front) for this spot: front is drawn over characters, or None."""
    png = _load_png(c.name)
    if png is not None:
        return png, None
    key = c.key()
    if key not in _cache:
        s = _surf()
        front = MAKERS.get(c.name, _missing)(s, c)
        _cache[key] = (s, front)
    return _cache[key]


def single(name):
    """A tile drawn on its own (for title screens and backdrops)."""
    return draw(Ctx([[name]], 0, 0))[0]
