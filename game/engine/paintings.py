"""The full-screen pictures that story scenes show at their most important moments.

Each is painted a little larger than the screen, so it can drift. It has a back and a front,
and what moves (snow, firelight, the sea) is drawn between them, or over them.
"""
import math
from functools import cache

import pygame

from game.engine.canvas import Canvas
from game.engine.pixel import rnd
from game.engine.portraits import AMELIA, amelia, amelia_back, jason, jason_back

W, H = 680, 380
OAK = ((22, 14, 18), (38, 25, 25), (56, 37, 31), (78, 52, 38), (108, 74, 48))
NIGHT = ((10, 14, 34), (18, 28, 56), (32, 48, 82), (54, 76, 112))
STONE = ((16, 16, 28), (28, 30, 46), (44, 48, 68), (66, 74, 98), (98, 110, 138))
HORIZON = 206


# ------------------------------------------------------------- the inn
def room(window, hearth):
    """The inn by firelight: oak panels, a window on the snow, and the hearth's glow."""
    c = Canvas(W, H)
    c.img.fill(OAK[1])
    for x in range(-10, W, 44):
        c.img.fill(OAK[2], (x, 0, 41, H))
        c.img.fill(OAK[0], (x + 41, 0, 3, H))
        c.img.fill(OAK[3], (x, 0, 1, H))
        r = rnd("grain", x)
        for _ in range(7):
            y, a = r.uniform(0, H), x + r.uniform(5, 36)
            c.line(OAK[1], [(a, y), (a + r.uniform(-2, 2), y + 40), (a, y + r.uniform(60, 120))], 1)
    c.soft(OAK[1], [(-60, -60), (W + 60, -60), (W + 60, 70), (W / 2, 40), (-60, 70)], 24, 230)
    for y, h in ((4, 20), (250, 12)):  # beams along the wall
        c.img.fill(OAK[0], (0, y - 2, W, h + 5))
        c.img.fill(OAK[2], (0, y, W, h))
        c.img.fill(OAK[3], (0, y, W, 2))
    x = hearth
    r = rnd("hearth")
    for row in range(12):
        for k in range(-1, 5):
            a, b = x - 84 + k * 42 + row % 2 * 20, 32 + row * 30
            shade = r.choice((1, 1, 2))
            c.img.fill((14, 10, 16), (a, b, 42, 30))
            c.img.fill(((50, 42, 46), (66, 54, 54), (80, 66, 60))[shade], (a + 1, b + 1, 40, 28))
            c.img.fill((104, 84, 70), (a + 2, b + 1, 38, 1))
    c.img.fill(OAK[0], (x - 104, 118, 208, 26))  # the mantel
    c.img.fill(OAK[3], (x - 102, 120, 204, 20))
    c.img.fill(OAK[4], (x - 102, 120, 204, 3))
    c.shape((14, 8, 12), [(x - 66, 420), (x - 66, 200), (x - 48, 172), (x, 160), (x + 48, 172), (x + 66, 200),
                          (x + 66, 420)])
    c.soft((74, 28, 20), [(x - 58, 420), (x - 54, 240), (x, 196), (x + 54, 240), (x + 58, 420)], 12)
    c.soft((44, 20, 6), [(x - 230, 60), (x + 200, 40), (x + 220, 400), (x - 250, 400)], 60, 220, light=True)
    x = window
    c.img.fill(OAK[0], (x - 14, 34, 158, 192))
    c.img.fill(OAK[3], (x - 11, 37, 152, 186))
    c.img.fill(OAK[4], (x - 11, 37, 152, 2))
    c.img.fill(NIGHT[1], (x, 48, 130, 162))
    with c.inside([(x, 48), (x + 130, 48), (x + 130, 210), (x, 210)], smooth=False):
        c.img.fill(NIGHT[1])
        c.soft(NIGHT[2], [(x - 30, 120), (x + 160, 110), (x + 160, 230), (x - 30, 230)], 14)
        c.shape(NIGHT[0], [(x - 20, 176), (x + 24, 140), (x + 60, 164), (x + 96, 124), (x + 150, 170),
                           (x + 150, 230), (x - 20, 230)], smooth=False)
        c.shape((122, 142, 178), [(x - 20, 196), (x + 40, 184), (x + 90, 192), (x + 150, 182), (x + 150, 230),
                                  (x - 20, 230)])
    return c


