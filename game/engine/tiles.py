"""Tile art, drawn in code until a PNG replaces it.

One master palette serves the whole village, so snow, sea, timber, roofs and
pines all sit in the same light: it comes from the upper left, shadows lean
blue-violet and highlights lean warm.

Each tile is drawn knowing its neighbours (a `Ctx`), and ground textures are
sampled in world coordinates, so the map reads as one painted scene: roads are
sunk into the snow with banks on either side, the frozen shore ends in an ice
shelf over a sea that deepens away from land, buildings cast shadows to the
lower right, roofs carry thick snow and drop icicles onto the wall below.
Tall things (pines, chimneys, the chapel's bell-cote, roof ridges) also return
a "front" piece, drawn over characters in the tile above.

A PNG at assets/tiles/<name>.png (32x32) replaces a tile entirely.
"""
import math

import pygame

from game import settings
from game.engine.pixel import OUTLINE, ellipse_pixels, fill, outline, rnd

T = settings.TILE
WATER_FRAMES = 4

# ------------------------------------------------------------ master palette
# Darkest to lightest. Every ramp shifts hue: shadows cool, highlights warm.
SNOW = [(62, 66, 90), (92, 100, 124), (116, 124, 146), (138, 146, 166), (162, 168, 186), (200, 206, 216)]
ROAD = [(52, 48, 56), (74, 70, 78), (94, 90, 98), (110, 106, 114), (130, 128, 136)]
DIRT = [(44, 36, 36), (64, 52, 48), (84, 70, 60)]
ICE = [(28, 40, 58), (44, 60, 80), (64, 84, 104), (88, 110, 128), (120, 140, 156), (168, 184, 196)]
SEA = [(8, 12, 22), (14, 22, 34), (22, 34, 50), (30, 46, 64), (40, 60, 78), (72, 92, 108), (120, 136, 150)]
LOG = [(30, 22, 24), (46, 34, 32), (62, 46, 40), (84, 64, 52), (110, 88, 68)]
LOG_SH = [(12, 12, 20), (20, 18, 28), (30, 26, 36), (40, 34, 42), (52, 44, 50)]
ENDGRAIN = [(70, 56, 46), (100, 82, 64), (128, 110, 86)]
TRIM = [(70, 66, 66), (110, 104, 96), (140, 132, 118)]
ROOF_RED = [(36, 18, 22), (56, 26, 26), (78, 36, 32), (100, 50, 40), (124, 70, 52)]
ROOF_MOSS = [(22, 28, 26), (32, 40, 34), (44, 54, 44), (60, 70, 56), (80, 88, 68)]
ROOF_PLUM = [(26, 22, 30), (38, 32, 42), (52, 44, 54), (68, 58, 66), (88, 76, 80)]
SLATE = [(22, 24, 34), (34, 38, 50), (48, 52, 66), (64, 70, 84), (86, 92, 106)]
STONE = [(30, 30, 40), (44, 46, 58), (62, 64, 78), (84, 86, 98), (108, 110, 120)]
PLASTER = [(76, 72, 76), (108, 102, 98), (136, 128, 116), (156, 148, 132), (178, 170, 152)]
PLASTER_SH = [(30, 28, 38), (46, 42, 52), (64, 60, 66)]
GLOW = [(120, 60, 30), (200, 120, 50), (240, 184, 96), (255, 224, 160), (255, 240, 200)]
GLASS = [(34, 40, 78), (110, 30, 36), (196, 140, 66), (40, 70, 58), (54, 62, 104)]
LEAD = (18, 16, 24)
GOLD = [(64, 50, 32), (96, 76, 46), (140, 112, 64), (180, 150, 90)]
IRON = [(18, 18, 26), (36, 36, 46), (58, 58, 68)]
PINE = [(8, 14, 16), (12, 22, 22), (18, 32, 28), (26, 44, 36), (38, 58, 46), (56, 74, 60)]
SPRUCE = [(8, 12, 18), (12, 20, 26), (18, 30, 34), (26, 40, 44), (38, 54, 56), (54, 70, 72)]
PINE_LINE = (6, 8, 12)
BARK = [(18, 14, 16), (32, 24, 24), (48, 36, 32), (66, 52, 42)]
ROCK = [(22, 22, 32), (36, 38, 50), (54, 56, 70), (76, 78, 92), (100, 104, 116)]
GRASS = [(36, 30, 28), (62, 52, 40), (90, 76, 52), (118, 102, 70), (146, 130, 94)]
SMOKE = [(70, 72, 84), (96, 98, 110), (120, 122, 132), (140, 142, 150)]

SOLID_TALL = {"wall", "chapel", "door", "chapel_door", "pine", "rock"}
BUILDING = {"wall", "chapel", "door", "chapel_door", "roof"}
WALLS = ("wall", "chapel", "door", "chapel_door")
ROADLIKE = ("path", "door", "chapel_door", "pier")
ANIMATED = {"water", "pirate_fire"}
AFLOAT = {"water", "pier"}  # tiles that the sea carries on under
FIRES = {"pirate_fire", "campfire"}  # they throw light outdoors
WHOLE_MAP = set()  # tiles whose picture depends on the whole map (see interiors.py)

P = 128           # ground textures repeat every 4 tiles, so tiles join seamlessly
K = math.tau / P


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
        frame = self.frame if self.name in ANIMATED else 0
        if self.name in WHOLE_MAP:
            return (self.name, self.x, self.y, frame, tuple(map(tuple, self.grid)))
        if self.name in BUILDING:
            # Buildings look at their whole row and column (chimney, cross, door).
            return (self.name, around, self.x, self.y)
        if self.name in ("snow", "path") and any(a in BUILDING for a in around):
            return (self.name, around, self.x, self.y)  # cast shadows depend on the building
        far = ()
        if self.name == "water":
            far = (self.n(0, -2), self.n(0, -3), self.n(-1, -1), self.n(1, -1))
        elif self.name in ("chasm", "cliff_pine"):
            far = (self.n(0, -2), self.n(0, -3))
        # Ground is sampled in world coordinates that repeat every 4 tiles.
        return (self.name, around, self.x % 4, self.y % 4, frame) + far


def _surf():
    return pygame.Surface((T, T), pygame.SRCALPHA)


