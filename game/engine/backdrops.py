"""Battle backdrops: a painted scene behind the fight.

`backdrop(name, w, h)` returns a w x h surface. `name` comes from the map's
"battle_bg" (default "snowfield"). "title" is the title screen's night scene.

Everything is painted once from small hand-picked ramps, with ordered (Bayer)
dithering only where two bands meet, so the result reads as banded 16-bit
pixel art rather than a smooth gradient.
"""
import math

import pygame

from game.engine.pixel import ellipse_pixels, rnd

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


NIGHT_SLATE = [(12, 12, 22), (16, 16, 28), (22, 22, 36), (28, 30, 46), (38, 42, 58), (52, 58, 76),
               (70, 78, 96), (88, 96, 114)]
CLOUD = [(18, 18, 30), (26, 27, 40), (40, 42, 58)]  # body, underside, the rare lit rim
EERIE_GREEN = [(30, 46, 52), (40, 66, 64), (58, 92, 80), (88, 124, 104)]
EERIE_VIOLET = [(32, 28, 48), (44, 38, 62)]

SNOW = [(52, 58, 76), (66, 72, 92), (80, 88, 108), (96, 104, 126), (112, 120, 140), (130, 138, 158)]
SNOW_EDGE = (176, 184, 200)
SNOW_SHADOW = (56, 62, 82)


def _clouds(px, w, y_lo, y_hi, count, seed, colors=None):
    """Overcast: long, thin lenses of stratus, layered; dark bodies, a cold lit underside."""
    body, under, rim = colors or CLOUD
    r = rnd("clouds", seed)
    for _ in range(count):
        cy = r.randint(y_lo, y_hi)
        length = r.randint(80, 260)
        cx = r.randint(-60, w + 60)
        thick = r.uniform(2.5, 3.5 + 7 * (1 - (cy - y_lo) / max(1, y_hi - y_lo)))
        bumps = _noise1(f"cl{seed}{cx}{cy}", length + 1, 9)
        for i in range(length):
            x = cx - length // 2 + i
            if not 0 <= x < w:
                continue
            k = (i / length) * 2 - 1
            half = thick * math.sqrt(max(0.0, 1 - k * k))
            up = int(half * (0.6 + 0.8 * bumps[i]))
            down = int(half * 0.45)
            for y in range(max(0, cy - up), cy + down + 1):
                if y >= cy + down - 0 and down > 0:
                    c = under
                elif y == cy - up and bumps[i] > 0.75 and (x % 2 or up > 3):
                    c = rim
                else:
                    c = body
                px[x, y] = c