def panes(c, x):
    """The bars of the window, in front of the falling snow, and the drift on its sill."""
    for a in (x + 41, x + 86):
        c.img.fill(OAK[0], (a - 1, 48, 6, 162))
        c.img.fill(OAK[3], (a, 48, 3, 162))
    for b in (100, 154):
        c.img.fill(OAK[0], (x, b - 1, 130, 6))
        c.img.fill(OAK[3], (x, b, 130, 3))
    c.shape((168, 184, 212), [(x, 212), (x + 14, 201), (x + 60, 205), (x + 108, 198), (x + 130, 212)])
    c.line((222, 232, 246), [(x + 4, 206), (x + 16, 201), (x + 60, 205), (x + 108, 198), (x + 126, 206)], 2)


def table(c, top, x):
    """The table's near edge, and a candlestick at x."""
    c.img.fill(OAK[0], (0, top - 2, W, H))
    c.img.fill(OAK[3], (0, top, W, H))
    c.img.fill(OAK[4], (0, top, W, 3))
    for k in range(9):
        y = top + 10 + k * 14
        c.line(OAK[2], [(0, y), (200, y + 3), (430, y - 2), (W, y + 2)], 1.4)
    c.soft((60, 34, 8), [(x - 120, top + 2), (x + 120, top + 2), (x + 90, top + 60), (x - 90, top + 60)], 18,
           light=True)
    c.oval((40, 30, 32), x, top + 14, 25, 7)
    c.oval((150, 116, 66), x, top + 11, 23, 6)
    c.oval((92, 68, 46), x, top + 11, 14, 3.4)
    c.shape((176, 152, 122), [(x - 8, top + 12), (x - 8, top - 34), (x + 8, top - 36), (x + 8, top + 12)], False)
    c.shape((236, 218, 178), [(x - 8, top + 10), (x - 8, top - 34), (x + 2, top - 36), (x + 2, top + 12)], False)
    c.line((250, 240, 208), [(x + 6, top - 36), (x + 7, top - 24), (x + 6, top - 16)], 3, 2)
    c.line((30, 20, 22), [(x, top - 36), (x + 1, top - 41)], 1)


def inn_late():
    """She waits at the table by the window. We look over his shoulder as he comes in, late."""
    back, front = room(236, 606), Canvas(W, H)
    panes(front, 236)
    she = Canvas(W, H)
    amelia(she, 444, 118, 0.74, 2, ink=True, turn=0.7, gaze=(5, 3), open_=0.8, brow=0.35, mouth="flat")
    she.light_with((255, 226, 200), (70, 36, 10), -2, 1)
    front.img.blit(she.img, (0, 0))
    table(front, 246, 306)
    he = Canvas(W, H)
    jason_back(he, 128, 180, 1.12, 4)
    he.light_with((124, 108, 118), (92, 52, 22), -3, 1)
    front.img.blit(he.img, (0, 0))
    return back, front


def inn_close(x=350, y=138, scale=1.24, light=(255, 230, 206), blade=False, **look):
    back, front = room(26, 640), Canvas(W, H)
    panes(front, 26)
    she = Canvas(W, H)
    amelia(she, x, y, scale, ink=True, **look)
    she.light_with(light, (76, 38, 12), -2, 1)
    front.img.blit(she.img, (0, 0))
    if blade:
        held_sword(front, x)
    return back, front