def _hash(x, y, s=0):
    n = (x * 374761393 + y * 668265263 + s * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def _put(s, x, y, color):
    if 0 <= x < s.get_width() and 0 <= y < s.get_height():
        s.set_at((x, y), color)


# ------------------------------------------------------------ world textures
_tex = {}


def _snow_index():
    """A 128x128 grid of SNOW indices: soft wind-carved swells and ripples."""
    if "snow" in _tex:
        return _tex["snow"]

    def v(x, y):
        return (0.50 * math.sin(K * (x + 2 * y)) + 0.32 * math.sin(K * (3 * x - 2 * y) + 1.3)
                + 0.22 * math.sin(K * (-2 * x + 5 * y) + 0.4))

    vals = [[v(x, y) for x in range(P)] for y in range(P)]
    g = [[3] * P for _ in range(P)]
    for y in range(P):
        for x in range(P):
            a = vals[y][x]
            chk = (x + y) % 2 == 0
            i = 3
            if a > 0.95 or (a > 0.88 and chk):
                i = 4
            # A crisp blue line under each lit swell, like wind-cut sastrugi.
            above = vals[(y - 1) % P][(x - 1) % P]
            if above > 0.95 >= a and a > 0.78:
                i = 2
            g[y][x] = i
    # Little wind ripples: a lit lip with a cool shadow beneath.
    r = rnd("ripples")
    for _ in range(14):
        x0, y0, w = r.randrange(P), r.randrange(P), r.randint(3, 6)
        for k in range(w):
            g[y0 % P][(x0 + k) % P] = 4
            if 0 < k < w - 1:
                g[(y0 + 1) % P][(x0 + k + 1) % P] = 2
    for _ in range(18):  # glints
        g[r.randrange(P)][r.randrange(P)] = 5
    _tex["snow"] = g
    return g


def _snow_at(wx, wy, darker=0):
    i = _snow_index()[wy % P][wx % P] - darker
    return SNOW[max(i, 0)]


def _road_index():
    if "road" in _tex:
        return _tex["road"]
    g = [[2] * P for _ in range(P)]
    for y in range(P):
        for x in range(P):
            a = 0.6 * math.sin(K * (2 * x + 3 * y) + 0.7) + 0.4 * math.sin(K * (5 * x - 3 * y))
            chk = (x + y) % 2 == 0
            if a > 0.70 or (a > 0.55 and chk):
                g[y][x] = 3
    r = rnd("road")
    for _ in range(30):  # packed-snow sparkle and grit
        g[r.randrange(P)][r.randrange(P)] = r.choice((4, 4, -1))
    _tex["road"] = g
    return g


def _road_at(wx, wy):
    i = _road_index()[wy % P][wx % P]
    return DIRT[1] if i < 0 else ROAD[i]


def _ground(s, c, darker=0):
    """Plain snow, continuous with every neighbour."""
    g = _snow_index()
    wx0, wy0 = c.x * T, c.y * T
    for y in range(T):
        row = g[(wy0 + y) % P]
        for x in range(T):
            s.set_at((x, y), SNOW[max(row[(wx0 + x) % P] - darker, 0)])


def _shade_px(s, x, y, wx, wy, amount=1):
    """Darken a snow pixel in place, keeping its texture."""
    s.set_at((x, y), _snow_at(wx, wy, amount))


def _cast_shadows(s, c):
    """Shadows thrown onto the ground by buildings and tall things nearby.

    Light comes from the upper left, so a building's shadow is the building
    shifted 8 px right and 3 px down.
    """
    wx0, wy0 = c.x * T, c.y * T
    sx, sy = 9, 4

    def bld(dx, dy):
        return c.n(dx, dy) in BUILDING

    def roof_top(dx, dy):
        return c.n(dx, dy) == "roof" and c.n(dx, dy - 1) != "roof"

    for y in range(T):
        for x in range(T):
            shade = 0
            # Source pixel = this pixel shifted back toward the light.
            px, py = x - sx, y - sy
            dx, dy = (px // T), (py // T)
            if (dx, dy) != (0, 0) and bld(dx, dy):
                _lx, ly = px % T, py % T
                if not (roof_top(dx, dy) and ly < 3):
                    shade = 2
            if shade == 0 and y < 2 and c.n(0, -1) in WALLS:
                shade = 2  # contact shadow at the foot of the wall
            if shade:
                edge = (x - sx in (0, 1)) and c.n(-1, 0) in BUILDING
                if edge and (x + y) % 2:
                    continue
                _shade_px(s, x, y, wx0 + x, wy0 + y, shade)
    # Warm lamplight spilling onto the snow under a window.
    if c.n(0, -1) == "wall" and _has_window(Ctx(c.grid, c.x, c.y - 1)):
        for y in range(2, 9):
            for x in range(9 + y // 2, 23 - y // 2):
                if (x + y) % 2 == 0 or y < 4:
                    s.set_at((x, y), (176, 132, 84) if y < 5 else (140, 116, 96))


# ------------------------------------------------------------------- ground

def snow(s, c):
    _ground(s, c)
    _cast_shadows(s, c)


def _drift_clump(s, cx, cy, wx, wy, shade_snow):
    """A tall tuft of frozen grass poking out of deep snow."""
    h = _hash(wx, wy, 7)
    w = 5 + int(h * 2)
    # Shadow pooled to the lower right.
    for x, y in ellipse_pixels(cx + 2, cy + 1, w, 2.4):
        if 0 <= x < T and 0 <= y < T:
            s.set_at((x, y), SNOW[1] if abs(x - cx - 2) < w - 2 else SNOW[2])
    blades = [(-4, 7, -4), (-2, 10, -2), (0, 11, 0), (2, 10, 2), (4, 7, 4)]
    # Dark outline pass, then the blades themselves.
    for k, (bx, bh, lean) in enumerate(blades):
        bh = bh - int(_hash(wx + k, wy, 3) * 3)
        for j in range(bh + 1):
            x = cx + bx + (lean * j) // 7
            for ox, oy in ((-1, 0), (1, 0), (0, -1)):
                px, py = x + ox, cy - j + oy
                if 0 <= px < T and 0 <= py < T and s.get_at((px, py))[:3] in SNOW + [SNOW[1]]:
                    s.set_at((px, py), GRASS[0])
    for k, (bx, bh, lean) in enumerate(blades):
        bh = bh - int(_hash(wx + k, wy, 3) * 3)
        for j in range(bh + 1):
            x = cx + bx + (lean * j) // 7
            tone = GRASS[1] if j < 3 else GRASS[3] if (k < 3 and j > bh // 2) else GRASS[2]
            if bx > 2:
                tone = GRASS[1] if j < 4 else GRASS[2]
            _put(s, x, cy - j, tone)
        _put(s, cx + bx + (lean * bh) // 7, cy - bh, GRASS[4])
    # Snow heaped round the base, and a little resting on the blades.
    for x, y in ellipse_pixels(cx, cy + 1, w - 1, 2.2):
        if 0 <= x < T and 0 <= y < T:
            top = y <= cy
            s.set_at((x, y), SNOW[5] if top and x < cx else SNOW[4] if top else SNOW[3])
    for x in range(cx - w + 3, cx + w - 2):
        _put(s, x, cy + 3, SNOW[1])
    _put(s, cx - 3, cy - 7, SNOW[5])
    _put(s, cx - 2, cy - 7, SNOW[4])
    _put(s, cx + 2, cy - 8, SNOW[4])


def drift(s, c):
    """Deep snow thick with frozen grass: wild battles happen here."""
    wx0, wy0 = c.x * T, c.y * T
    _ground(s, c, darker=1)
    # Rows of tufts on a staggered lattice that runs on across tiles.
    spots = [(8, 13), (24, 13), (16, 29), (0, 29), (32, 29)]
    for cx, cy in spots:
        if cx == 0 and not c.same(-1, 0, ("drift",)):
            continue
        if cx == 32 and not c.same(1, 0, ("drift",)):
            continue
        _drift_clump(s, cx, cy, (wx0 + cx) % P, (wy0 + cy) % P, None)
    # A raised lip where the deep snow ends.
    for side, (dx, dy) in (("up", (0, -1)), ("down", (0, 1)), ("left", (-1, 0)), ("right", (1, 0))):
        if c.same(dx, dy, ("drift",)):
            continue
        for i in range(T):
            wob = 1 + int(1.5 + 1.4 * math.sin(K * 6 * ((wx0 if side in ("up", "down") else wy0) + i)))
            for d in range(wob):
                x, y = {"up": (i, d), "down": (i, T - 1 - d), "left": (d, i), "right": (T - 1 - d, i)}[side]
                s.set_at((x, y), _snow_at(wx0 + x, wy0 + y))
            x, y = {"up": (i, wob), "down": (i, T - 1 - wob), "left": (wob, i), "right": (T - 1 - wob, i)}[side]
            s.set_at((x, y), SNOW[4] if side in ("up", "left") else SNOW[1])


def _edge_depth(w, seed, base=4):
    return base + int(round(1.2 * math.sin(K * 4 * w + seed) + 0.6 * math.sin(K * 6 * w + 2 * seed)))


def _bank_mask(c, keep, base=4):
    """Which pixels of this tile are covered by snow banked in from neighbours not in `keep`."""
    wx0, wy0 = c.x * T, c.y * T
    up, down = not c.same(0, -1, keep), not c.same(0, 1, keep)
    left, right = not c.same(-1, 0, keep), not c.same(1, 0, keep)
    m = [[False] * T for _ in range(T)]
    for i in range(T):
        if up:
            for y in range(_edge_depth(wx0 + i, 1, base)):
                m[y][i] = True
        if down:
            for y in range(_edge_depth(wx0 + i, 2, base)):
                m[T - 1 - y][i] = True
        if left:
            for x in range(_edge_depth(wy0 + i, 3, base)):
                m[i][x] = True
        if right:
            for x in range(_edge_depth(wy0 + i, 4, base)):
                m[i][T - 1 - x] = True
    r = 8
    corners = ((up, left, (-1, -1), 0, 0), (up, right, (1, -1), T - 1, 0),
               (down, left, (-1, 1), 0, T - 1), (down, right, (1, 1), T - 1, T - 1))
    for a, b, (dx, dy), cx, cy in corners:
        for y in range(r + 1):
            for x in range(r + 1):
                px = cx + (x if cx == 0 else -x)
                py = cy + (y if cy == 0 else -y)
                if a and b:  # outer corner: round it off
                    if (r - x) ** 2 + (r - y) ** 2 > r * r:
                        m[py][px] = True
                elif not a and not b and not c.same(dx, dy, keep):  # inner corner
                    if x * x + y * y < (base + 2) ** 2:
                        m[py][px] = True
    return m


def _paint_banks(s, c, m, floor_shadow):
    """Paint the snow banks of a mask, sunk ground lit from the upper left."""
    wx0, wy0 = c.x * T, c.y * T

    def at(x, y):
        if 0 <= x < T and 0 <= y < T:
            return m[y][x]
        return None

    for y in range(T):
        for x in range(T):
            if m[y][x]:
                col = _snow_at(wx0 + x, wy0 + y)
                if at(x, y + 1) is False or at(x + 1, y) is False:
                    col = SNOW[2]          # bank face turned away from the light
                    if at(x, y + 1) is False and at(x - 1, y + 1) is False and (x + y) % 3 == 0:
                        col = SNOW[1]
                elif at(x, y - 1) is False or at(x - 1, y) is False:
                    col = SNOW[5]          # bank lip catching the light
                elif at(x, y + 2) is False or at(x + 2, y) is False:
                    col = SNOW[3]
                s.set_at((x, y), col)
            elif at(x, y - 1) or at(x - 1, y):
                s.set_at((x, y), floor_shadow[0])
            elif (at(x, y - 2) or at(x - 2, y)) and (x + y) % 2 == 0:
                s.set_at((x, y), floor_shadow[1])


def path(s, c):
    """A road of packed snow sunk between banks, with ruts and footprints."""
    wx0, wy0 = c.x * T, c.y * T
    for y in range(T):
        for x in range(T):
            s.set_at((x, y), _road_at(wx0 + x, wy0 + y))
    horiz = c.same(-1, 0, ROADLIKE) or c.same(1, 0, ROADLIKE)
    vert = c.same(0, -1, ROADLIKE) or c.same(0, 1, ROADLIKE)
    footpath = any(c.n(dx, dy) in ("door", "chapel_door", "pier") for dx, dy in ((0, -1), (0, 1)))
    # Wheel ruts: a dark groove with a lit far wall.
    if horiz and not footpath:
        for base in (10, 21):
            for x in range(T):
                y = base + int(round(0.8 * math.sin(K * 3 * (wx0 + x) + base)))
                s.set_at((x, y), ROAD[1] if (wx0 + x) % 7 else DIRT[1])
                s.set_at((x, y + 1), ROAD[0] if (wx0 + x) % 5 else DIRT[0])
                s.set_at((x, y + 2), ROAD[3])
    elif vert and not horiz and not footpath:
        for base in (10, 20):
            for y in range(T):
                x = base + int(round(0.8 * math.sin(K * 3 * (wy0 + y) + base)))
                s.set_at((x, y), ROAD[1])
                s.set_at((x + 1, y), ROAD[0] if (wy0 + y) % 5 else DIRT[0])
                s.set_at((x + 2, y), ROAD[3])
    # Footprints wandering along the road.
    along_x = horiz and not footpath
    for k in range(4):
        t = k * 8 + 3
        side = 1 if ((wx0 if along_x else wy0) // 8 + k) % 2 else -1
        jitter = int(_hash(wx0 + k, wy0, 5) * 3) - 1
        if along_x:
            fx, fy = t, 15 + side * 2 + jitter
        else:
            fx, fy = 15 + side * 2 + jitter, t
        if _hash(wx0 + fx, wy0 + fy, 9) < 0.25:
            continue
        for px, py, col in ((0, 0, ROAD[1]), (1, 0, ROAD[1]), (0, 1, ROAD[0]), (1, 1, ROAD[1]),
                            (0, 2, ROAD[1]), (1, 2, ROAD[3]), (2, 1, ROAD[3])):
            if along_x:
                _put(s, fx + py, fy + px, col)
            else:
                _put(s, fx + px, fy + py, col)
    m = _bank_mask(c, ROADLIKE)
    _paint_banks(s, c, m, (ROAD[0], ROAD[1]))
    # Tiles under the eaves still get the building's shadow.
    if any(c.n(dx, dy) in BUILDING for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
        for y in range(T):
            for x in range(T):
                if y < 2 and c.n(0, -1) in WALLS and not m[y][x]:
                    s.set_at((x, y), ROAD[0] if (x + y) % 2 else ROAD[1])


def ice(s, c):
    """The frozen shore: clear ice streaked with glints, banked with snow, ending in a shelf."""
    wx0, wy0 = c.x * T, c.y * T
    for y in range(T):
        for x in range(T):
            wx, wy = wx0 + x, wy0 + y
            a = 0.6 * math.sin(K * (3 * wx + wy) + 0.4) + 0.4 * math.sin(K * (wx - 4 * wy) + 2.0)
            col = ICE[3]
            stripe = (wx - 2 * wy) % 40
            if stripe < 2 and (wx // 3) % 4:
                col = ICE[4]
            elif stripe == 2 and (wx // 3) % 4:
                col = ICE[5]
            if a > 0.93 or (a > 0.86 and (x + y) % 2 == 0):
                col = _snow_at(wx, wy)  # a dusting of snow blown over the ice
            s.set_at((x, y), col)
    # Hairline cracks: a dark seam with a pale lip.
    r = rnd("ice-crack", c.x % 4, c.y % 4)
    for _ in range(2):
        x, y = r.randrange(4, 28), r.randrange(8, 18)
        for _ in range(r.randint(6, 11)):
            _put(s, x, y, ICE[1])
            _put(s, x + 1, y, ICE[4])
            x += r.choice((-1, 0, 1, 1))
            y += r.choice((0, 1, 1))
            if r.random() < 0.2:
                _put(s, x + 1, y - 1, ICE[1])
    shelf = c.n(0, 1) == "water"
    m = _bank_mask(c, ("ice", "water"), base=5)
    if shelf:
        for y in range(T - 8, T):
            for x in range(T):
                m[y][x] = False
    _paint_banks(s, c, m, (ICE[1], ICE[2]))
    if shelf:
        # The shelf's front face, seen in 3/4 view, hung with icicles.
        for x in range(T):
            wx = wx0 + x
            top = T - 7 + int(round(0.7 * math.sin(K * 5 * wx)))
            s.set_at((x, top - 1), ICE[5])
            for y in range(top, T):
                d = y - top
                col = ICE[3] if d == 0 else ICE[2] if d < 3 else ICE[1]
                if d >= 2 and (wx % 5 == 0 or wx % 7 == 3):
                    col = ICE[1] if d < 4 else ICE[0]
                if d >= 4 and (x + y) % 2:
                    col = ICE[0]
                s.set_at((x, y), col)
            s.set_at((x, T - 1), SEA[0])


def _depth(c):
    """How far this water tile is from the shore above it, in tiles (0 = shore row)."""
    for k in range(1, 4):
        n = c.n(0, -k)
        if n is None:
            return 9
        if n not in AFLOAT:
            return k - 1
    return 9


def water(s, c):
    f = c.frame
    wx0, wy0 = c.x * T, c.y * T
    d0 = _depth(c)
    bands = (12, 36, 70)
    for y in range(T):
        for x in range(T):
            wx, wy = wx0 + x, wy0 + y
            dist = d0 * T + y + 3 * math.sin(K * 2 * wx + 0.6) + 1.5 * math.sin(K * 5 * wx + 1)
            col = SEA[1]
            for i, b in enumerate(bands):
                if dist < b or (dist < b + 2 and (x + y) % 2 == 0):
                    col = SEA[4 - i]
                    break
            # Slow swells: a darker trough line drifting with the tide.
            sw = (wy * 2 + int(6 * math.sin(K * 2 * wx + f * math.pi / 2))) % 24
            if sw == 0 and (wx + f) % 3:
                col = SEA[max(SEA.index(col) - 1, 0)]
            s.set_at((x, y), col)

    # Wavelets on a world lattice: each one swells and fades over the 4 frames.
    cell = 16
    for gy in range(-1, T // cell + 1):
        for gx in range(-1, T // cell + 1):
            cx, cy = (wx0 // cell + gx), (wy0 // cell + gy)
            h = _hash(cx % (P // cell), cy % (P // cell), 11)
            px = cx * cell + int(h * 10) + 2 - wx0
            py = cy * cell + int(_hash(cx % 8, cy % 8, 12) * 10) + 3 - wy0
            phase = (int(h * 4) + f) % 4
            w = (1, 3, 5, 3)[phase]
            dist = d0 * T + py
            light = SEA[5] if dist < 40 else SEA[4]
            under = SEA[1] if dist > 40 else SEA[2]
            for k in range(w):
                _put(s, px - w // 2 + k, py, light)
                if 0 < k < w - 1 or w == 1:
                    _put(s, px - w // 2 + k + 1, py + 1, under)
            if phase == 2:
                _put(s, px, py - 1, SEA[6] if dist < 70 else SEA[5])

    up = c.n(0, -1)
    land = up is not None and up not in AFLOAT
    if land:
        # Under the ice shelf: its shadow, then foam breathing in and out.
        surge = (0, 1, 2, 1)[f]
        for x in range(T):
            wx = wx0 + x
            for y in range(2):
                s.set_at((x, y), SEA[0] if y == 0 or (x + y) % 2 else SEA[2])
            fy = 2 + surge + int(round(0.6 * math.sin(K * 6 * wx + f)))
            if (wx + f * 3) % 11 < 9:
                s.set_at((x, fy), SEA[6])
                if (wx + f) % 4 < 2:
                    s.set_at((x, fy + 1), SEA[5])
            if (wx * 3 + f * 5) % 13 == 0:
                _put(s, x, fy + 3, SEA[6])
            if (wx * 5 + f * 3) % 17 == 0:
                _put(s, x, fy + 5, SEA[5])
    if up == "pier":
        _pier_underside(s, c, f, below=True)
    for side in (-1, 1):
        if c.n(side, 0) == "pier":
            _pier_side(s, c, f, side)
    if c.n(-1, -1) == "pier" and c.n(-1, 0) != "pier" and up != "pier":
        for y in range(5):
            for x in range(6 - y):
                if (x + y) % 2 == 0 or x < 3 - y:
                    s.set_at((x, y), SEA[0])


def _pier_underside(s, c, f, below):
    """Water under the pier's end: deep shadow and the pilings standing in it."""
    for x in range(T):
        for y in range(6):
            if y < 4 or (x + y) % 2:
                s.set_at((x, y), SEA[0])
    left_open = c.n(-1, -1) != "pier"
    right_open = c.n(1, -1) != "pier"
    posts = [3, T - 6] if (left_open or right_open) else [13]
    if left_open and right_open:
        posts = [3, T - 6]
    for px in posts:
        fill(s, LOG[1], px, 0, 4, 7)
        fill(s, LOG[2], px, 0, 1, 7)
        fill(s, LOG[0], px + 3, 0, 1, 7)
        fill(s, PINE_LINE, px, 7, 4, 1)
        ring = (0, 1, 0, -1)[f]
        for k in range(-2 + ring, 6 - ring):
            _put(s, px + k, 8, SEA[6] if (k + f) % 3 else SEA[5])
        _put(s, px - 2, 9, SEA[5])
        _put(s, px + 5, 9, SEA[5])


def _pier_side(s, c, f, side):
    """Water beside the pier: the pier's shadow to the lower right, foam on its pilings."""
    wy0 = c.y * T
    if side < 0:   # pier to the left: its shadow falls on this tile
        for y in range(T):
            for x in range(6):
                if x < 4 or (x + y) % 2:
                    col = s.get_at((x, y))[:3]
                    idx = SEA.index(col) if col in SEA else 2
                    s.set_at((x, y), SEA[max(idx - 2, 0)])
        edge = 0
    else:
        edge = T - 1
    for y in range(T):
        if (wy0 + y + f * 2) % 6 < 3:
            s.set_at((edge, y), SEA[6] if side > 0 else SEA[5])
            if side > 0 and (wy0 + y + f) % 4 == 0:
                s.set_at((edge - 1, y), SEA[5])


# ------------------------------------------------------------- tall things

def _pine_full(c):
    """A whole pine on a 32x64 canvas: the lower half is the tile, the upper half overhangs."""
    r = rnd("pine", c.x % 4, c.y % 4, c.variant)
    s = pygame.Surface((T, T * 2), pygame.SRCALPHA)
    pal = SPRUCE if r.random() < 0.35 else PINE
    cx = 16 + r.choice((-1, 0, 0, 1))
    base = T * 2 - 5
    # Trunk.
    for y in range(base - 10, base):
        for x in range(cx - 2, cx + 2):
            col = BARK[2] if x == cx - 2 else BARK[1] if x < cx + 1 else BARK[0]
            if (y * 3 + x) % 7 == 0:
                col = BARK[0]
            s.set_at((x, y), col)
    fill(s, BARK[3], cx - 2, base - 6, 1, 2)
    top = 3 + r.randint(0, 6)
    bottom = base - 6
    tiers = 4
    snowy = 0.30 + r.random() * 0.25
    span_total = bottom - top
    for i in reversed(range(tiers)):  # lowest first, so each upper tier overhangs the one below
        bot = top + int(span_total * (i + 1) / tiers) + (1 if i == tiers - 1 else 0)
        h = 11 + i * 3
        apex = max(top, bot - h)
        h = bot - apex
        w = min(14, 5 + i * 3 + r.randint(0, 1))
        for y in range(apex, bot + 1):
            frac = (y - apex) / max(h, 1)
            span = max(0.6, w * frac ** 0.85)
            for x in range(int(cx - span), int(cx + span) + 1):
                dx = x - cx
                u = (dx + w) / max(w / 2, 1)
                tri = abs((u % 2) - 1)
                yb = bot - int(round(3 * (1 - tri)))
                if y > yb:
                    continue
                light = 0.55 - dx / w * 0.5 - frac * 0.25
                light += 0.08 if (x + y) % 2 else -0.08
                idx = 4 if light > 0.62 else 3 if light > 0.34 else 2 if light > 0.05 else 1
                if y >= yb - 1:
                    idx = 1 if dx < 0 else 0
                elif y >= yb - 3 and dx > -w // 3:
                    idx = min(idx, 2)
                # Snow lies on the top of each tier, thickest on the lit side.
                sn = frac < snowy + 0.1 * math.sin(dx * 1.1 + i) - (0.12 if dx > w * 0.4 else 0)
                if sn and y < yb - 2:
                    col = SNOW[5] if dx < -1 and frac < snowy * 0.6 else SNOW[4] if dx < 3 else SNOW[3]
                    if frac >= snowy - 0.12:
                        col = SNOW[2] if dx > 0 else SNOW[3]
                    s.set_at((x, y), col)
                else:
                    s.set_at((x, y), pal[idx])
            # This tier's drooping edge shades the tier beneath it.
        for x in range(int(cx - w), int(cx + w) + 1):
            dx = x - cx
            u = (dx + w) / max(w / 2, 1)
            tri = abs((u % 2) - 1)
            yb = bot - int(round(3 * (1 - tri)))
            for k in (1, 2):
                if 0 <= x < T and yb + k < base and s.get_at((x, yb + k))[3] and s.get_at((x, yb + k))[:3] in pal:
                    s.set_at((x, yb + k), pal[0] if k == 1 else pal[1])
        # A pad of snow on each bough tip.
        for tx in (cx - w + 1, cx, cx + w - 1):
            u = (tx - cx + w) / max(w / 2, 1)
            tri = abs((u % 2) - 1)
            yb = bot - int(round(3 * (1 - tri)))
            for k in range(-1, 2):
                if s.get_at((max(0, min(T - 1, tx + k)), yb - 3))[3]:
                    _put(s, tx + k, yb - 3, SNOW[4] if tx <= cx else SNOW[3])
            _put(s, tx, yb - 4, SNOW[5] if tx <= cx else SNOW[4])
    _put(s, cx, top - 1, SNOW[5])
    return outline(s, PINE_LINE)


def pine(s, c):
    _ground(s, c)
    forest = sum(c.n(dx, dy) == "pine" for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)))
    wx0, wy0 = c.x * T, c.y * T
    full = _pine_full(c)
    # Shadow pooled to the lower right of the trunk.
    for x, y in ellipse_pixels(19, 27, 13, 4):
        if 0 <= x < T and 0 <= y < T and (abs(x - 19) < 10 or (x + y) % 2):
            s.set_at((x, y), _snow_at(wx0 + x, wy0 + y, 2 if forest < 2 else 3))
    s.blit(full, (0, -T))
    return full.subsurface((0, 0, T, T)).copy()  # the part above, drawn in front


def rock(s, c):
    """A snow-capped boulder, faceted and lit from the upper left."""
    _ground(s, c)
    wx0, wy0 = c.x * T, c.y * T
    r = rnd("rock", c.x % 4, c.y % 4)
    a1, a2 = r.random() * 6, r.random() * 6
    cx, cy, rx, ry = 15.5, 18.5, 12.5, 9.5
    for x, y in ellipse_pixels(cx + 3, 28, 13, 3.2):
        if 0 <= x < T and 0 <= y < T:
            s.set_at((x, y), _snow_at(wx0 + x, wy0 + y, 2))
    b = pygame.Surface((T, T), pygame.SRCALPHA)
    for y in range(T):
        for x in range(T):
            dx, dy = (x - cx) / rx, (y - cy) / ry
            th = math.atan2(dy, dx)
            rad = 1 + 0.10 * math.sin(3 * th + a1) + 0.07 * math.sin(5 * th + a2)
            if dy > 0.55:
                rad = min(rad, 1.0)
            if dx * dx + dy * dy > rad * rad or y > 28:
                continue
            # Facets: shade by quantised direction, so the stone looks chipped.
            sector = int(((th + math.pi) / math.tau) * 7 + a1) % 7
            facing = -math.cos(th + 0.7)  # 1 toward the upper-left light
            inner = dx * dx + dy * dy < 0.35
            v = (0.5 if inner else facing) + (sector % 3 - 1) * 0.12
            idx = 4 if v > 0.55 else 3 if v > 0.15 else 2 if v > -0.35 else 1
            if dy > 0.45:
                idx = min(idx, 2 if dx < 0 else 1)
            b.set_at((x, y), ROCK[idx])
    # Snow cap with a lumpy hem.
    for x in range(T):
        hem = cy - ry * 0.25 + 1.6 * math.sin(x * 0.9 + a2) + abs(x - cx) * 0.25
        for y in range(T):
            if b.get_at((x, y))[3] and y < hem:
                col = SNOW[5] if x < cx - 2 and y < hem - 3 else SNOW[4]
                if y >= hem - 1:
                    col = SNOW[2]
                elif y >= hem - 2:
                    col = SNOW[3]
                b.set_at((x, y), col)
    # A crack.
    x, y = int(cx + 3), int(cy)
    for _ in range(6):
        if b.get_at((x, y))[3]:
            b.set_at((x, y), ROCK[0])
        x += r.choice((0, 1))
        y += 1
    s.blit(outline(b), (0, 0))


FLAME = [(92, 30, 24), (164, 62, 30), (218, 118, 46), (246, 194, 104)]


def cliff(s, c):
    """A bare rock face, some tiles high, with snow lying along its lip and heaped at its foot."""
    _ground(s, c)
    first, last = c.n(0, -1) != "cliff", c.n(0, 1) != "cliff"
    ends = c.n(-1, 0) not in ("cliff", "pine", None), c.n(1, 0) not in ("cliff", "pine", None)
    points = []
    for cy in range(-1, 4):       # broken faces around scattered points, repeating every 4 tiles
        for cx in range(-1, 5):
            gx, gy = c.x * 4 + cx, c.y * 3 + cy
            k = (gx % 16, gy % 12)
            points.append((cx * 8 + 8 * _hash(*k, 170), cy * 11 + 11 * _hash(*k, 171), _hash(*k, 172)))
    for x in range(T):
        wx = (c.x % 4) * T + x
        lip = 5 + int(5 * _hash(wx // 4, 0, 173)) if first else 0
        foot = T - 4 - int(6 * _hash(wx // 5, 1, 173)) if last else T
        for y in range(T):
            if ends[0] and x < 4 * _hash(y // 4, 2, 173) or ends[1] and T - 1 - x < 4 * _hash(y // 4, 3, 173):
                continue
            if y < lip:
                if y >= lip - 2:
                    s.set_at((x, y), SNOW[5] if y == lip - 2 else SNOW[3])
                continue
            if y >= foot:
                if y < foot + 2:
                    s.set_at((x, y), SNOW[2])
                continue
            (d1, tone), (d2, _) = sorted(((x - px) ** 2 * 2.2 + (y - py) ** 2 * 0.7, k) for px, py, k in points)[:2]
            lit = 0.3 + (tone - 0.5) * 0.8 + (0.18 if first else 0) - (y / T * 0.2 if last else 0)
            i = 4 if lit > 0.68 else 3 if lit > 0.42 else 2 if lit > 0.14 else 1
            if d2 - d1 < 14:
                i = max(i - 2, 0)
            if first and y < lip + 3:
                i = 0
            col = ROCK[i]
            if tone > 0.8 and d2 - d1 < 40 and (x + y) % 3:
                col = SNOW[3]         # snow caught in its cracks
            s.set_at((x, y), col)


def pirate_fire(s, c):
    """Burning oil on a heap of driftwood: the pirates light one for every captive."""
    _ground(s, c)
    for x, y in ellipse_pixels(15.5, 25, 15, 6):  # melted snow, lit by the fire
        if 0 <= x < T and 0 <= y < T:
            s.set_at((x, y), (112, 72, 62) if (x + y) % 2 else (66, 50, 58))
    for x, y in ellipse_pixels(15.5, 25, 11, 4):
        if 0 <= x < T and 0 <= y < T:
            s.set_at((x, y), (26, 20, 26))
    for x0, x1 in ((5, 24), (8, 27), (26, 6), (22, 3)):
        pygame.draw.line(s, (22, 16, 20), (x0, 28), (x1, 20), 3)
        pygame.draw.line(s, (74, 48, 38), (x0, 27), (x1, 19))
    front = pygame.Surface((T, 2 * T), pygame.SRCALPHA)  # the flames stand taller than the tile
    for k, color in enumerate(FLAME):
        for i in range(-2, 3):
            sway = 2 * math.sin(c.frame * 1.7 + i * 1.3 + k)
            half = 4.6 - k
            top = T + 24 - (30 - abs(i) * 7) * (1 - k * 0.22) + 3 * math.sin(c.frame * 2.3 + i * 2.1)
            fx = 15.5 + i * (4.2 - k * 0.7)
            pygame.draw.polygon(front, color, [(fx - half, T + 25), (fx - half * 0.7, T + 18), (fx + sway, top),
                                               (fx + half * 0.7, T + 18), (fx + half, T + 25)])
    s.blit(front, (0, -T))
    top = _surf()
    top.blit(front, (0, 0))
    return top


# ---------------------------------------------------------------- buildings

def _bld(c):
    """Measure the building this tile belongs to."""
    top = 0
    while c.n(0, top - 1) in BUILDING:
        top -= 1
    rows = 0
    while c.n(0, top + rows) == "roof":
        rows += 1
    wall_dy = top + rows
    under = c.n(0, wall_dy)
    kinds = ("roof",) if c.name == "roof" else WALLS
    left = 0
    while c.n(left - 1, 0) in kinds:
        left -= 1
    right = 0
    while c.n(right + 1, 0) in kinds:
        right += 1
    width = right - left + 1
    door_i = None
    for i in range(width):
        if c.n(left + i, wall_dy) in ("door", "chapel_door"):
            door_i = i
    chapel = under in ("chapel", "chapel_door")
    lx = c.x + left
    pal = SLATE if chapel else (ROOF_RED, ROOF_MOSS, ROOF_PLUM)[((lx * 7) // 5) % 3]
    return {"i": -left, "width": width, "row": -top, "rows": rows, "chapel": chapel,
            "door": door_i, "pal": pal, "lx": lx}


def _has_window(c):
    if c.name not in ("wall", "chapel"):
        return False
    b = _bld(c)
    i, w = b["i"], b["width"]
    if i in (0, w - 1) or i == b["door"]:
        return w <= 2 and i != b["door"]
    if c.name == "chapel":
        return True
    return i % 2 == 1


def _chimney_col(b):
    if b["chapel"] or b["width"] < 3:
        return None
    return b["width"] - 2 if b["width"] <= 5 else b["width"] - 2


def roof(s, c):
    b = _bld(c)
    pal = b["pal"]
    b["width"] * T
    H = max(b["rows"], 1) * T
    ox, oy = b["i"] * T, b["row"] * T
    slate = b["chapel"]
    lx = b["lx"]
    for y in range(T):
        for x in range(T):
            X, Y = ox + x, oy + y
            wX = lx * T + X
            # Shingles: staggered courses with rounded butts (slates for the chapel).
            if slate:
                course, yy = Y // 5, Y % 5
                off = (course % 2) * 4
                xx = (X + off) % 8
                col = pal[2]
                if yy == 0:
                    col = pal[0]
                elif yy == 1:
                    col = pal[3]
                elif xx == 0:
                    col = pal[1]
                if _hash((X + off) // 8, course, b["lx"]) < 0.15 and 0 < yy and xx:
                    col = pal[3] if yy > 1 else pal[4]
            else:
                course, yy = Y // 6, Y % 6
                off = (course % 2) * 3
                xx = (X + off) % 6
                col = pal[2]
                if yy == 0:
                    col = pal[0]
                elif yy == 1:
                    col = pal[3] if xx < 4 else pal[2]
                elif yy == 5 and xx in (0, 5):
                    col = pal[0]
                elif xx == 5 or (yy == 4 and xx == 4):
                    col = pal[1]
                if _hash((X + off) // 6, course, b["lx"]) < 0.12 and 1 < yy < 5 and xx < 5:
                    col = pal[3]
            # The thick snow mantle over the ridge.
            hem = 13 + round(1.8 * math.sin(K * 5 * wX + lx) + 1.3 * math.sin(K * 13 * wX))
            if _hash(wX // 3, 0, lx) < 0.18:
                hem += 2
            if Y < hem:
                col = SNOW[5] if Y < 3 else SNOW[4]
                if Y >= hem - 1:
                    col = SNOW[2]
                elif Y >= hem - 3:
                    col = SNOW[3]
                elif Y > 5 and (X + Y) % 2 and Y >= hem - 5:
                    col = SNOW[3]
            elif Y < hem + 2:
                col = pal[0] if Y == hem else pal[1]   # the mantle's shadow on the shingles
            # Snow along the eave, overhanging the fascia in rounded lumps.
            ev = H - 10
            lump = 2 if _hash(wX // 5, 1, lx) < 0.45 else 0
            if ev <= Y < H - 6 + lump:
                d = Y - ev
                col = SNOW[4] if d < 2 else SNOW[3]
                if Y == H - 7 + lump:
                    col = SNOW[2]
                if d == 0 and _hash(wX, 2, lx) < 0.3:
                    col = SNOW[5]
            elif Y == ev - 1:
                col = pal[0]
            elif H - 6 + lump <= Y < H - 3:
                col = (LOG[3], LOG[2], LOG[1])[Y - (H - 6)] if Y - (H - 6) < 3 else LOG[1]
            elif Y >= H - 3:
                col = OUTLINE if Y == H - 1 else LOG_SH[1]
            s.set_at((x, y), col)
    # Patches of snow caught on the slope.
    r = rnd("roofsnow", c.x, c.y)
    for _ in range(2):
        px, py = r.randrange(2, T - 10), r.randrange(4, T - 6)
        Y = oy + py
        if 18 < Y < H - 14:
            w = r.randint(5, 9)
            fill(s, SNOW[4], px + 1, py, w - 2, 1)
            fill(s, SNOW[3], px, py + 1, w, 1)
            fill(s, pal[1], px + 1, py + 2, w - 1, 1)
    # Verges: the lit left board and the shaded right one.
    if b["i"] == 0:
        for y in range(T):
            Y = oy + y
            fill(s, OUTLINE, 0, y, 1, 1)
            fill(s, SNOW[4] if Y < 13 else LOG[3], 1, y, 1, 1)
            fill(s, SNOW[3] if Y < 13 else LOG[2], 2, y, 1, 1)
    if b["i"] == b["width"] - 1:
        for y in range(T):
            Y = oy + y
            fill(s, OUTLINE, T - 1, y, 1, 1)
            fill(s, SNOW[2] if Y < 13 else LOG[1], T - 2, y, 1, 1)
            fill(s, SNOW[3] if Y < 13 else LOG[0], T - 3, y, 1, 1)
            if Y >= 15 and Y < H - 10:
                fill(s, pal[1], T - 5, y, 2, 1)
    if b["row"] != 0:
        return None
    return _roof_front(s, c, b)


def _roof_front(s, c, b):
    """What rises above the ridge: the snow cap, gable boards, chimney or bell-cote."""
    front = _surf()
    W = b["width"] * T
    ox = b["i"] * T
    lx = b["lx"]
    for x in range(T):
        X = ox + x
        if X < 1 or X > W - 2:
            continue
        hm = 3 + round(0.8 * math.sin(K * 7 * (lx * T + X)))
        hm = min(hm, X, W - 1 - X)
        for k in range(hm):
            y = T - 1 - k
            col = SNOW[5] if k < hm - 1 else SNOW[4]
            if X > W - 8:
                col = SNOW[3]
            front.set_at((x, y), col)
        if hm > 0:
            front.set_at((x, T - 1 - hm), SNOW[1])
    if not b["chapel"]:
        # Crossed gable boards, as on old northern houses.
        for end in (0, b["width"] - 1):
            if b["i"] != end:
                continue
            gx = 3 if end == 0 else T - 4
            for k in range(7):
                _put(front, gx - 2 + k, T - 2 - k, LOG[3])
                _put(front, gx - 2 + k + 1, T - 2 - k, LOG[1])
                _put(front, gx + 4 - k, T - 2 - k, LOG[2])
            front = outline(front)
    chim = _chimney_col(b)
    if chim is not None and b["i"] == chim:
        _chimney(s, front)
    if b["chapel"] and b["door"] is not None and b["i"] == b["door"]:
        _bellcote(s, front)
    return front


def _chimney(s, front):
    x0, w = 10, 10
    top = -12  # in roof coordinates; negative rows land in the front piece

    def put(x, y, col):
        if y >= 0:
            _put(s, x, y, col)
        else:
            _put(front, x, T + y, col)

    for y in range(top, 16):
        for x in range(x0, x0 + w):
            col = STONE[2]
            if x <= x0 + 1:
                col = STONE[3]
            elif x >= x0 + w - 3:
                col = STONE[1]
            if (y - top) % 4 == 3:
                col = STONE[0] if x > x0 + 1 else STONE[1]
            elif (x + ((y - top) // 4) * 3) % 6 == 0:
                col = STONE[1] if x < x0 + w - 3 else STONE[0]
            if x in (x0, x0 + w - 1):
                col = OUTLINE
            put(x, y, col)
    for y in range(12, 16):  # snow drifted against its foot
        for x in range(x0 - 1, x0 + w + 1):
            if y > 13 or (x + y) % 2:
                put(x, y, SNOW[4] if x < x0 + 5 else SNOW[3])
    # Cap stone with snow.
    for x in range(x0 - 1, x0 + w + 1):
        put(x, top - 1, STONE[3] if x < x0 + 4 else STONE[1])
        put(x, top - 2, SNOW[5] if x < x0 + 6 else SNOW[4])
        put(x, top - 3, SNOW[4] if x0 + 1 <= x <= x0 + w - 2 else OUTLINE)
    put(x0 - 2, top - 1, OUTLINE)
    put(x0 + w + 1, top - 1, OUTLINE)
    for x in range(x0 + 1, x0 + w - 1):
        put(x, top - 4, SNOW[1])
    # Smoke curling up and away.
    puffs = [(x0 + 6, top - 8, 3.2), (x0 + 9, top - 13, 2.6), (x0 + 13, top - 17, 2.0)]
    for i, (px, py, rr) in enumerate(puffs):
        for x, y in ellipse_pixels(px, py, rr, rr * 0.8):
            if i == 2 and (x + y) % 2:
                continue
            lit = (x - px) + (y - py) < -0.5
            put(x, y, SMOKE[3] if lit else SMOKE[2] if (x - px) + (y - py) < 1.5 else SMOKE[1])


def _bellcote(s, front):
    """A little white bell-cote astride the chapel ridge, crowned with a cross."""
    x0, w = 10, 12

    def put(x, y, col):
        if y >= 0:
            _put(s, x, y, col)
        else:
            _put(front, x, T + y, col)

    base, top = 16, -6
    for y in range(top, base):
        for x in range(x0, x0 + w):
            col = PLASTER[3] if x < x0 + 3 else PLASTER[2] if x < x0 + w - 3 else PLASTER[1]
            if x in (x0, x0 + w - 1):
                col = OUTLINE
            put(x, y, col)
    for y in range(base - 4, base):  # snow at its foot
        for x in range(x0 - 1, x0 + w + 1):
            if y > base - 3 or (x + y) % 2:
                put(x, y, SNOW[4] if x < x0 + 6 else SNOW[3])
    # The open arch and its bell.
    for y in range(top + 3, 10):
        for x in range(x0 + 3, x0 + w - 3):
            if y < top + 6 and abs(x - (x0 + w / 2 - 0.5)) > (y - top - 2) + 0.5:
                continue
            put(x, y, (30, 26, 46))
    for y in range(top + 6, top + 12):
        half = 1 + (y - top - 6) // 2
        for x in range(x0 + 6 - half, x0 + 6 + half):
            put(x, y, GOLD[3] if x < x0 + 5 else GOLD[2] if x < x0 + 7 else GOLD[1])
    put(x0 + 5, top + 12, GOLD[0])
    for x in range(x0 + 2, x0 + w - 2):
        put(x, 10, SNOW[4])
        put(x, 11, PLASTER[1])
    # Pointed slate cap with snow on it.
    for k in range(9):
        y = top - 1 - k
        half = 7 - k * 7 // 9
        for x in range(x0 + 6 - half, x0 + 6 + half):
            col = SLATE[3] if x < x0 + 6 else SLATE[1]
            if k < 3 and (x < x0 + 6 or k == 0):
                col = SNOW[4] if x < x0 + 6 else SNOW[3]
            if x in (x0 + 6 - half, x0 + 5 + half):
                col = OUTLINE
            put(x, y, col)
    for x in range(x0 - 2, x0 + w + 2):
        put(x, top - 1, OUTLINE if x in (x0 - 2, x0 + w + 1) else SNOW[5] if x < x0 + 6 else SNOW[3])
        put(x, top, SLATE[0])
    # Gold cross.
    cxx, ctop = x0 + 5, top - 21
    for y in range(ctop - 1, top - 9):
        for x in range(cxx - 1, cxx + 3):
            put(x, y, OUTLINE)
    for x in range(cxx - 4, cxx + 6):
        for y in range(ctop + 2, ctop + 6):
            put(x, y, OUTLINE)
    for y in range(ctop, top - 9):
        put(cxx, y, GOLD[3])
        put(cxx + 1, y, GOLD[1])
    for x in range(cxx - 3, cxx + 5):
        put(x, ctop + 3, GOLD[3] if x <= cxx else GOLD[2])
        put(x, ctop + 4, GOLD[1])


def _eave(s, c, wx0, shadow_ramp):
    """The deep shadow under the eave and icicles hanging from it."""
    if c.n(0, -1) != "roof":
        return
    for y in range(5):
        for x in range(T):
            col = s.get_at((x, y))[:3]
            if y < 3 or (x + y) % 2:
                s.set_at((x, y), shadow_ramp[0] if y == 0 else shadow_ramp[1] if y < 3 else shadow_ramp[2])
            else:
                s.set_at((x, y), col)
    for x in range(T):
        wx = wx0 + x
        h = _hash(wx, 3)
        if h < 0.28 and x % 2 == 0:
            n = 2 + int(_hash(wx, 4) * 6)
            for k in range(n):
                _put(s, x, k, ICE[4] if k < n - 1 else ICE[3])
                if k < n - 2:
                    _put(s, x + 1, k, ICE[2])


def _grime(s, wx0, top=19, bottom=27):
    """Wet dirt and soot creeping up the foot of a wall, in ragged streaks."""
    for x in range(T):
        reach = top + int(_hash(wx0 + x, 41) * 6) - (3 if _hash((wx0 + x) // 3, 42) < 0.2 else 0)
        for y in range(reach, bottom):
            r, g, b = s.get_at((x, y))[:3]
            k = 0.30 + 0.45 * (y - reach) / max(bottom - reach, 1)
            if y - reach < 2 and (x + y) % 2:
                continue
            s.set_at((x, y), (int(r + (20 - r) * k), int(g + (18 - g) * k), int(b + (26 - b) * k)))


def _snow_foot(s, c, wx0, top=26):
    """Snow heaped against the bottom of a wall, running on into the snow below."""
    wy0 = c.y * T
    for x in range(T):
        wx = wx0 + x
        h = top + int(round(1.3 * math.sin(K * 6 * wx + 1) + 0.9 * math.sin(K * 15 * wx)))
        for y in range(h, T):
            col = _snow_at(wx, wy0 + y)
            if y == h:
                col = SNOW[4] if _hash(wx, 6) < 0.6 else SNOW[5]
            elif y == h + 1:
                col = SNOW[3]
            s.set_at((x, y), col)
        _put(s, x, h - 1, SNOW[2])


def _logs(s, c, b):
    wx0 = c.x * T
    for y in range(T):
        ly = y % 5
        idx = (3, 2, 2, 1, 0)[ly]
        for x in range(T):
            col = LOG[idx]
            if 0 < ly < 3 and _hash((wx0 + x) // 4, y // 5, 8) < 0.12:
                col = LOG[1]
            if ly == 1 and _hash(wx0 + x, y // 5, 9) < 0.05:
                col = LOG[4]
            s.set_at((x, y), col)
    # Round log ends where the walls cross at the corners.
    for end, x0 in ((0, 0), (b["width"] - 1, T - 6)):
        if b["i"] != end:
            continue
        lit = end == 0
        for row in range(0, T, 5):
            for x, y in ellipse_pixels(x0 + 2.5, row + 2, 2.8, 2.6):
                if 0 <= x < T and 0 <= y < T:
                    d = abs(x - (x0 + 2.5)) + abs(y - (row + 2))
                    col = ENDGRAIN[2 if lit else 1] if d < 2 else ENDGRAIN[1 if lit else 0]
                    if d >= 3:
                        col = LOG[1] if lit else LOG[0]
                    s.set_at((x, y), col)
            _put(s, x0 + 2, row + 2, ENDGRAIN[0])
        fill(s, OUTLINE, 0 if lit else T - 1, 0, 1, T)
    # Stone footing.
    for x in range(T):
        wx = wx0 + x
        for y in range(23, 27):
            stone = (wx + (3 if y > 24 else 0)) % 7
            col = STONE[2] if stone else STONE[0]
            if y == 23:
                col = STONE[3] if stone else STONE[1]
            elif y == 26:
                col = STONE[1]
            s.set_at((x, y), col)


def _shutters(s, x, pal):
    for y in range(6, 20):
        for xx in range(x, x + 4):
            col = pal[2] if xx < x + 3 else pal[1]
            if (y - 6) % 4 == 3:
                col = pal[1]
            if xx == x:
                col = pal[3]
            s.set_at((xx, y), col)
    fill(s, OUTLINE, x - 1 if x < 16 else x + 4, 6, 1, 14)


def _window(s, b):
    """A deep window glowing with firelight, with painted shutters and a snowy sill."""
    pal = b["pal"]
    fill(s, OUTLINE, 8, 5, 16, 16)
    fill(s, TRIM[2], 9, 6, 14, 14)
    fill(s, TRIM[1], 22, 6, 1, 14)
    fill(s, TRIM[1], 9, 19, 14, 1)
    for y in range(8, 18):
        for x in range(11, 21):
            t = (x - 11) + (y - 8)
            col = GLOW[4] if t < 5 else GLOW[3] if t < 11 else GLOW[2]
            if t > 15:
                col = GLOW[1] if (x + y) % 2 else GLOW[2]
            s.set_at((x, y), col)
    fill(s, LOG_SH[2], 11, 8, 10, 1)       # the deep reveal at the top
    fill(s, TRIM[1], 15, 8, 2, 10)         # muntins
    fill(s, TRIM[1], 11, 12, 10, 1)
    fill(s, TRIM[2], 15, 8, 1, 10)
    _shutters(s, 4, pal)
    _shutters(s, 24, pal)
    fill(s, SNOW[5], 8, 19, 16, 1)          # snow heaped on the sill
    fill(s, SNOW[4], 7, 20, 18, 1)
    fill(s, SNOW[2], 8, 21, 16, 1)
    fill(s, SNOW[4], 9, 5, 14, 1)           # and on the lintel


def _woodpile(s):
    for row in range(3):
        y = 22 - row * 5
        for k in range(5 - row):
            cx = 7 + row * 2 + k * 4 + (row % 2)
            for x, yy in ellipse_pixels(cx, y - 2, 2.2, 2.2):
                d = abs(x - cx) + abs(yy - (y - 2))
                _put(s, x, yy, ENDGRAIN[2] if d < 1.5 else ENDGRAIN[1] if d < 2.5 else LOG[1])
    fill(s, SNOW[5], 12, 9, 10, 1)
    fill(s, SNOW[4], 11, 10, 12, 1)
    fill(s, SNOW[2], 12, 11, 10, 1)


def _inn_sign(s):
    fill(s, IRON[1], 5, 5, 22, 1)
    fill(s, IRON[2], 5, 5, 1, 4)
    fill(s, IRON[0], 9, 6, 1, 3)
    fill(s, IRON[0], 22, 6, 1, 3)
    fill(s, OUTLINE, 6, 8, 20, 12)
    fill(s, LOG[2], 7, 9, 18, 10)
    fill(s, LOG[3], 7, 9, 18, 1)
    fill(s, LOG[1], 7, 18, 18, 1)
    # A painted tankard.
    fill(s, GOLD[2], 12, 11, 6, 6)
    fill(s, GOLD[3], 12, 11, 2, 6)
    fill(s, GOLD[1], 17, 11, 1, 6)
    fill(s, TRIM[2], 12, 10, 6, 2)
    fill(s, GOLD[1], 18, 12, 2, 1)
    fill(s, GOLD[1], 19, 12, 1, 4)
    fill(s, GOLD[1], 18, 15, 2, 1)
    fill(s, SNOW[5], 7, 8, 18, 1)


def wall(s, c):
    b = _bld(c)
    _logs(s, c, b)
    if _has_window(c):
        _window(s, b)
    elif b["width"] >= 7 and b["door"] is not None and b["i"] == b["door"] + 1:
        _inn_sign(s)
    elif b["width"] >= 7 and b["door"] is not None and b["i"] == b["door"] - 1:
        _woodpile(s)
    _grime(s, c.x * T)
    _eave(s, c, c.x * T, LOG_SH)
    _snow_foot(s, c, c.x * T)


def _plaster(s, c, b):
    wx0 = c.x * T
    for y in range(T):
        for x in range(T):
            col = PLASTER[3]
            h = _hash(wx0 + x, y, 21)
            if h < 0.05:
                col = PLASTER[2]
            elif h > 0.985:
                col = PLASTER[4]
            s.set_at((x, y), col)
    # Stone quoins at the corners.
    for end in (0, b["width"] - 1):
        if b["i"] != end:
            continue
        for k, y in enumerate(range(0, 24, 5)):
            w = 7 if k % 2 else 5
            x = 0 if end == 0 else T - w
            fill(s, STONE[3] if end == 0 else STONE[2], x, y, w, 4)
            fill(s, STONE[4] if end == 0 else STONE[3], x, y, w, 1)
            fill(s, STONE[1], x, y + 4, w, 1)
            fill(s, STONE[1], x + w - 1 if end == 0 else x, y, 1, 5)
        fill(s, OUTLINE, 0 if end == 0 else T - 1, 0, 1, T)
    # Plinth.
    for x in range(T):
        for y in range(22, 27):
            col = STONE[2]
            if y == 22:
                col = STONE[4]
            elif y == 23:
                col = STONE[3]
            elif (wx0 + x) % 9 == 0 or y == 26:
                col = STONE[1]
            s.set_at((x, y), col)


def _lancet(s):
    """A tall pointed window of stained glass in a stone surround."""
    cx = 15.5
    for y in range(3, 23):
        for x in range(10, 22):
            dx = abs(x - cx)
            if y < 9 and dx > (y - 2) * 0.95 + 0.6:
                continue
            col = STONE[3] if x < cx else STONE[2]
            inner = dx < 3.6 and (y >= 9 or dx < (y - 4) * 0.8)
            if inner and y > 4 and y < 21:
                pane = ((x + y) // 3 + (x - y) // 3) % 3
                col = GLASS[0] if pane == 0 else GLASS[4]
                if 11 <= y <= 15 and dx < 1.6:
                    col = GLASS[2]   # a golden cross in the glass
                elif 12 <= y <= 13 and dx < 3.5:
                    col = GLASS[2]
                elif y >= 17:
                    col = GLASS[1] if (x + y) % 3 else GLASS[3]
                if (x + y) % 3 == 0 and not (11 <= y <= 15 and dx < 1.6):
                    col = LEAD
                if x < cx - 2 and y < 12 and col != LEAD:
                    col = tuple(min(255, v + 24) for v in col)
            s.set_at((x, y), col)
    fill(s, STONE[1], 10, 22, 12, 1)
    fill(s, SNOW[5], 9, 21, 14, 1)
    fill(s, SNOW[3], 9, 22, 14, 1)


def chapel(s, c):
    b = _bld(c)
    _plaster(s, c, b)
    if _has_window(c):
        _lancet(s)
    _grime(s, c.x * T)
    _eave(s, c, c.x * T, PLASTER_SH)
    _snow_foot(s, c, c.x * T, top=27)


def door(s, c):
    b = _bld(c)
    _logs(s, c, b)
    pal = b["pal"]
    # Frame of white-painted trim, a snowy lintel, and a painted plank door.
    fill(s, OUTLINE, 8, 3, 16, 25)
    fill(s, TRIM[2], 9, 4, 14, 24)
    fill(s, TRIM[1], 22, 4, 1, 24)
    for y in range(6, 28):
        for x in range(11, 21):
            col = pal[2] if (x - 11) % 3 else pal[1]
            if x == 11:
                col = LOG_SH[2]
            elif (x - 11) % 3 == 1:
                col = pal[3]
            s.set_at((x, y), col)
    fill(s, LOG_SH[1], 11, 6, 10, 1)          # shadow in the reveal
    for y in (10, 22):                         # iron strap hinges
        fill(s, IRON[1], 12, y, 8, 2)
        fill(s, IRON[2], 12, y, 8, 1)
    fill(s, GOLD[1], 18, 16, 2, 3)
    fill(s, GOLD[3], 18, 16, 1, 1)
    fill(s, SNOW[5], 8, 3, 16, 1)
    fill(s, SNOW[4], 9, 4, 14, 1)
    # Lantern by the door.
    fill(s, IRON[1], 2, 6, 5, 1)
    fill(s, OUTLINE, 2, 7, 5, 8)
    fill(s, GLOW[3], 3, 8, 3, 5)
    fill(s, GLOW[4], 3, 8, 1, 2)
    fill(s, GLOW[2], 5, 11, 1, 2)
    fill(s, IRON[2], 3, 15, 3, 1)
    _grime(s, c.x * T)
    _eave(s, c, c.x * T, LOG_SH)
    _snow_foot(s, c, c.x * T)
    # A swept stone step, bare of snow.
    fill(s, STONE[3], 7, 27, 18, 1)
    fill(s, STONE[2], 7, 28, 18, 2)
    fill(s, STONE[1], 7, 30, 18, 1)
    fill(s, OUTLINE, 6, 27, 1, 4)
    fill(s, OUTLINE, 25, 27, 1, 4)


def chapel_door(s, c):
    b = _bld(c)
    _plaster(s, c, b)
    cx = 15.5
    # Stone archway.
    for y in range(1, 28):
        for x in range(5, 27):
            dx = abs(x - cx)
            if y < 11 and dx > 10.5 - (11 - y) ** 2 / 12.0:
                continue
            col = STONE[3] if x < cx else STONE[2]
            if (y < 11 and (int(math.atan2(y - 11, x - cx) * 4) % 2)) or (y >= 11 and (y // 4) % 2 and dx > 8):
                col = STONE[4] if x < cx else STONE[3]
            s.set_at((x, y), col)
    # Doors under the arch.
    for y in range(4, 28):
        for x in range(8, 24):
            dx = abs(x - cx)
            if y < 12 and dx > 8.0 - (12 - y) ** 2 / 9.0:
                continue
            col = LOG[2] if (x - 8) % 4 else LOG[1]
            if (x - 8) % 4 == 1:
                col = LOG[3]
            if x in (15, 16):
                col = LOG[0] if x == 15 else LOG[1]
            s.set_at((x, y), col)
    for y in range(4, 12):
        for x in range(8, 24):
            dx = abs(x - cx)
            if 8.0 - (12 - y) ** 2 / 9.0 - 1 < dx <= 8.0 - (12 - y) ** 2 / 9.0:
                s.set_at((x, y), OUTLINE)
    for y in (13, 21):
        fill(s, IRON[1], 9, y, 6, 1)
        fill(s, IRON[1], 17, y, 6, 1)
    for x in (13, 18):
        fill(s, GOLD[2], x, 17, 1, 2)
        fill(s, GOLD[1], x - 1, 18, 3, 1)
    s.set_at((15, 2), STONE[4])   # keystone
    s.set_at((16, 2), STONE[3])
    _grime(s, c.x * T)
    _eave(s, c, c.x * T, PLASTER_SH)
    _snow_foot(s, c, c.x * T, top=27)
    fill(s, STONE[3], 5, 27, 22, 1)
    fill(s, STONE[2], 5, 28, 22, 2)
    fill(s, STONE[1], 5, 30, 22, 1)
    fill(s, OUTLINE, 4, 27, 1, 4)
    fill(s, OUTLINE, 27, 27, 1, 4)


def pier(s, c):
    """Snow-dusted planks on pilings, with dark water showing between the boards."""
    wx0, wy0 = c.x * T, c.y * T
    across = sum(c.n(dx, 0) == "pier" for dx in (-1, 1)) > sum(c.n(0, dy) == "pier" for dy in (-1, 1))
    for y in range(T):
        for x in range(T):
            a, b_ = (x, y) if across else (y, x)
            wa = (wx0 if across else wy0) + a
            board, k = a // 5, a % 5
            col = LOG[2]
            if k == 0:
                col = LOG[3]
            elif k == 3:
                col = LOG[1]
            elif k == 4:
                col = SEA[0]   # the sea seen through the gap
            seam = ((wy0 if across else wx0) + b_ + board * 11) % 29 == 0
            if seam and k < 4:
                col = LOG[0]
            if k == 2 and (b_ + board * 5) % 9 == 0:
                col = LOG[1]
            if k == 1 and ((wx0 + wy0) // 32 + b_) % 13 == 4:
                col = IRON[2]  # nail heads
            # Snow lying along the boards, piled toward the edges.
            sn = _hash(wa // 2, b_ // 3, 31)
            if k < 3 and sn < 0.10:
                col = SNOW[4] if k == 0 else SNOW[3]
            s.set_at((x, y), col)
    left_w, right_w = c.n(-1, 0) == "water", c.n(1, 0) == "water"
    down_w = c.n(0, 1) == "water"
    # Side stringers with snow along their top.
    for side, open_ in ((0, left_w), (1, right_w)):
        if not open_:
            continue
        for y in range(T):
            if side == 0:
                s.set_at((0, y), OUTLINE)
                s.set_at((1, y), LOG[3])
                s.set_at((2, y), SNOW[4] if (wy0 + y) % 7 else SNOW[3])
                s.set_at((3, y), LOG[1])
            else:
                s.set_at((T - 1, y), OUTLINE)
                s.set_at((T - 2, y), LOG[0])
                s.set_at((T - 3, y), LOG[1])
                s.set_at((T - 4, y), SNOW[3] if (wy0 + y) % 7 else SNOW[2])
    if c.n(0, -1) not in ("pier", "water"):
        for x in range(T):
            for y in range(3):
                if y < 2 or (x + y) % 2:
                    s.set_at((x, y), _snow_at(wx0 + x, wy0 + y, 1 if y == 2 else 0))
    if down_w:
        # The deck's front beam, seen edge-on.
        fill(s, LOG[3], 0, T - 6, T, 1)
        fill(s, LOG[2], 0, T - 5, T, 2)
        fill(s, LOG[1], 0, T - 3, T, 2)
        fill(s, OUTLINE, 0, T - 1, T, 1)
        fill(s, SNOW[4], 0, T - 7, T, 1)
        for x in range(0, T, 8):
            fill(s, IRON[2], x + 3, T - 5, 1, 1)
    # Mooring posts at the outer corners of the pier's end.
    if down_w and (left_w or right_w) and not (left_w and right_w):
        px = 3 if left_w else T - 9
        fill(s, OUTLINE, px, 12, 7, 14)
        fill(s, LOG[2], px + 1, 13, 5, 12)
        fill(s, LOG[3], px + 1, 13, 1, 12)
        fill(s, LOG[0], px + 5, 13, 1, 12)
        fill(s, SNOW[5], px + 1, 12, 5, 1)
        fill(s, SNOW[4], px, 13, 7, 1)
        for y in (17, 19):   # rope turns
            fill(s, GRASS[3], px + 1, y, 5, 1)
            fill(s, GRASS[1], px + 1, y + 1, 5, 1)
        fill(s, GRASS[2], px + (6 if left_w else -2), 20, 3, 1)


def _missing(s, c):
    s.fill((255, 0, 255))
    fill(s, (0, 0, 0), 0, 0, T // 2, T // 2)
    fill(s, (0, 0, 0), T // 2, T // 2, T // 2, T // 2)


MAKERS = {
    "snow": snow, "drift": drift, "path": path, "ice": ice, "water": water,
    "pine": pine, "rock": rock, "cliff": cliff, "pirate_fire": pirate_fire,
    "roof": roof, "wall": wall, "chapel": chapel,
    "door": door, "chapel_door": chapel_door, "pier": pier,
}
OUTDOORS = frozenset(MAKERS)  # interiors.py adds the rest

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
