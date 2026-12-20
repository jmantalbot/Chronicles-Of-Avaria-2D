"""Battle backdrops: a painted scene behind the fight.

`backdrop(name, w, h)` returns a w x h surface. `name` comes from the map's
"battle_bg" (default "snowfield"). "title" is the title screen's night scene.

Everything is painted once from small hand-picked ramps, with ordered (Bayer)
dithering only where two bands meet, so the result reads as banded 16-bit
pixel art rather than a smooth gradient.
"""
import math

import pygame

from game.engine.pixel import rnd

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
_cache = {}


def _thr(x, y):
    return (BAYER[y & 3][x & 3] + 0.5) / 16


def _band(ramp, t, x, y, sharp=2.5):
    """Pick a colour from `ramp` for t in [0, 1]: flat bands, dithered seams."""
    v = min(max(t, 0.0), 1.0) * (len(ramp) - 1)
    i = int(v)
    if i >= len(ramp) - 1:
        return ramp[-1]
    f = (v - i - 0.5) * sharp + 0.5
    return ramp[i + 1] if f > _thr(x, y) else ramp[i]


def _noise1(seed, n, step):
    """1-D value noise: a random value every `step` pixels, straight lines between."""
    r = rnd("noise", seed)
    knots = [r.random() for _ in range(n // step + 3)]
    out = []
    for x in range(n):
        i, f = divmod(x, step)
        out.append(knots[i] + (knots[i + 1] - knots[i]) * f / step)
    return out


def _walk(r, n, amp, keep=0.6):
    """A jittery but smooth line: each step moves by -1, 0 or 1, at most `amp` away from zero."""
    v, out = 0, []
    for _ in range(n):
        if r.random() > keep:
            v = max(-amp, min(amp, v + r.choice((-1, 1))))
        out.append(v)
    return out


def _peak(px, w, h_lim, ax, ay, lw, rw, ramp, seed, snow=0.32, sky=None):
    """One mountain: a lit left face and a shadowed right face split by a wandering spine,
    capped with snow whose lower edge comes down in jagged fingers.

    ramp = (rock_shade, rock_lit, snow_shade, snow_lit)."""
    rock_d, rock_l, snow_d, snow_l = ramp
    r = rnd("peak", seed)
    rows = h_lim - ay
    if rows <= 0:
        return
    edge_l = _walk(r, rows, 3)
    edge_r = _walk(r, rows, 3)
    spine = _walk(r, rows, 4, keep=0.5)
    fingers = [v * v * 11 for v in _noise1(f"fing{seed}", w, 4)]
    snow_rows = rows * snow
    for i in range(rows):
        y = ay + i
        if y < 0:
            continue
        t = i / max(1, rows - 1)
        xl = int(ax - lw * t ** 0.9) + edge_l[i]
        xr = int(ax + rw * t ** 0.9) + edge_r[i]
        xs = int(ax + (rw - lw) * 0.25 * t) + spine[i]
        if sky is not None:
            for x in range(max(0, xl), min(w, xr + 1)):
                sky[x] = min(sky[x], y)
        for x in range(max(0, xl), min(w, xr + 1)):
            f = fingers[x]
            lit = x < xs
            if i < snow_rows * 0.55 + f * (1 - t) * 2.2:
                c = snow_l if lit else snow_d
            elif i < snow_rows * 0.55 + f * (1 - t) * 2.2 + 2 and (x + y) % 2:
                c = snow_d if lit else rock_l
            else:
                c = rock_l if lit else rock_d
            px[x, y] = c
        if 0 <= xs < w and i < snow_rows:  # a crisp shadow line down the spine
            px[xs, y] = snow_d if i < snow_rows * 0.55 else rock_d


def _range(px, w, h_lim, peaks, ramp, seed, snow=0.32, sky=None):
    for n, (ax, ay, lw, rw) in enumerate(peaks):
        _peak(px, w, h_lim, ax, ay, lw, rw, ramp, f"{seed}{n}", snow, sky)


def _pine(s, x, base, height, dark, lit, snow=None):
    """A pine: stacked jagged tiers, lit on the left, snow along the top of each bough."""
    tiers = max(2, min(5, height // 6))
    tier_h = height / (tiers + 0.6)
    top = base - height
    r = rnd("pine", x, base, height)
    s.fill(dark, (x, top, 1, 2))
    for k in range(tiers):
        t0 = top + int(k * tier_h)
        th = int(tier_h * 1.6)
        wmax = 1.5 + (k + 1) * height * 0.30 / tiers
        for j in range(th):
            y = t0 + j
            if y >= base:
                break
            half = int(1 + (wmax - 1) * j / th) + (r.random() < 0.3 and j == th - 1)
            s.fill(dark, (x - half, y, half * 2 + 1, 1))
            if lit:
                s.fill(lit, (x - half, y, max(1, half // 2 + 1), 1))
            if snow and j == th - 1 and half > 1:
                s.fill(snow, (x - half, y - 1, half, 1))
    s.fill(dark, (x, base, 1, 2))


def _curtain(px, w, base, height, power, seed, green, violet, top_line=0, x0=0, x1=None, floor=None, hem=True):
    """One curtain of aurora: a bright green hem, rays of uneven length rising into violet."""
    x1 = w if x1 is None else x1
    ray = _noise1(f"ray{seed}", w, 3)
    ray2 = _noise1(f"ray2{seed}", w, 11)
    env = _noise1(f"env{seed}", w, 47)
    for x in range(max(0, x0), min(w, x1)):
        k = (x - x0) / max(1, x1 - x0)
        fade = min(1.0, k * 5, (1 - k) * 5)
        pw = power(x) if callable(power) else power
        a = (0.45 * ray[x] + 0.35 * ray2[x] + 0.35 * env[x]) * pw * fade
        if a < 0.12:
            continue
        yb = int(base(x))
        length = max(3, int(height(x) * (0.45 + 0.75 * ray[x] * ray2[x] + 0.2 * env[x])))
        for y in range(max(top_line, yb - length), yb + 1):
            if floor is not None and y >= floor:
                break
            u = (yb - y) / length
            inten = a * (1 - u) ** 0.7 * (1.0 if hem else min(1.0, 0.2 + u * 3))
            if hem and yb - y < 2:
                inten += 0.35 * a
            if inten < 0.14:
                continue
            ramp = violet if u > 0.48 + 0.25 * _thr(x, y) else green
            new = _band(ramp, (inten - 0.14) / 0.8, x, y, sharp=2)
            if _lum(new) > _lum_int(px[x, y]):
                px[x, y] = new


def _lum(c):
    return c[0] * 3 + c[1] * 6 + c[2]


def _lum_int(v):
    return ((v >> 16) & 255) * 3 + ((v >> 8) & 255) * 6 + (v & 255)


# ------------------------------------------------------------------ battle


DUSK_SKY = [(28, 22, 64), (44, 30, 86), (70, 40, 108), (112, 56, 124), (162, 78, 124),
            (210, 112, 116), (238, 156, 112), (250, 204, 144)]
DUSK_GREEN = [(50, 76, 112), (60, 124, 124), (98, 182, 148), (160, 228, 176)]
DUSK_VIOLET = [(64, 40, 104), (88, 54, 128)]

SNOW = [(150, 150, 204), (176, 178, 222), (200, 204, 236), (220, 226, 246), (236, 242, 252)]
SNOW_WARM = [(196, 160, 200), (214, 186, 216), (230, 210, 228)]


def _snowfield(w, h):
    s = pygame.Surface((w, h))
    horizon = 118
    px = pygame.PixelArray(s)

    # Sky: dusk, the sun just gone behind the hills on the left.
    for y in range(horizon + 1):
        for x in range(w):
            t = (y / horizon) ** 1.35 + 0.12 * (1 - x / w) - 0.06
            px[x, y] = _band(DUSK_SKY, t, x, y)

    # Stars coming out in the upper sky.
    r = rnd("dusk-stars")
    for _ in range(80):
        x, y = r.randrange(w), int(r.random() ** 1.8 * 56)
        px[x, y] = (236, 226, 250) if r.random() < 0.25 else (130, 116, 182)

    # The first of the Notre Luminas, rising in the north-east as the light goes.
    _curtain(px, w, base=lambda x: 76 - 0.13 * (x - 300) + 5 * math.sin(x * 0.028),
             height=lambda x: 18 + 0.11 * (x - 300), power=0.95, seed="dusk",
             green=DUSK_GREEN, violet=DUSK_VIOLET, x0=290, x1=w + 60)

    # Far mountains: violet, their left faces still pink with afterglow.
    far = [(404, 46, 92, 84), (150, 54, 84, 74), (560, 62, 76, 84), (40, 70, 70, 64), (262, 76, 64, 56),
           (630, 74, 50, 50)]
    _range(px, w, horizon + 6, far, ((86, 62, 122), (126, 86, 150), (156, 126, 186), (246, 192, 196)), "far")
    # Near hills: deeper blue, low and rolling.
    near = [(96, 94, 110, 120), (330, 98, 120, 110), (500, 92, 100, 120), (640, 96, 80, 60)]
    _range(px, w, horizon + 6, near, ((58, 50, 102), (84, 68, 128), (128, 116, 178), (204, 176, 214)), "near",
           snow=0.7)
    px.close()

    # A pine wood along the horizon, a dark band the snowfield runs up to.
    r = rnd("treeline")
    wood, wood_lit = (38, 36, 80), (70, 52, 104)
    for x in range(-4, w + 4, 4):
        tall = (x // 70) % 3 != 1
        hgt = r.randint(10, 18) if tall else r.randint(5, 9)
        _pine(s, x + r.randint(-1, 1), horizon + 5 + r.randint(0, 2), hgt, wood, wood_lit if x < w * 0.7 else None)
    s.fill(wood, (0, horizon + 3, w, 4))

    # The snowfield: calm, wide bands, brighter toward the viewer; pink where it faces the afterglow.
    px = pygame.PixelArray(s)
    g0 = horizon + 7
    for y in range(g0, h):
        t = (y - g0) / (h - g0)
        for x in range(w):
            wave = math.sin(x * 0.011 + 1.3 + y * 0.02) * 0.05 + math.sin(x * 0.027 + 4.0) * 0.03
            warm_reach = 16 - x * 0.04 + 2 * math.sin(x * 0.05)
            if y - g0 < warm_reach:
                c = _band(SNOW_WARM, (y - g0) / max(1, warm_reach) + wave, x, y)
            else:
                c = _band(SNOW, 0.08 + (t ** 0.7 + wave) * 0.92, x, y, sharp=2)
            px[x, y] = c
    # Drift crests: long low lines of light with a blue shadow tucked under them.
    for cx, cy, length, depth in ((40, 150, 130, 4), (280, 140, 150, 3), (470, 150, 120, 4), (200, 246, 170, 5),
                                  (540, 248, 130, 4), (-20, 232, 110, 4), (370, 240, 90, 3)):
        for i in range(length):
            x = cx + i
            if not 0 <= x < w:
                continue
            k = i / length
            y = int(cy - depth * math.sin(k * math.pi))
            if 0 <= y < h - 2:
                px[x, y] = SNOW[-1]
                if 0.12 < k < 0.88:
                    px[x, y + 1] = SNOW[1] if y > 200 else SNOW[2]
                    if 0.35 < k < 0.65 and x % 2:
                        px[x, y + 2] = SNOW[1] if y > 200 else SNOW[2]
    # Sparkles, a handful, where the last light catches ice.
    r = rnd("sparkle")
    for _ in range(40):
        x, y = r.randrange(w), r.randrange(g0 + 8, h)
        px[x, y] = (255, 255, 255)
    # Tufts of dry grass poking through at the edges, away from the fighters.
    for x0, y0 in ((14, 140), (36, 148), (612, 136), (626, 146), (300, 132), (330, 134), (8, 244), (628, 240)):
        for dx, dy in ((0, 0), (1, -1), (2, 0), (3, -2), (4, 0)):
            px[x0 + dx, y0 + dy] = (122, 96, 116)
            px[x0 + dx, y0 + dy + 1] = (92, 78, 108)
    px.close()
    return s


# ------------------------------------------------------------------ title


NIGHT_SKY = [(6, 6, 22), (10, 10, 32), (14, 14, 44), (20, 20, 58), (26, 28, 74), (30, 40, 86), (34, 58, 96)]
GREEN = [(24, 60, 74), (30, 104, 90), (46, 160, 112), (114, 226, 154), (200, 255, 214)]
VIOLET = [(42, 24, 80), (70, 36, 114), (110, 56, 150), (156, 88, 188)]
WATER_LINE = 262


def _house(s, x, base, w, hgt, wall, wall_dark, roof, roof_dark, window, door=True, seed=0):
    """A little wooden house at night: snow on the roof, warm light in the windows."""
    roof_h = w // 2 + 1
    s.fill(wall_dark, (x, base - hgt, w, hgt))
    s.fill(wall, (x, base - hgt, w - 3, hgt))
    cx = x + w // 2
    for i in range(roof_h):  # a steep snowy roof, lit on the left slope
        y = base - hgt - roof_h + i
        half = i + 1
        s.fill(roof_dark, (cx - half, y, half * 2, 1))
        s.fill(roof, (cx - half, y, half, 1))
    s.fill((26, 22, 40), (x - 1, base - hgt, w + 2, 1))
    r = rnd("house", seed)
    for wx in range(x + 2, x + w - 5, 6):
        if r.random() < 0.85:
            s.fill(window, (wx, base - hgt + 3, 3, 3))
            s.set_at((wx, base - hgt + 3), (255, 240, 190))
    if door:
        s.fill((255, 170, 90) if seed % 2 else (36, 24, 32), (x + w - 7, base - 5, 3, 5))


def _title(w, h):
    s = pygame.Surface((w, h))
    px = pygame.PixelArray(s)

    # Night sky, deepest at the top, a faint green glow low in the north.
    for y in range(WATER_LINE):
        for x in range(w):
            t = (y / WATER_LINE) ** 1.6 + 0.03 * math.sin(x * 0.012)
            px[x, y] = _band(NIGHT_SKY, t, x, y)

    # Stars: many small, a few bright with a cross of light.
    r = rnd("stars")
    for _ in range(240):
        x, y = r.randrange(w), int(r.random() ** 1.5 * 230)
        px[x, y] = (80, 88, 140) if (y > 140 or r.random() < 0.6) else (196, 204, 240)
    for x, y in ((40, 22), (190, 34), (566, 18), (606, 92), (76, 96), (470, 30), (300, 14), (120, 150)):
        px[x, y] = (255, 255, 255)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            px[x + dx, y + dy] = (140, 150, 214)

    # The Notre Luminas: a far violet drapery behind, then the great green curtain sweeping
    # in an arc under the title, its hem glowing just above the head of the fjord.
    _curtain(px, w, base=lambda x: 118 - 0.2 * (x - 420) + 4 * math.sin(x * 0.05),
             height=lambda x: 30 + 0.12 * (x - 420), power=0.5, seed="back",
             green=GREEN[:3], violet=VIOLET[:3], x0=400, x1=w + 60, hem=False)
    _curtain(px, w, base=lambda x: 192 - 124 * ((x - 330) / 330) ** 4 + 5 * math.sin(x * 0.021 + 0.5),
             height=lambda x: 38 + 100 * ((x - 330) / 330) ** 4, seed="main",
             power=lambda x: 0.85 + 0.25 * math.sin((x - 60) / w * math.pi),
             green=GREEN, violet=VIOLET, x0=-30, x1=w + 30)

    # Far mountains at the head of the fjord, their snow lit green by the aurora.
    sky = [h] * w
    far = [(306, 200, 70, 64), (190, 214, 70, 60), (420, 208, 60, 70), (250, 222, 50, 50), (372, 222, 50, 40),
           (510, 218, 70, 60)]
    _range(px, w, WATER_LINE, far, ((22, 24, 58), (34, 42, 84), (52, 74, 116), (112, 176, 164)), "tfar", 0.4)
    # The fjord walls: tall dark cliffs on either side, framing the view up the water.
    cliffs = [(-30, 128, 40, 300), (96, 168, 70, 130), (676, 118, 290, 40), (548, 152, 120, 70)]
    _range(px, w, WATER_LINE, cliffs, ((10, 12, 32), (22, 28, 62), (38, 52, 92), (84, 144, 142)), "tcliff",
           0.22, sky)
    px.close()

    # Pine forest down the lower slopes to the shore, rimmed with aurora light.
    r = rnd("tpines")
    dark, lit, snow = (8, 10, 26), (24, 52, 64), (60, 96, 110)
    for x in list(range(0, 262, 4)) + list(range(398, 640, 4)):
        x += r.randint(-1, 1)
        if not 0 <= x < w or sky[x] > WATER_LINE - 14:
            continue
        # a dense wood along the shore, thinning out as it climbs the slope
        y = WATER_LINE - r.choice((0, 0, 1, 2, 4, 7))
        if y - 12 > sky[x] and r.random() < 0.85:
            _pine(s, x, y, r.choice((8, 10, 11, 13, 15, 18)), dark, lit, snow)
        y2 = WATER_LINE - r.randint(10, 22)
        cluster = math.sin(x * 0.045) > 0.2
        if cluster and y2 - 12 > sky[x] + 6:
            _pine(s, x + 2, y2, r.randint(8, 13), dark, lit, snow)

    # Sealenski on its shelf at the foot of the eastern cliff: houses, the church, warm windows.
    s.fill((44, 56, 96), (436, WATER_LINE - 8, 204, 8))
    s.fill((96, 130, 150), (436, WATER_LINE - 8, 204, 1))
    for i in range(436, 640, 2):
        s.set_at((i, WATER_LINE - 7), (66, 88, 122))
    wall, wall_d = (62, 46, 60), (40, 30, 46)
    roof, roof_d = (156, 190, 200), (80, 100, 140)
    win = (255, 204, 110)
    _house(s, 446, WATER_LINE - 7, 16, 9, wall, wall_d, roof, roof_d, win, seed=1)
    _house(s, 468, WATER_LINE - 7, 22, 11, wall, wall_d, roof, roof_d, win, seed=2)
    _house(s, 498, WATER_LINE - 7, 26, 12, (70, 66, 88), (46, 42, 64), roof, roof_d, win, door=False, seed=3)
    sx = 524  # the church tower, its steeple and its cross catching the light
    s.fill((46, 42, 64), (sx, WATER_LINE - 34, 9, 27))
    s.fill((70, 66, 88), (sx, WATER_LINE - 34, 6, 27))
    s.fill(win, (sx + 2, WATER_LINE - 28, 3, 5))
    for i in range(12):
        half = i * 5 // 12 + 1
        s.fill(roof_d, (sx + 4 - half, WATER_LINE - 46 + i, half * 2 + 1, 1))
        s.fill(roof, (sx + 4 - half, WATER_LINE - 46 + i, half, 1))
    s.fill((255, 226, 150), (sx + 4, WATER_LINE - 54, 1, 8))
    s.fill((255, 226, 150), (sx + 2, WATER_LINE - 52, 5, 1))
    _house(s, 548, WATER_LINE - 7, 18, 10, wall, wall_d, roof, roof_d, win, seed=4)
    _house(s, 572, WATER_LINE - 7, 24, 12, wall, wall_d, roof, roof_d, win, seed=5)
    _house(s, 604, WATER_LINE - 7, 18, 9, wall, wall_d, roof, roof_d, win, seed=6)
    for cx, cy in ((484, WATER_LINE - 31), (590, WATER_LINE - 32)):  # chimneys and their smoke
        s.fill((30, 24, 36), (cx, cy + 2, 2, 4))
        for i, (dx, dy) in enumerate(((0, -1), (-2, -4), (-5, -7), (-9, -9), (-14, -10))):
            s.fill((70, 82, 118) if i < 2 else (52, 60, 100) if i < 4 else (40, 46, 86), (cx + dx, cy + dy, 3, 2))
    s.fill((34, 26, 36), (454, WATER_LINE - 2, 46, 2))  # the pier
    for i in range(454, 500, 6):
        s.fill((22, 18, 28), (i, WATER_LINE, 1, 4))

    # The fjord: the whole night mirrored in still water, broken by slow ripples.
    src = s.copy()
    px = pygame.PixelArray(s)
    spx = pygame.PixelArray(src)
    for y in range(WATER_LINE, h):
        d = y - WATER_LINE
        sy = max(0, WATER_LINE - 1 - int(d * 1.1))
        dark = 0.6 - 0.2 * (d / (h - WATER_LINE))
        shift = int(round(2 * math.sin(d * 0.8)))
        for x in range(w):
            v = spx[min(w - 1, max(0, x + shift)), sy]
            calm = ((x + d * 13 + (d * d) // 2) // 5) % 7 == 0 and d > 1
            k = dark * (0.6 if calm else 1.0)
            px[x, y] = (int(((v >> 16) & 255) * k + 4), int(((v >> 8) & 255) * k + 8),
                        int((v & 255) * k + 20))
    del spx
    # Bright glints on the ripples where the hem and the windows touch the water.
    r = rnd("ripples")
    for _ in range(420):
        x = int(min(w - 7, max(0, r.gauss(330, 150))))
        y = WATER_LINE + 2 + int(r.random() ** 1.4 * (h - WATER_LINE - 3))
        v = px[x, y]
        if _lum_int(v) > 560:
            warm = (v >> 16) & 255 > (v >> 8) & 255
            for i in range(r.randint(2, 6)):
                px[x + i, y] = (255, 214, 140) if warm else (150, 230, 186)
    px.close()

    # A snowy bank in the left foreground with tall pines, framing the scene; a low drift on the right.
    px = pygame.PixelArray(s)
    for x in range(0, 210):
        top = int(296 + 0.0026 * x * x + 3 * math.sin(x * 0.07))
        for y in range(top, h):
            d = y - top
            px[x, y] = (156, 198, 204) if d < 2 else (104, 132, 166) if d < 7 or (d < 10 and (x + y) % 2) else (
                66, 84, 132)
    for x in range(556, w):
        top = int(340 - (x - 556) * 0.32 + 2 * math.sin(x * 0.2))
        for y in range(top, h):
            d = y - top
            px[x, y] = (156, 198, 204) if d < 2 else (104, 132, 166) if d < 5 or (d < 7 and (x + y) % 2) else (
                66, 84, 132)
    px.close()
    for rx, ry, rw in ((590, 330, 9), (618, 324, 7)):  # rocks breaking through the drift
        for i in range(rw // 2 + 1):
            s.fill((20, 24, 50), (rx - i, ry + i, rw - 2 * (rw // 2 - i) + 2 * i // 2 + 1, 1))
        s.fill((70, 96, 130), (rx - 1, ry, 2, 1))
    for x, base, hgt in ((24, 334, 124), (62, 318, 88), (104, 312, 48), (6, 354, 74)):
        _pine(s, x, base, hgt, (5, 7, 18), (26, 56, 66), (64, 100, 116))
    return s


MAKERS = {"snowfield": _snowfield, "title": _title}


def backdrop(name, w, h):
    key = (name, w, h)
    if key not in _cache:
        _cache[key] = MAKERS.get(name, _snowfield)(w, h)
    return _cache[key]