def held_sword(c, x):
    """The white sword, upright in her two hands. Its light is cold on her face."""
    c.place()
    x -= 104
    c.soft((26, 34, 48), [(x - 70, -20), (x + 150, 10), (x + 170, 260), (x - 60, 300)], 26, light=True)
    c.place(x, 182, 1, 5)
    blade = [(-13, 0), (-12, -190), (-8, -232), (0, -256), (8, -232), (12, -190), (13, 0)]
    c.shape((40, 46, 66), [(a * 1.2, b * 1.008) for a, b in blade], smooth=False)
    c.shape((184, 200, 224), blade, smooth=False)
    c.shape((236, 244, 255), [(-13, 0), (-12, -190), (-8, -232), (0, -256), (-2, -200), (-3, 0)], smooth=False)
    c.shape((126, 144, 178), [(3, 0), (2, -200), (5, -200), (6, 0)], smooth=False)
    for k in range(7):  # what is written down the blade, too worn to read
        b = -34 - k * 24
        c.line((96, 112, 148), [(-3, b), (1, b - 5), (-2, b - 10), (2, b - 15)], 1)
    c.shape((60, 44, 30), [(-48, -7), (0, -13), (48, -7), (50, 8), (0, 12), (-50, 8)])
    c.shape((196, 164, 98), [(-46, -5), (0, -11), (46, -5), (47, 5), (0, 9), (-47, 5)])
    c.line((240, 220, 160), [(-44, -4), (0, -9), (44, -4)], 2)
    c.shape((44, 30, 32), [(-9, 10), (9, 10), (8, 96), (-8, 96)], False)
    dark, mid, base, high = AMELIA["skin"]
    for top, side in ((20, 1), (58, -1)):
        c.shape(AMELIA["line"], [(-19, top - 2), (17, top - 5), (25, top + 12), (20, top + 34), (-16, top + 36),
                                 (-23, top + 16)])
        c.shape(base, [(-17, top), (16, top - 3), (23, top + 12), (18, top + 32), (-14, top + 34), (-21, top + 16)])
        for k in range(4):
            b = top + 5 + k * 8
            c.line(high, [(-15, b), (0, b - 2), (15, b - 1)], 4, 3)
            c.line(dark, [(-18, b + 4), (0, b + 2.5), (18, b + 3)], 1.4)
        c.line(mid, [(side * 18, top + 4), (side * 21, top + 16), (side * 15, top + 30)], 3)


def inn_ink():
    return inn_close(y=102, scale=0.92, tilt=-5, open_=0.68, gaze=(0, 5), brow=0.9, mouth="sad", tears=2)


def inn_plea():
    return inn_close(open_=1.0, brow=0.55, mouth="parted", tears=1, tilt=2)


def inn_sword():
    return inn_close(x=386, y=124, scale=1.06, tilt=-4, turn=-0.5, gaze=(-6, 1), brow=0.35, mouth="soft",
                     light=(226, 226, 232), blade=True)


def inn_promise():
    back, front = room(500, 46), Canvas(W, H)
    panes(front, 500)
    he = Canvas(W, H)
    jason(he, 332, 142, 1.2, 0, brow=0.4, light=-1, mouth="parted")
    he.light_with((255, 228, 204), (80, 40, 12), 2, 1)
    front.img.blit(he.img, (0, 0))
    return back, front


# ------------------------------------------------------------ the cave
def sky():
    """The sea at night, under the northern lights."""
    c = Canvas(W, H)
    c.fade([(8, 10, 30), (14, 24, 52), (24, 46, 76), (52, 86, 110)], 0, HORIZON)
    r = rnd("stars")
    for _ in range(150):
        x, y = r.randrange(W), int(r.uniform(0, 1) ** 1.5 * (HORIZON - 14))
        c.img.set_at((x, y), r.choice(((104, 124, 160), (164, 182, 212), (236, 242, 255))))
    c.fade([(44, 76, 100), (20, 40, 66), (10, 20, 42)], HORIZON, H)
    for k in range(70):
        y = HORIZON + 2 + (k / 70) ** 1.7 * 150
        x, w = r.uniform(-20, W), r.uniform(14, 70) * (0.4 + (y - HORIZON) / 90)
        c.line(r.choice(((30, 56, 82), (14, 28, 52))), [(x, y), (x + w / 2, y - 1), (x + w, y)], 1 + (y - HORIZON) / 90)
    return c