def _snowfield(w, h):
    s = pygame.Surface((w, h))
    horizon = 118
    px = pygame.PixelArray(s)

    # Sky: a cold, overcast nightfall; the last grey light lies low behind the mountains.
    for y in range(horizon + 1):
        for x in range(w):
            t = (y / horizon) ** 1.15 + 0.04 * math.sin(x * 0.009 + 1)
            px[x, y] = _band(NIGHT_SLATE, t, x, y)

    # A few stars in a tear in the cloud.
    r = rnd("dusk-stars")
    for _ in range(40):
        x, y = r.randint(200, 470), r.randint(14, 70)
        px[x, y] = (150, 156, 176) if r.random() < 0.25 else (70, 74, 96)

    # The Notre Luminas, thin and sickly through the gap: more omen than wonder.
    _curtain(px, w, base=lambda x: 74 - 0.06 * (x - 200) + 6 * math.sin(x * 0.025),
             height=lambda x: 46 + 10 * math.sin(x * 0.02), power=0.75, seed="dusk",
             green=EERIE_GREEN, violet=EERIE_VIOLET, x0=200, x1=480, hem=False)

    # The overcast rolling over the top of the sky and the peaks.
    _clouds(px, w, 0, 26, 18, "battle-hi")
    _clouds(px, w, 24, 76, 16, "battle-lo")

    # Mountains looming close: tall, dark, their snow grey in the dead light.
    far = [(92, 26, 120, 96), (520, 20, 120, 130), (300, 50, 90, 80), (640, 50, 70, 60), (-10, 56, 60, 80)]
    _range(px, w, horizon + 6, far, ((20, 20, 34), (32, 34, 48), (54, 60, 80), (112, 120, 140)), "far", 0.4)
    # Mist lying in the valley at the mountains' feet, cutting them off from the plain.
    for y in range(84, horizon + 6):
        k = (y - 84) / (horizon - 84)
        for x in range(w):
            if k + 0.25 * math.sin(x * 0.023 + y * 0.1) > 0.55 + 0.6 * _thr(x, y) * (1 - k):
                px[x, y] = (46, 50, 66) if k < 0.8 else (54, 60, 78)
    near = [(200, 82, 130, 120), (420, 88, 120, 120), (30, 92, 80, 100), (620, 90, 90, 60)]
    _range(px, w, horizon + 6, near, ((16, 16, 28), (26, 28, 42), (44, 50, 68), (82, 90, 110)), "near", 0.5)
    px.close()

    # A black pine wood along the horizon: tall, dense and sharp.
    r = rnd("treeline")
    wood, wood_lit = (10, 11, 20), (22, 26, 38)
    for x in range(-4, w + 4, 3):
        tall = (x // 80) % 3 != 1
        hgt = r.randint(14, 26) if tall else r.randint(8, 14)
        _pine(s, x + r.randint(-1, 1), horizon + 6 + r.randint(0, 3), hgt, wood, wood_lit)
    s.fill(wood, (0, horizon + 4, w, 5))

    # The snowfield: grey-blue, palest out by the wood where it holds the last light,
    # sinking into shadow toward the viewer.
    px = pygame.PixelArray(s)
    g0 = horizon + 8
    for y in range(g0, h):
        t = (y - g0) / (h - g0)
        for x in range(w):
            wave = math.sin(x * 0.011 + 1.3 + y * 0.02) * 0.05 + math.sin(x * 0.027 + 4.0) * 0.03
            # lightest a little way out from the trees, darker at the wood's foot and in the foreground
            v = 0.62 + 0.38 * min(1.0, (y - g0) / 10) - 0.75 * t ** 1.3 + wave
            px[x, y] = _band(SNOW, v, x, y, sharp=2)
    # The wood's long shadow lies across the near edge of the field.
    for x in range(w):
        reach = 3 + int(3 * (math.sin(x * 0.07) + 1))
        for y in range(g0, g0 + reach):
            if y < g0 + reach - 2 or (x + y) % 2:
                px[x, y] = SNOW_SHADOW
    # Drift crests: a hard line of light with shadow tucked under it.
    for cx, cy, length, depth in ((40, 160, 130, 4), (300, 146, 150, 3), (480, 158, 120, 4), (220, 300, 170, 5),
                                  (520, 318, 130, 4), (-20, 280, 110, 4), (380, 260, 90, 3)):
        for i in range(length):
            x = cx + i
            if not 0 <= x < w:
                continue
            k = i / length
            y = int(cy - depth * math.sin(k * math.pi))
            if 0 <= y < h - 3:
                lit = SNOW_EDGE if 0.3 < k < 0.7 else SNOW[-1]
                px[x, y] = lit if y < 200 else SNOW[-2]
                if 0.12 < k < 0.88:
                    px[x, y + 1] = SNOW[0]
                    if 0.35 < k < 0.65 and x % 2:
                        px[x, y + 2] = SNOW[0]
    # Wind-scoured streaks, longer as they come toward the viewer.
    r = rnd("streaks")
    for _ in range(90):
        y = g0 + 6 + int(r.random() ** 0.8 * (h - g0 - 8))
        x = r.randrange(w)
        length = int(4 + (y - g0) * 0.12 * r.random() + r.randint(0, 6))
        v = px[min(x, w - 1), y]
        for i in range(length):
            if x + i < w and (i < length - 2 or (x + i) % 2):
                idx = next((j for j, c in enumerate(SNOW) if (c[0] << 16 | c[1] << 8 | c[2]) == v), None)
                if idx is not None:
                    px[x + i, y] = SNOW[max(0, idx - 1)] if r.random() < 0.9 else SNOW[min(5, idx + 1)]
    # Ice glints, sparse and cold.
    r = rnd("sparkle")
    for _ in range(24):
        x, y = r.randrange(w), r.randrange(g0 + 8, 240)
        px[x, y] = (150, 158, 176)
    # Dead grass and stones breaking through at the edges, away from the fighters.
    for x0, y0 in ((14, 150), (36, 158), (612, 146), (626, 156), (330, 136), (300, 140)):
        for dx, dy in ((0, 0), (1, -2), (2, 0), (3, -3), (4, -1), (5, 0)):
            px[x0 + dx, y0 + dy] = (74, 66, 60)
            px[x0 + dx, y0 + dy + 1] = (46, 42, 46)
    for x0, y0, rw in ((590, 176, 9), (24, 196, 7), (606, 182, 5)):
        for i in range(rw // 2 + 1):
            for xx in range(x0 - i, x0 + i + 1):
                px[xx, y0 + i] = (44, 46, 58) if xx < x0 else (28, 28, 40)
        for xx in range(x0 - rw // 2 - 1, x0 + rw // 2 + 2):
            px[xx, y0 + rw // 2 + 1] = SNOW[0]
        px[x0, y0] = (94, 96, 108)
    px.close()
    return s


# ------------------------------------------------------------------ title


NIGHT_SKY = [(8, 8, 16), (11, 11, 20), (14, 14, 25), (18, 19, 31), (23, 25, 38), (28, 32, 46), (34, 42, 54)]
GREEN = [(24, 40, 46), (32, 58, 58), (44, 84, 74), (74, 128, 104), (140, 184, 152)]
VIOLET = [(26, 22, 38), (36, 30, 52), (50, 42, 70), (66, 56, 88)]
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
    s.fill((20, 18, 26), (x - 1, base - hgt, w + 2, 1))
    r = rnd("house", seed)
    for wx in range(x + 2, x + w - 5, 6):  # few windows still lit, small against the dark
        if r.random() < 0.45:
            s.fill((120, 60, 30), (wx, base - hgt + 3, 2, 3))
            s.fill(window, (wx, base - hgt + 4, 2, 2))
    if door:
        s.fill((26, 20, 22), (x + w - 7, base - 5, 3, 5))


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
        px[x, y] = (48, 52, 70) if (y > 140 or r.random() < 0.7) else (120, 126, 146)
    for x, y in ((190, 44), (606, 92), (76, 96)):
        px[x, y] = (196, 200, 212)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            px[x + dx, y + dy] = (72, 76, 96)

    # The Notre Luminas: a far violet drapery behind, then the great green curtain sweeping
    # in an arc under the title, its hem glowing just above the head of the fjord.
    _curtain(px, w, base=lambda x: 118 - 0.2 * (x - 420) + 4 * math.sin(x * 0.05),
             height=lambda x: 30 + 0.12 * (x - 420), power=0.5, seed="back",
             green=GREEN[:3], violet=VIOLET[:3], x0=400, x1=w + 60, hem=False)
    _curtain(px, w, base=lambda x: 192 - 124 * ((x - 330) / 330) ** 4 + 5 * math.sin(x * 0.021 + 0.5),
             height=lambda x: 38 + 100 * ((x - 330) / 330) ** 4, seed="main",
             power=lambda x: 0.85 + 0.25 * math.sin((x - 60) / w * math.pi),
             green=GREEN, violet=VIOLET, x0=-30, x1=w + 30)

    # A low overcast pressing down from the top of the sky, veiling the aurora's crown.
    _clouds(px, w, 0, 30, 14, "title", ((11, 11, 19), (17, 18, 27), (26, 28, 38)))

    # Far mountains at the head of the fjord, their snow lit green by the aurora.
    sky = [h] * w
    far = [(306, 200, 70, 64), (190, 214, 70, 60), (420, 208, 60, 70), (250, 222, 50, 50), (372, 222, 50, 40),
           (510, 218, 70, 60)]
    _range(px, w, WATER_LINE, far, ((18, 19, 32), (28, 32, 46), (46, 54, 70), (92, 112, 114)), "tfar", 0.4)
    # The fjord walls: tall dark cliffs on either side, framing the view up the water.
    cliffs = [(-30, 128, 40, 300), (96, 168, 70, 130), (676, 118, 290, 40), (548, 152, 120, 70)]
    _range(px, w, WATER_LINE, cliffs, ((9, 9, 16), (18, 19, 30), (32, 36, 50), (70, 84, 92)), "tcliff",
           0.22, sky)
    px.close()

    # Pine forest down the lower slopes to the shore, rimmed with aurora light.
    r = rnd("tpines")
    dark, lit, snow = (7, 8, 14), (16, 22, 28), (40, 46, 58)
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
    s.fill((34, 38, 52), (436, WATER_LINE - 8, 204, 8))
    s.fill((84, 92, 110), (436, WATER_LINE - 8, 204, 1))
    for i in range(436, 640, 2):
        s.set_at((i, WATER_LINE - 7), (52, 58, 76))
    wall, wall_d = (50, 38, 36), (32, 25, 27)
    roof, roof_d = (112, 120, 136), (58, 64, 82)
    win = (240, 184, 96)
    _house(s, 446, WATER_LINE - 7, 16, 9, wall, wall_d, roof, roof_d, win, seed=1)
    _house(s, 468, WATER_LINE - 7, 22, 11, wall, wall_d, roof, roof_d, win, seed=2)
    _house(s, 498, WATER_LINE - 7, 26, 12, (54, 54, 66), (36, 36, 46), roof, roof_d, win, door=False, seed=3)
    sx = 524  # the church tower, its steeple and its cross catching the light
    s.fill((36, 36, 46), (sx, WATER_LINE - 34, 9, 27))
    s.fill((54, 54, 66), (sx, WATER_LINE - 34, 6, 27))
    s.fill(win, (sx + 2, WATER_LINE - 28, 3, 5))
    for i in range(12):
        half = i * 5 // 12 + 1
        s.fill(roof_d, (sx + 4 - half, WATER_LINE - 46 + i, half * 2 + 1, 1))
        s.fill(roof, (sx + 4 - half, WATER_LINE - 46 + i, half, 1))
    s.fill((140, 112, 64), (sx + 4, WATER_LINE - 54, 1, 8))
    s.fill((140, 112, 64), (sx + 2, WATER_LINE - 52, 5, 1))
    _house(s, 548, WATER_LINE - 7, 18, 10, wall, wall_d, roof, roof_d, win, seed=4)
    _house(s, 572, WATER_LINE - 7, 24, 12, wall, wall_d, roof, roof_d, win, seed=5)
    _house(s, 604, WATER_LINE - 7, 18, 9, wall, wall_d, roof, roof_d, win, seed=6)
    for cx, cy in ((484, WATER_LINE - 31), (590, WATER_LINE - 32)):  # chimneys and their smoke
        s.fill((30, 24, 36), (cx, cy + 2, 2, 4))
        for i, (dx, dy) in enumerate(((0, -1), (-2, -4), (-5, -7), (-9, -9), (-14, -10))):
            s.fill((50, 54, 66) if i < 2 else (38, 42, 54) if i < 4 else (28, 32, 42), (cx + dx, cy + dy, 3, 2))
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
            px[x, y] = (int(((v >> 16) & 255) * k * 0.85 + 6), int(((v >> 8) & 255) * k * 0.85 + 10),
                        int((v & 255) * k * 0.85 + 18))
    del spx
    # Bright glints on the ripples where the hem and the windows touch the water.
    r = rnd("ripples")
    for _ in range(420):
        x = int(min(w - 7, max(0, r.gauss(330, 150))))
        y = WATER_LINE + 2 + int(r.random() ** 1.4 * (h - WATER_LINE - 3))
        v = px[x, y]
        if _lum_int(v) > 380:
            warm = (v >> 16) & 255 > (v >> 8) & 255
            for i in range(r.randint(2, 6)):
                px[x + i, y] = (200, 120, 50) if warm else (78, 108, 100)
    px.close()

    # A snowy bank in the left foreground with tall pines, framing the scene; a low drift on the right.
    px = pygame.PixelArray(s)
    for x in range(0, 210):
        top = int(296 + 0.0026 * x * x + 3 * math.sin(x * 0.07))
        for y in range(top, h):
            d = y - top
            px[x, y] = (138, 146, 166) if d < 2 else (72, 78, 98) if d < 7 or (d < 10 and (x + y) % 2) else (
                44, 48, 64)
    for x in range(556, w):
        top = int(340 - (x - 556) * 0.32 + 2 * math.sin(x * 0.2))
        for y in range(top, h):
            d = y - top
            px[x, y] = (138, 146, 166) if d < 2 else (72, 78, 98) if d < 5 or (d < 7 and (x + y) % 2) else (
                44, 48, 64)
    px.close()
    for rx, ry, rw in ((590, 330, 9), (618, 324, 7)):  # rocks breaking through the drift
        for i in range(rw // 2 + 1):
            s.fill((16, 16, 26), (rx - i, ry + i, rw - 2 * (rw // 2 - i) + 2 * i // 2 + 1, 1))
        s.fill((66, 68, 82), (rx - 1, ry, 2, 1))
    for x, base, hgt in ((24, 334, 124), (62, 318, 88), (104, 312, 48), (6, 354, 74)):
        _pine(s, x, base, hgt, (5, 6, 11), (16, 22, 28), (48, 54, 68))
    return s


# ------------------------------------------------------------------ the beach, the night of the raid


SEA = [(8, 10, 18), (12, 15, 26), (17, 22, 35), (24, 31, 46), (34, 43, 60)]
BASALT = [(9, 9, 15), (15, 15, 23), (23, 23, 33), (33, 34, 45), (47, 49, 61), (66, 69, 82)]
EMBER = [(44, 18, 20), (92, 34, 24), (160, 70, 32), (216, 128, 52), (246, 206, 122)]


def _glow(px, w, h, cx, cy, radius, strength, squash=1.0):
    """Firelight falling on what is already painted, in dithered steps."""
    for y in range(max(0, int(cy - radius * squash)), min(h, int(cy + radius * squash))):
        for x in range(max(0, cx - radius), min(w, cx + radius)):
            d = math.hypot(x - cx, (y - cy) / squash) / radius
            v = (1 - d) * strength * 4
            if v <= 0:
                continue
            k = (int(v) + (v % 1 > _thr(x, y))) / 4
            c = px[x, y]
            r, g, b = (c >> 16) & 255, (c >> 8) & 255, c & 255
            px[x, y] = (min(255, int(r + 120 * k)), min(255, int(g + 52 * k)), min(255, int(b + 14 * k)))


def _bonfire(s, x, base, size, seed):
    """A pirate fire: oil burning on a heap of driftwood."""
    r = rnd("bonfire", seed)
    for i in range(7):
        a = -0.9 + i * 0.3
        pygame.draw.line(s, (20, 14, 18), (x + a * size, base), (x - a * size * 0.4, base - size * 0.5), 3)
        pygame.draw.line(s, (60, 38, 30), (x + a * size, base - 1), (x - a * size * 0.4, base - size * 0.5 - 1))
    for k, color in enumerate(EMBER[1:]):
        shrink = 1 - k * 0.22
        for i in range(-3, 4):
            fx = x + i * size * 0.2 * shrink
            top = base - size * shrink * (2.3 - abs(i) * 0.45) * (0.8 + 0.4 * r.random())
            wd = size * 0.26 * shrink
            lean = size * 0.18
            pygame.draw.polygon(s, color, [(fx - wd, base - 3), (fx - wd * 0.8, base - size * 0.5), (fx + lean, top),
                                           (fx + wd, base - size * 0.5), (fx + wd, base - 3)])
    for _ in range(int(size * 1.4)):
        ex, ey = x + r.randint(-size, size + 14), base - r.randint(size, size * 5)
        s.fill(EMBER[r.randint(1, 3)], (ex, ey, 1, 1))


def _galley(s, x, y):
    """The pirates' ship lying off the rocks: a black hull, furled sail, two lamps."""
    hull, lit = (7, 7, 13), (24, 26, 38)
    pygame.draw.polygon(s, hull, [(x - 88, y - 20), (x - 70, y - 13), (x + 58, y - 13), (x + 84, y - 27),
                                  (x + 72, y + 2), (x - 66, y + 2)])
    pygame.draw.polygon(s, hull, [(x + 52, y - 14), (x + 54, y - 25), (x + 82, y - 28), (x + 80, y - 12)])
    pygame.draw.lines(s, lit, False, [(x - 88, y - 21), (x - 70, y - 14), (x + 52, y - 14), (x + 54, y - 26),
                                      (x + 83, y - 28)])
    pygame.draw.line(s, (16, 16, 25), (x - 68, y - 7), (x + 74, y - 7))
    for mx, top in ((x - 32, 60), (x + 24, 72)):
        pygame.draw.line(s, hull, (mx, y - 13), (mx, y - top), 2)
        pygame.draw.line(s, hull, (mx - 27, y - top + 12), (mx + 27, y - top + 9), 3)
        pygame.draw.line(s, lit, (mx - 27, y - top + 10), (mx + 27, y - top + 7))
        for dx in (-44, -22, 22, 44):
            pygame.draw.line(s, (13, 13, 21), (mx, y - top + 2), (mx + dx, y - 14))
    for i in range(9):  # oars at rest
        ox = x - 54 + i * 12
        pygame.draw.line(s, (15, 15, 23), (ox, y - 5), (ox - 7, y + 5))
    for lx, ly in ((x + 79, y - 34), (x - 84, y - 26)):
        s.fill(EMBER[2], (lx - 1, ly - 1, 3, 4))
        s.fill(EMBER[4], (lx, ly, 1, 2))


def _beach(w, h, fires=0):
    s = pygame.Surface((w, h))
    horizon, shore = 92, 142
    px = pygame.PixelArray(s)
    for y in range(horizon):
        for x in range(w):
            px[x, y] = _band(NIGHT_SKY[:5], (y / horizon) ** 1.3 + 0.05 * math.sin(x * 0.011), x, y)
    r = rnd("raid-stars")
    for _ in range(46):
        px[r.randrange(w), r.randrange(60)] = r.choice(((58, 62, 84), (96, 102, 126)))
    _clouds(px, w, 0, 74, 26, "raid")
    for y in range(horizon, shore + 14):
        for x in range(w):
            t = (y - horizon) / (shore - horizon)
            v = 0.34 + 0.2 * t + 0.16 * math.sin(x * 0.05 + y * 0.9 + 3 * math.sin(x * 0.013 + y * 0.2))
            px[x, y] = _band(SEA, v, x, y)
    px.close()
    # Headlands closing the bay, and the ship between them.
    for pts in ([(0, 60), (34, 66), (52, 84), (92, 92), (104, 97), (0, 99)],
                [(w, 40), (w - 60, 52), (w - 92, 74), (w - 150, 86), (w - 176, 97), (w, 99)]):
        pygame.draw.polygon(s, (10, 10, 17), pts)
        pygame.draw.lines(s, (30, 33, 46), False, pts[:4])
    _galley(s, 330, 112)
    px = pygame.PixelArray(s)
    # Black volcanic shingle, thinly snowed, with foam along its edge.
    edge = _noise1("raid-shore", w, 23)
    for x in range(w):
        y0 = shore - 7 + int(edge[x] * 13)
        for y in range(y0, h):
            t = (y - y0) / (h - y0)
            wave = 0.09 * math.sin(x * 0.021 + y * 0.06) + 0.05 * math.sin(x * 0.07 - y * 0.11)
            px[x, y] = _band(BASALT[1:5], 0.62 - 0.4 * t + wave, x, y)
        px[x, y0] = (128, 138, 156)
        px[x, y0 + 1] = (74, 82, 102) if x % 5 else (128, 138, 156)
        if (x // 7) % 3:
            px[x, y0 - 5] = (50, 58, 78)
    r = rnd("raid-shingle")
    for _ in range(620):
        y = shore + 12 + int(r.random() ** 1.3 * (h - shore - 16))
        x, n = r.randrange(w - 12), 2 + int((y - shore) * 0.035 * r.random() * 2)
        snowy = r.random() < 0.34
        for i in range(n):
            px[x + i, y] = (94, 102, 122) if snowy else BASALT[4]
            px[x + i, y + 1] = BASALT[0]
    px.close()
    for cx, cy, rw, rh in ((36, 170, 54, 34), (604, 168, 62, 40), (556, 150, 30, 18), (96, 152, 26, 14),
                           (450, 146, 22, 11)):
        pygame.draw.polygon(s, BASALT[0], [(cx - rw, cy), (cx - rw * 0.5, cy - rh * 0.8), (cx - 2, cy - rh),
                                           (cx + rw * 0.6, cy - rh * 0.55), (cx + rw, cy)])
        pygame.draw.polygon(s, BASALT[3], [(cx - rw * 0.8, cy - 2), (cx - rw * 0.45, cy - rh * 0.72),
                                           (cx - 3, cy - rh + 3), (cx - rw * 0.1, cy - rh * 0.4),
                                           (cx - rw * 0.3, cy - 2)])
        pygame.draw.line(s, (112, 120, 140), (cx - rw * 0.45, cy - rh * 0.76), (cx - 3, cy - rh + 1), 2)
    spots = ((214, 156, 15), (286, 150, 12))[:fires]
    for i, (x, y, size) in enumerate(spots):
        _bonfire(s, x, y, size, i)
    px = pygame.PixelArray(s)
    for x, y, size in spots:
        _glow(px, w, h, x, y + 6, size * 11, 0.62, squash=0.6)
    px.close()
    return s


# ------------------------------------------------------------------ Daniel Danska's forge


STONE = [(14, 12, 18), (22, 19, 26), (32, 28, 35), (44, 39, 45), (58, 51, 55), (76, 66, 66)]
BONE = [(40, 34, 40), (108, 100, 90), (150, 140, 120)]
TIMBER = [(15, 11, 15), (26, 19, 21), (40, 29, 28), (57, 41, 35), (78, 57, 44)]


def _forge(w, h):
    s = pygame.Surface((w, h))
    floor = 150
    r = rnd("forge")
    # Log walls between heavy posts.
    for i, y in enumerate(range(0, floor, 15)):
        s.fill(TIMBER[1 + i % 2], (0, y, w, 15))
        s.fill(TIMBER[3], (0, y + 2, w, 1))
        s.fill(TIMBER[0], (0, y + 13, w, 2))
        for _ in range(16):
            x = r.randrange(w)
            s.fill(TIMBER[0], (x, y + r.randint(4, 11), r.randint(8, 34), 1))
    for x in (6, 168, 448, 612):
        s.fill(TIMBER[0], (x - 2, 0, 26, floor))
        s.fill(TIMBER[2], (x, 0, 20, floor))
        s.fill(TIMBER[4], (x + 1, 0, 2, floor))
        s.fill(TIMBER[1], (x + 14, 0, 6, floor))
    s.fill(TIMBER[0], (0, 0, w, 20))
    s.fill(TIMBER[2], (0, 0, w, 15))
    s.fill(TIMBER[3], (0, 13, w, 2))
    # The hearth: a stone chimney breast with the coals burning under an arch.
    s.fill(STONE[1], (226, 0, 168, floor + 4))
    for row, y in enumerate(range(0, floor + 4, 13)):
        for x in range(226 - (row % 2) * 13, 394, 26):
            left, right = max(226, x), min(394, x + 25)
            if right - left > 3:
                s.fill(STONE[r.randint(2, 4)], (left, y, right - left - 1, 12))
                s.fill(STONE[5], (left, y, right - left - 1, 1))
                s.fill(STONE[1], (left, y + 10, right - left - 1, 2))
    pygame.draw.ellipse(s, STONE[0], (254, 62, 112, 92))
    s.fill(STONE[0], (254, 104, 112, 50))
    pygame.draw.ellipse(s, (34, 13, 16), (261, 70, 98, 80))
    s.fill((34, 13, 16), (261, 108, 98, 44))
    for k, color in enumerate(EMBER[1:]):
        for i in range(-5, 6):
            fx, shrink = 310 + i * 8 * (1 - k * 0.14), 1 - k * 0.23
            top = 142 - 46 * shrink * (1.15 - abs(i) * 0.13) * (0.7 + 0.5 * r.random())
            pygame.draw.polygon(s, color, [(fx - 7 * shrink, 146), (fx + 2, top), (fx + 7 * shrink, 146)])
    for _ in range(130):
        s.fill(r.choice(EMBER[:4]), (264 + r.randrange(92), 142 + r.randrange(9), 3, 2))
    s.fill(STONE[4], (244, 151, 132, 7))
    s.fill(STONE[5], (244, 151, 132, 1))
    # Blades on the wall, tongs and hammers opposite. One peg stands empty.
    for i in range(5):
        x, tall = 52 + i * 22, 52 + (i * 17) % 16
        if i == 3:
            s.fill(TIMBER[4], (x, 40, 3, 3))
            continue
        s.fill((84, 90, 104), (x, 44, 3, tall))
        s.fill((146, 152, 164), (x, 44, 1, tall))
        s.fill((104, 82, 52), (x - 4, 42, 11, 3))
        s.fill((50, 34, 30), (x, 33, 3, 9))
    s.fill(TIMBER[4], (482, 40, 116, 4))
    s.fill(TIMBER[0], (482, 44, 116, 2))
    for i in range(6):
        x = 490 + i * 19
        s.fill((62, 64, 76), (x, 45, 2, 34 + i * 5 % 13))
        if i % 2:
            s.fill((78, 82, 94), (x - 4, 75, 11, 7))
        else:
            s.fill((62, 64, 76), (x + 4, 45, 2, 30))
    # The flagged floor, running back into the dark.
    px = pygame.PixelArray(s)
    for y in range(floor + 4, h):
        depth = (y - floor + 26) / 40
        band = int(6 * math.log(depth * 4))
        for x in range(w):
            u = (x - w / 2) / depth / 34 + (band % 2) * 0.5
            seam = abs(u - round(u)) < 0.03 / depth or int(6 * math.log((y - floor + 25) / 40 * 4)) != band
            tone = 0.5 - 0.3 * (y - floor) / (h - floor) + 0.1 * math.sin(math.floor(u) * 5.1 + band * 2.3)
            px[x, y] = STONE[0] if seam else _band(STONE[1:5], tone, x, y)
    _glow(px, w, h, 310, 138, 280, 0.42, squash=0.62)
    px.close()
    return s


def _apothecary(w, h):
    """The old woman's shop in Fenitas: shelves of skulls and jars, going back into the dark."""
    s = pygame.Surface((w, h))
    floor = 150
    r = rnd("apothecary")
    for i, y in enumerate(range(0, floor, 18)):
        s.fill(TIMBER[i % 2], (0, y, w, 18))
        s.fill(TIMBER[0], (0, y + 16, w, 2))
    for left in (18, 228, 438):
        s.fill(TIMBER[0], (left - 4, 14, 188, floor - 14))
        for shelf in (54, 94, 134):
            s.fill((16, 13, 18), (left, shelf - 32, 180, 32))
            x = left + 8
            while x < left + 160:
                if r.random() < 0.45:  # a skull
                    pygame.draw.ellipse(s, BONE[1], (x, shelf - 18, 17, 15))
                    pygame.draw.ellipse(s, BONE[2], (x, shelf - 18, 13, 12))
                    s.fill(BONE[1], (x + 4, shelf - 6, 9, 6))
                    for eye in (3, 9):
                        s.fill((16, 13, 18), (x + eye, shelf - 12, 4, 4))
                    x += 24
                else:  # a jar, and something in it
                    tall, glass = r.randint(14, 24), r.choice(((62, 84, 58), (84, 58, 62), (58, 66, 84), (92, 82, 52)))
                    s.fill(glass, (x, shelf - tall, 12, tall))
                    s.fill([c + 34 for c in glass], (x + 2, shelf - tall + 3, 2, tall - 6))
                    s.fill(TIMBER[4], (x + 1, shelf - tall - 3, 10, 3))
                    x += 18
            s.fill(TIMBER[3], (left - 4, shelf, 188, 2))
            s.fill(TIMBER[1], (left - 4, shelf + 2, 188, 4))
    # Boards underfoot, running toward the far wall.
    px = pygame.PixelArray(s)
    for y in range(floor, h):
        depth = (y - floor + 26) / 40
        for x in range(w):
            u = (x - w / 2) / depth / 24
            seam = abs(u - round(u)) < 0.03 / depth
            tone = 0.62 - 0.4 * (y - floor) / (h - floor) + 0.1 * math.sin(math.floor(u + 0.5) * 5.1)
            px[x, y] = TIMBER[0] if seam else _band(TIMBER[1:5], tone, x, y)
    px.close()
    return s


# --------------------------------------------------------- the plains of Hinshawt

EVENING = [(30, 30, 46), (42, 42, 60), (60, 58, 74), (86, 78, 86), (118, 100, 94), (150, 124, 102)]
MEADOW = [(22, 30, 28), (32, 44, 34), (46, 60, 42), (62, 78, 50), (82, 96, 60)]
RAIN_SKY = [(8, 9, 16), (12, 14, 24), (18, 21, 33), (26, 30, 44), (34, 40, 56)]
MUD = [(12, 14, 18), (18, 21, 26), (27, 31, 36), (38, 42, 48), (54, 60, 68)]


def _plain(w, h, sky, land, rain=False):
    """Open country to the horizon: the volcano far off on a clear evening, or a black wood in the rain."""
    s = pygame.Surface((w, h))
    horizon = 122
    px = pygame.PixelArray(s)
    for y in range(horizon + 1):
        for x in range(w):
            px[x, y] = _band(sky, (y / horizon) ** 1.4 + 0.05 * math.sin(x * 0.01 + y * 0.05), x, y)
    if rain:
        _clouds(px, w, 0, 90, 34, "rain")
    else:
        for x in range(w):  # the mountain, standing by itself
            off = abs(x - 430)
            peak = 44 + max(0, off - 16) ** 0.9 * 0.55 + 2 * math.sin(x * 0.4)
            for y in range(int(peak), horizon):
                px[x, y] = (58, 56, 70) if x < 424 else (44, 42, 56)
        r = rnd("smoke")
        for n in range(26):
            t = n / 26
            for x, y in ellipse_pixels(430 + 90 * t + r.uniform(-5, 5), 42 - 34 * t, 4 + 17 * t, 3 + 7 * t):
                if 0 <= x < w and 0 <= y < horizon and (x + y) % 2:
                    px[x, y] = (92, 84, 92)
    px.close()
    r = rnd("copse", rain)
    wood = (8, 10, 16) if rain else (28, 34, 36)
    for x in range(-4, w + 4, 4 if rain else 7):
        if rain or (x // 90) % 3 == 0:
            tall = r.randint(16, 44) if rain else r.randint(5, 14)
            pygame.draw.ellipse(s, wood, (x - 6, horizon + 3 - tall, 16, tall + 3))
    s.fill(wood, (0, horizon + 1, w, 3))
    px = pygame.PixelArray(s)
    for y in range(horizon + 3, h):
        t = (y - horizon) / (h - horizon)
        for x in range(w):
            v = 0.78 - 0.6 * t + 0.06 * math.sin(x * 0.014 + y * 0.05) + 0.05 * math.sin(x * 0.05 - y * 0.09)
            px[x, y] = _band(land, v, x, y, sharp=2)
    r = rnd("blades", rain)
    for _ in range(900):
        y = horizon + 6 + int(r.random() ** 1.2 * (h - horizon - 8))
        x, tall = r.randrange(2, w - 3), 1 + int((y - horizon) * 0.045)
        tone = land[r.choice((1, 3, 4)) if not rain else r.choice((0, 2, 3))]
        for k in range(tall):
            if y - k > horizon:
                px[x + (k > tall // 2), y - k] = tone
    if rain:
        for _ in range(60):  # water lying in the road
            y = r.randrange(horizon + 14, h - 4)
            x, wide = r.randrange(w - 60), 6 + int((y - horizon) * 0.2 * r.random())
            for i in range(wide):
                px[x + i, y] = (74, 84, 100) if i % 5 else (110, 122, 140)
    px.close()
    return s


STORM = [(6, 8, 16), (12, 16, 27), (20, 26, 40), (32, 39, 56), (48, 56, 74), (70, 80, 96)]
FLESH = [(18, 6, 14), (42, 14, 26), (76, 28, 40), (112, 48, 58), (146, 74, 78), (176, 106, 102)]


def _storm_sea(w, h):
    """The Amptian Bay at night: a sky torn open, and swells like hills."""
    s = pygame.Surface((w, h))
    horizon = 112
    px = pygame.PixelArray(s)
    for y in range(horizon):
        for x in range(w):
            px[x, y] = _band(STORM[:5], (y / horizon) ** 1.2 + 0.06 * math.sin(x * 0.012 + y * 0.05), x, y)
    _clouds(px, w, 0, 100, 60, "storm", ((14, 16, 27), (34, 40, 56), (58, 66, 84)))
    r = rnd("bolt")
    x = 214.0
    for y in range(0, horizon):  # lightning, a long way off
        x += r.choice((-2, -1, 0, 1, 2, 2))
        for dx, tone in ((0, (232, 238, 244)), (1, (150, 166, 196)), (-1, (92, 106, 138))):
            px[int(x) + dx, y] = tone
    for y in range(horizon, h):
        t = (y - horizon) / (h - horizon)
        size = 14 + 110 * t
        for x in range(w):
            swell = math.sin(x / size * 0.7 + 2.4 * math.sin(x * 0.011 + t * 7) + math.log(1 + 14 * t) * 9)
            chop = 0.18 * math.sin(x * 0.31 + y * 0.7)
            px[x, y] = _band(STORM, 0.42 + 0.26 * swell + chop * (0.4 + t) - 0.1 * t, x, y)
            if swell > 0.97 and math.sin(x * 0.05 + y * 0.4) > -0.2 and (x * 7 + y * 3) % 5 < 3:
                px[x, y] = (138, 152, 166)
    for _ in range(420):  # rain
        x, y, n = r.randrange(6, w), r.randrange(h - 14), r.randint(5, 12)
        for k in range(n):
            px[max(0, x - k // 3), y + k] = (74, 86, 108)
    px.close()
    return s


def _maw(w, h):
    """Inside the Leviathan's mouth: ribs of flesh, teeth like towers, and the storm beyond them."""
    s = pygame.Surface((w, h))
    px = pygame.PixelArray(s)
    cx, cy = 214, 150
    for y in range(h):
        for x in range(w):
            d = math.hypot((x - cx) / 330, (y - cy) / 210)
            rib = 0.09 * math.sin(d * 46 + 0.8 * math.sin(math.atan2(y - cy, x - cx) * 5))
            px[x, y] = _band(FLESH, 0.06 + 0.72 * d + rib - 0.3 * max(0, 1 - y / 90), x, y)
    r = rnd("maw")
    for _ in range(500):  # everything here is wet
        x, y = r.randrange(w - 8), r.randrange(70, h)
        for k in range(r.randint(1, 6)):
            px[x + k, y] = (206, 146, 138) if r.random() < 0.6 else FLESH[4]
    px.close()
    for n, x in enumerate(range(-20, w + 40, 46)):
        long = 60 + 34 * abs(math.sin(n * 1.7))
        for top, tip in ((-6, long), (h + 6, h - 24 - long * 0.3)):
            pygame.draw.polygon(s, (30, 14, 22), [(x - 21, top), (x + 21, top), (x + 4, tip + (3 if top < 0 else -3))])
            pygame.draw.polygon(s, (188, 178, 150), [(x - 18, top), (x + 18, top), (x + 3, tip)])
            pygame.draw.polygon(s, (222, 214, 186), [(x - 18, top), (x - 6, top), (x + 3, tip)])
            pygame.draw.polygon(s, (138, 124, 104), [(x + 8, top), (x + 18, top), (x + 3, tip)])
    return s


EMBERS = [(20, 12, 18), (40, 20, 24), (66, 30, 28), (104, 44, 30), (160, 70, 34)]
BLUE_ICE = [(14, 24, 44), (26, 44, 72), (44, 72, 106), (72, 108, 140), (118, 156, 182)]


def _cavern(w, h, ramp, pool, bright, hang):
    """Inside a mountain: pillars going back into the dark, lit from a pool on the floor behind the foes."""
    s = pygame.Surface((w, h))
    px = pygame.PixelArray(s)
    shore = [round(118 + 5 * math.sin(x * 0.021) + 3 * math.sin(x * 0.07)) for x in range(w)]
    for y in range(h):
        for x in range(w):
            glow = max(0, 1 - math.hypot((x - 250) / 420, (y - 128) / 120))
            fold = 0.07 * math.sin(x * 0.045 + 2 * math.sin(y * 0.02)) + 0.05 * math.sin(x * 0.13 + y * 0.05)
            if y < shore[x]:
                px[x, y] = _band(ramp, 0.06 + 0.5 * glow + fold, x, y)
            elif y < shore[x] + 34 + 4 * math.sin(x * 0.05):  # the pool
                v = abs(math.sin(x * 0.05 + 2 * math.sin(y * 0.22)) + math.sin(y * 0.5 + x * 0.021))
                px[x, y] = bright if v < 0.1 else _band(pool, 1 - v * 0.45, x, y)
            else:
                crack = 0.1 * (math.sin(x * 0.09 + y * 0.16) * math.sin(x * 0.031 - y * 0.11) > 0.72)
                px[x, y] = _band(ramp, 0.5 - (y - 150) / 420 + 0.16 * glow + fold * 0.6 - crack, x, y)
    px.close()
    r = rnd("cavern", hang)
    for depth, tone in ((0, 1), (1, 0)):  # the near ones are the darkest
        for n in range(9):
            x = round((n + 0.5) * w / 9 + r.uniform(-26, 26))
            wide, long = r.randint(8, 15) + 7 * depth, r.randint(22, 52) + 20 * depth
            pygame.draw.polygon(s, ramp[tone], [(x - wide, 0), (x + wide, 0), (x + 2, long)])
            pygame.draw.polygon(s, ramp[tone + 1], [(x - wide, 0), (x - wide // 3, 0), (x + 1, long - 3)])
            if r.random() < 0.5 and not 90 < x < 420:
                pygame.draw.polygon(s, ramp[tone], [(x - wide, 124 + 8 * depth), (x + wide, 124 + 8 * depth),
                                                    (x - 2, 124 - long)])
    return s


MAKERS = {"storm_sea": _storm_sea, "maw": _maw, "fields": lambda w, h: _plain(w, h, EVENING, MEADOW),
          "rain_road": lambda w, h: _plain(w, h, RAIN_SKY, MUD, rain=True),
          "snowfield": _snowfield, "title": _title, "beach": _beach,
          "beach_fires": lambda w, h: _beach(w, h, fires=2), "forge": _forge,
          "apothecary": _apothecary,
          "fire_cave": lambda w, h: _cavern(w, h, EMBERS, [(112, 30, 22), (176, 54, 24), (236, 120, 40)], (255, 218,
                                                                                                           124), 1),
          "ice_cave": lambda w, h: _cavern(w, h, BLUE_ICE, [(20, 44, 72), (40, 84, 116), (110, 166, 192)],
                                           (226, 242, 246), 2)}


def backdrop(name, w, h):
    key = (name, w, h)
    if key not in _cache:
        _cache[key] = MAKERS.get(name, _snowfield)(w, h)
    return _cache[key]