def cave_mouth(c, moonlit=True):
    """The rock around the opening, dark, with its wet edges catching the light."""
    r = rnd("rock")
    rim = [(-30, 420), (30, 330), (60, 262), (46, 200), (72, 150), (98, 104), (140, 74), (190, 40), (262, 34),
           (330, 18), (404, 30), (470, 34), (524, 66), (566, 96), (590, 150), (622, 196), (608, 262),
           (644, 330), (710, 420)]
    rim = [(x + r.uniform(-6, 6), y + r.uniform(-5, 5)) for x, y in rim]
    c.shape(STONE[0], [(-40, 420), *rim, (720, 420), (720, -40), (-40, -40)], smooth=False)
    for depth, shade in ((46, 1), (24, 2), (9, 3)):
        for i in range(len(rim) - 1):
            (ax, ay), (bx, by) = rim[i], rim[i + 1]
            out = [(x + (x - 340) / 340 * d, y + (y - 260) / 260 * d)
                   for (x, y), d in (((bx, by), depth * r.uniform(0.5, 1.2)), ((ax, ay), depth * r.uniform(0.5, 1.2)))]
            c.shape(STONE[shade], [(ax, ay), (bx, by), *out], smooth=False)
    if moonlit:
        for i in range(2, len(rim) - 3):
            c.line(STONE[4], [rim[i], rim[i + 1]], 1.4)
    for x, y, long in ((214, 38, 34), (232, 36, 20), (300, 26, 26), (440, 32, 40), (456, 34, 18), (392, 28, 16)):
        c.shape(STONE[1], [(x - 8, y - 12), (x + 8, y - 12), (x + 1, y + long)], smooth=False)
        c.line(STONE[3], [(x + 3, y - 8), (x + 1, y + long)], 1.6, 0.8)


def ledge(c):
    top = [(20, 400), (56, 312), (130, 296), (240, 290), (360, 293), (470, 288), (580, 300), (640, 330), (670, 400)]
    c.shape(STONE[0], [(a, b - 2) for a, b in top])
    c.shape(STONE[1], top)
    with c.inside(top):
        c.soft(STONE[2], [(60, 304), (240, 288), (480, 286), (620, 308), (470, 326), (200, 328)], 5)
        r = rnd("ledge")
        for _ in range(26):
            x, y = r.uniform(50, 620), r.uniform(306, 370)
            c.line(r.choice((STONE[0], STONE[3])), [(x, y), (x + r.uniform(10, 40), y + r.uniform(-3, 4))], 1.6, 0.6)
    c.line(STONE[4], [(130, 295), (240, 289), (360, 292), (470, 287), (580, 299)], 1.4)


def on_the_ledge(he=None, she=None):
    back, front = sky(), Canvas(W, H)
    cave_mouth(front)
    ledge(front)
    people = Canvas(W, H)
    if he:
        jason_back(people, *he)
    if she:
        amelia_back(people, *she)
    # Their hems spread and end on the stone, in shadow.
    hem = [(x, 320 + 4 * math.sin(x / 9) + 3 * math.sin(x / 23)) for x in range(0, W + 1, 4)]
    pygame.draw.polygon(people.img, (0, 0, 0, 0), [*hem, (W, H), (0, H)])
    people.light_with((128, 140, 180), (70, 128, 132), 1, 2)
    for who in filter(None, (he, she)):
        front.soft(STONE[0], [(who[0] - 84, 312), (who[0] + 84, 312), (who[0] + 70, 338), (who[0] - 70, 338)], 5)
    front.img.blit(people.img, (0, 0))
    return back, front


def cave_sit():
    return on_the_ledge((268, 176, 0.42), (414, 186, 0.41))


def cave_lean():
    return on_the_ledge((286, 176, 0.42, 5), (364, 194, 0.41, -17))


def cave_alone():
    return on_the_ledge(None, (414, 186, 0.41, 0, 40))


def moonlit(paint, x, y, scale, **look):
    """Someone close by, with the cave's mouth and the sea behind them."""
    back, front = sky(), Canvas(W, H)
    cave_mouth(front, False)
    who = Canvas(W, H)
    paint(who, x, y, scale, **look)
    who.light_with((176, 192, 236), (46, 92, 92), 2, 2)
    front.img.blit(who.img, (0, 0))
    return back, front


def cave_love():
    return moonlit(amelia, 350, 142, 1.3, tilt=-5, brow=0.45, mouth="soft", gaze=(-1, -1), light=1)


def cave_silence():
    return moonlit(jason, 326, 146, 1.24, tilt=5, turn=0.6, brow=0.9, mouth="parted", gaze=(6, 5), open_=0.8, light=1)


# ----------------------------------------------------------- what moves
@cache
def flame(beat):
    c = Canvas(24, 40)
    lean = (-1, 1, 0, 2)[beat]
    c.shape((196, 86, 28), [(4, 28), (12, 36), (20, 28), (16 + lean, 14), (12 + lean, 1 + beat % 2 * 2), (8, 14)])
    c.shape((250, 184, 78), [(7, 28), (12, 34), (17, 28), (14 + lean, 17), (12 + lean, 8), (9, 17)])
    c.shape((255, 246, 206), [(9, 28), (12, 33), (15, 28), (12, 18)])
    return c.img


@cache
def glow(radius, color):
    """A round light in dithered steps, to add over the picture."""
    c = Canvas(2 * radius, 2 * radius)
    c.img.fill((0, 0, 0, 255))
    for k in range(4):
        c.place(radius, radius, radius * (0.9 - 0.2 * k))
        c.soft(color, [(math.cos(a * math.pi / 6), math.sin(a * math.pi / 6)) for a in range(12)],
               radius // 10, light=True)
    return c.img.convert()


@cache
def flakes(count):
    r = rnd("flakes")
    return [(r.random(), r.random(), r.uniform(0.6, 1.5), r.uniform(0, 6)) for _ in range(count)]


def snow(x):
    """Snow falling beyond the window at x."""
    def draw(surf, t):
        for a, b, near, phase in flakes(46):
            fx, fy = (a * 130 + 5 * math.sin(t + phase) + t * 5) % 128, (b * 162 + t * 24 * near) % 160
            surf.fill((206, 218, 240), (x + fx, 48 + fy, 2 if near > 1.1 else 1, 2 if near > 0.9 else 1))
    return draw


@cache
def blaze(beat):
    """Flames over burning logs, as wide as the hearth."""
    c = Canvas(120, 170)
    r = rnd("blaze", beat)
    tongues = [(k * 13 + 12, r.uniform(0.6, 1.0) * (1.25 - abs(k - 3.7) * 0.2), r.uniform(-7, 7)) for k in range(8)]
    for color, wide, tall in (((150, 48, 24), 15, 104), ((214, 96, 34), 11, 78), ((250, 176, 72), 7, 52),
                              ((255, 238, 176), 4, 28)):
        for x, size, lean in tongues:
            top = 150 - tall * size
            c.shape(color, [(x - wide, 150), (x - wide * 0.8, 150 - tall * size * 0.4), (x + lean, top),
                            (x + lean, top), (x + wide * 0.8, 150 - tall * size * 0.45), (x + wide, 150), (x, 160)])
    for a, b, d, e in ((6, 158, 104, 142), (14, 140, 114, 160)):
        c.line((24, 14, 16), [(a, b), (60, (b + e) / 2), (d, e)], 17)
        c.line((74, 40, 30), [(a, b - 4), (60, (b + e) / 2 - 4), (d, e - 4)], 5)
        c.line((226, 100, 40), [(a + 14, b + 4), (54, (b + e) / 2 + 4)], 2, 0.6)
    return c.img


def fire(x):
    def draw(surf, t):
        light = glow(150, (15, 7, 2))
        surf.blit(blaze(int(t * 7) % 6), (x - 60, 160))
        for _ in range(1 + int(t * 7 + math.sin(t * 5)) % 2):
            surf.blit(light, (x - 150, 110), special_flags=pygame.BLEND_RGB_ADD)
    return draw


def candle(x, top):
    def draw(surf, t):
        beat = int(t * 6) % 4
        light = glow(96 + beat % 2 * 4, (16, 9, 3))
        surf.blit(light, light.get_rect(center=(x, top - 52)), special_flags=pygame.BLEND_RGB_ADD)
        surf.blit(flame(beat), (x - 11, top - 76))
    return draw


def northern_lights(surf, t):
    """Curtains of green light over the sea, with violet at their tops, and their shine on the water."""
    for band, (high, tall, color) in enumerate(((66, 84, (4, 22, 15)), (102, 58, (3, 15, 14)))):
        for x in range(0, W, 3):
            wave = math.sin(x / 92 + t * 0.22 + band * 2) + 0.5 * math.sin(x / 37 - t * 0.31)
            ray = 0.55 + 0.45 * math.sin(x / 11 + 3 * math.sin(x / 60 + t * 0.4) + band)
            foot = high + 24 * wave + band * 26
            height = tall * (0.45 + 0.55 * ray)
            for part in (1.0, 0.66, 0.36):
                surf.fill(color, (x, foot - height * part, 3, height * part), special_flags=pygame.BLEND_RGB_ADD)
            surf.fill((12, 4, 20), (x, foot - height * 1.2, 3, height * 0.5), special_flags=pygame.BLEND_RGB_ADD)
    for i, (a, b, near, phase) in enumerate(flakes(90)):
        if math.sin(t * near * 1.4 + phase) > 0.1:
            y = HORIZON + 3 + b ** 1.5 * 100
            long = 5 + (y - HORIZON) * 0.16 * near
            surf.fill((18, 52, 46) if i % 3 else (44, 62, 74), (a * W + 3 * math.sin(t + phase), y, long, 1),
                      special_flags=pygame.BLEND_RGB_ADD)


# name: how it is painted, what moves behind the figures, and what moves over them
PAINTINGS = {
    "inn_late": (inn_late, [snow(236), fire(606)], [candle(306, 246)]),
    "inn_ink": (inn_ink, [snow(26), fire(640)], []),
    "inn_plea": (inn_plea, [snow(26), fire(640)], []),
    "inn_promise": (inn_promise, [snow(500), fire(46)], []),
    "inn_sword": (inn_sword, [snow(26), fire(640)], []),
    "cave_sit": (cave_sit, [northern_lights], []),
    "cave_lean": (cave_lean, [northern_lights], []),
    "cave_love": (cave_love, [northern_lights], []),
    "cave_silence": (cave_silence, [northern_lights], []),
    "cave_alone": (cave_alone, [northern_lights], []),
}


@cache
def painted(name):
    """The back and front of a picture, and a page to put them together on."""
    back, front = PAINTINGS[name][0]()
    return back.img.convert(), front.img.convert_alpha(), pygame.Surface((W, H)).convert()


def painting(name, t):
    """The picture as it is t seconds in."""
    back, front, page = painted(name)
    _, behind, over = PAINTINGS[name]
    page.blit(back, (0, 0))
    for move in behind:
        move(page, t)
    page.blit(front, (0, 0))
    for move in over:
        move(page, t)
    return page
