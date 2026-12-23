"""Jason and Amelia up close, for the story pictures. Their colours match their sprites."""
import math

from game.engine.canvas import between
from game.engine.pixel import rnd

AMELIA = {
    "skin": ((132, 82, 88), (184, 132, 124), (226, 188, 172), (246, 220, 204)),
    "hair": ((62, 20, 26), (98, 32, 30), (142, 50, 36), (184, 74, 44), (222, 112, 62)),
    "iris": ((18, 58, 58), (44, 116, 104), (112, 186, 160)),
    "line": (44, 18, 28), "lash": (40, 18, 24), "brow": (112, 42, 34),
    "lip": ((132, 58, 62), (190, 108, 100), (222, 150, 136)), "blush": (228, 172, 156),
}
JASON = {
    "skin": ((104, 64, 62), (156, 108, 90), (204, 160, 132), (230, 194, 162)),
    "hair": ((72, 56, 50), (112, 92, 68), (156, 136, 96), (194, 176, 130), (226, 212, 168)),
    "iris": ((44, 24, 20), (96, 60, 38), (160, 110, 66)),
    "line": (38, 24, 30), "lash": (38, 26, 28), "brow": (110, 88, 62),
    "lip": ((116, 66, 58), (168, 108, 90), (196, 142, 118)), "blush": (200, 150, 124),
}
LINEN = ((112, 100, 112), (170, 158, 156), (216, 206, 192), (240, 232, 216))
GREEN = ((14, 28, 28), (24, 46, 38), (36, 70, 52), (58, 100, 70))
CLOAK = ((34, 38, 56), (54, 62, 84), (78, 90, 114), (108, 122, 146))
COAT = ((20, 22, 38), (34, 40, 62), (52, 60, 86), (76, 88, 118))
FUR = ((106, 94, 84), (158, 146, 124), (202, 190, 160), (232, 224, 198))
TUNIC = ((44, 28, 26), (68, 46, 36), (94, 66, 48), (124, 92, 66))
INK = ((12, 12, 26), (30, 32, 58), (70, 76, 112))
WHITE = ((168, 160, 172), (232, 228, 226), (255, 255, 252))


def eye(c, who, x, side, open_=1.0, gaze=(0, 0), brow=0.0, wide=1.0, lashes=True, wet=False):
    """One eye, with its inner corner toward the nose. side is -1 for the one on the left of the picture."""
    def p(u, v):  # u from the inner corner (0) to the outer (1)
        return x + side * wide * (-16 + 33 * u), 13 + v
    top, low = -11.5 * open_, 7.5
    lid = [p(0, 5), p(0.16, -1 + 0.3 * top), p(0.45, top + 1), p(0.75, top + 2.5), p(1, 0)]
    under = [p(1, 0), p(0.82, low - 1), p(0.5, low), p(0.2, low - 0.5), p(0, 5)]
    white = [lid[0], *lid, lid[-1], *under[1:-1]]
    c.shape(WHITE[1], white)
    with c.inside(white):
        gx, gy = x + gaze[0] + side * 0.5, 11 + gaze[1]
        c.oval(who["lash"], gx, gy, 10.4, 11.2)
        c.oval(who["iris"][0], gx, gy, 9.4, 10.2)
        c.oval(who["iris"][1], gx, gy + 2.4, 7.9, 7.6)
        c.oval(who["iris"][2], gx, gy + 5.4, 5.2, 3.4)
        c.oval((14, 10, 18), gx, gy - 0.4, 3.9, 4.6)
        c.line(WHITE[0], [(a, b + 2) for a, b in lid], 3.4)  # the lid's shadow on the eye
        c.oval(WHITE[2], gx - 3.4, gy - 4, 2.5, 2.9)
        c.oval(who["iris"][2], gx + 3.6, gy + 3.4, 1.3)
        if wet:
            c.line(WHITE[2], [(a, b - 1.5) for a, b in under], 1.6)
    c.line(who["skin"][0], under[:4], 1)
    c.line(who["lash"], lid, 1.6, 3.6 if lashes else 3)
    if lashes:
        c.line(who["lash"], [p(0.88, 0), p(1.02, -1.5), p(1.12, -4)], 3, 0.6)
    c.line(who["skin"][1], [p(0.12, top - 1), p(0.45, top - 5), p(0.8, top - 3), p(0.98, top + 2)], 1.6)
    # The brow lifts at its inner end with grief or worry (brow > 0), and lowers in anger.
    c.line(who["brow"], [p(-0.06, -21 - 7 * brow), p(0.3, -26 - 2 * brow), p(0.7, -26 + 1.5 * brow),
                         p(1.12, -19 + 2 * brow)], 5.4 if not lashes else 3.8, 1)


def face(c, who, turn=0.0, open_=1.0, gaze=(0, 0), brow=0.0, mouth="flat", jaw=0.0, lashes=True, tears=0, light=1):
    """A face looking out of the picture. turn slides the features sideways; light is the lit side."""
    dark, mid, base, high = who["skin"]
    outline = [(-55, -40), (-57, 4), (-53, 34), (-41 - 3 * jaw, 60 + 4 * jaw), (-20 - 4 * jaw, 78 + 3 * jaw),
               (-7, 85 + 3 * jaw), (7, 85 + 3 * jaw), (20 + 4 * jaw, 78 + 3 * jaw), (41 + 3 * jaw, 60 + 4 * jaw),
               (53, 34), (57, 4), (55, -40), (0, -70)]
    outline = [(x + turn * 7 * (y > 30) * (y / 90), y) for x, y in outline]
    c.shape(who["line"], [(x * 1.025, y * 1.012 + 0.6) for x, y in outline])
    c.shape(base, outline)
    f = turn * 13
    with c.inside(outline):
        s = -light  # the side in shade
        c.soft(mid, [(s * 60, -50), (s * 34 + f * 0.4, -20), (s * 41 + f * 0.4, 16), (s * 30 + f * 0.4, 44),
                     (s * 20, 70), (s * 4, 94), (s * 60, 96)], 3)
        c.soft(dark, [(s * 62, -50), (s * 51, 0), (s * 48, 34), (s * 32, 70), (s * 12, 94), (s * 62, 96)], 3)
        c.soft(mid, [(-60, -80), (60, -80), (58, -34), (30, -24), (0, -28), (-30, -24), (-58, -34)], 3)  # the hair's
        c.soft(high, [(-s * 40 + f, 22), (-s * 22 + f, 24), (-s * 24 + f, 38), (-s * 38 + f, 40)], 4)
        c.soft(high, [(-s * 6 + f, -14), (-s * 22 + f, -16), (-s * 18 + f, -6), (-s * 4 + f, -4)], 3)
        for side in (-1, 1):
            c.soft(who["blush"], [(side * 24 + f, 30), (side * 40 + f, 27), (side * 44 + f, 36), (side * 28 + f, 40)],
                   7, 170)
            c.soft(mid, [(side * 12 + f, 2), (side * 30 + f, -6), (side * 44 + f, 2), (side * 30 + f, 4)], 2, 200)
    # The nose: its shaded side, the tip and the nostrils.
    n = f * 1.25
    c.soft(mid, [(n + s * 3, 8), (n + s * 8, 34), (n + s * 9, 42), (n + s * 1, 44), (n + s * 3, 30)], 1)
    c.line(high, [(n - s * 1.5, 16), (n - s * 1.5, 34)], 2.4)
    c.oval(high, n - s * 1, 38, 2.6)
    c.line(dark, [(n - 6, 43), (n - 2, 45.5), (n + 2, 45.5), (n + 6, 43)], 1.8)
    for side in (-1, 1):
        far = side * turn > 0
        eye(c, who, side * 27 + f, side, open_, gaze, brow, 0.9 if far else 1.0, lashes, bool(tears))
    m = f * 1.1
    dark_lip, lip, wet = who["lip"]
    w = 15 + 3 * jaw
    corner = {"flat": 1, "sad": 3, "soft": -3, "parted": 1}[mouth]
    c.line(lip, [(m - w + 4, 63 + corner), (m - 4, 60), (m, 61), (m + 4, 60), (m + w - 4, 63 + corner)],
           4.4 if lashes else 2.4)
    c.shape(lip if lashes else mid, [(m - w + 5, 65 + corner * 0.7), (m, 64), (m + w - 5, 65 + corner * 0.7),
                                     (m + 5, 71.5), (m - 5, 71.5)])
    if lashes:
        c.line(wet, [(m - 5, 68), (m + 4, 68)], 2)
    if mouth == "parted":
        c.shape((66, 22, 34), [(m - 8, 64), (m, 62), (m + 8, 64), (m, 68)])
        c.line(WHITE[1], [(m - 4, 63.5), (m + 4, 63.5)], 1.4)
    c.line(dark_lip, [(m - w, 64 + corner), (m - 6, 63.5), (m, 64.5), (m + 6, 63.5), (m + w, 64 + corner)], 1.7)
    c.line(mid, [(m - 6, 76), (m + 6, 76)], 2)
    for k in range(tears):  # the wet track down the cheek, and the drop at its end
        side = (light, -light)[k]
        x, end = side * 31 + f, (50, 36)[k]
        track = [(x, 23), (x + side * 4, 32), (x + side * 3, 0.5 * end + 20), (x, end)]
        c.line(mid, [(a + 1.4, b) for a, b in track], 1.8)
        c.line(high, track, 1.8)
        c.oval(mid, x + 0.8, end + 2.6, 2.9, 3.6)
        c.oval(WHITE[2], x, end + 2, 2, 2.8)


def tress(c, colors, pts, width):
    """A long lock of hair: dark at its edges, lit along the middle."""
    dark, mid, light, high = colors
    c.leaf(AMELIA["line"], pts, width + 3)
    c.leaf(dark, pts, width)
    for shift, color, size in ((-0.16, mid, 0.62), (0.2, mid, 0.34), (-0.2, light, 0.26), (-0.02, light, 0.12),
                               (-0.24, high, 0.08)):
        c.leaf(color, [(x + width * shift * min(1, k * 0.7), y) for k, (x, y) in enumerate(pts)], width * size)


def amelia(c, x=340, y=128, scale=1.0, tilt=0.0, ink=False, **look):
    c.place(x, y, scale, tilt)
    hair = AMELIA["hair"]
    # Behind her: the long hair falling past her shoulders.
    c.shape(AMELIA["line"], [(-64, -60), (-78, 0), (-80, 60), (-84, 150), (84, 150), (80, 60), (78, 0), (64, -60),
                             (0, -108)])
    c.hair(hair[:3], [(-40, -80), (-70, 0), (-72, 60), (-76, 150)], [(40, -80), (70, 0), (72, 60), (76, 150)], 70, 6,
           "back", 6)
    c.place(x, y + 4 * scale, scale, tilt * 0.3)
    dress(c, ink)
    c.place(x, y, scale, tilt)
    neck = [(-19, 60), (-19, 96), (-34, 112), (0, 132), (34, 112), (19, 96), (19, 60)]
    c.shape(AMELIA["skin"][2], neck)
    with c.inside(neck):
        c.soft(AMELIA["skin"][0], [(-40, 60), (40, 60), (30, 92), (4, 104), (-24, 94)], 3)
        c.line(AMELIA["skin"][1], [(-5, 122), (-22, 113)], 1.6)
        c.line(AMELIA["skin"][1], [(5, 122), (22, 113)], 1.6)
    face(c, AMELIA, **look)
    # The hair over the crown, the long front locks, and shorter ones over the brow, from a parting off the middle.
    part = (8, -84)
    for side, near, far in ((-1, [(4, -86), (-30, -66), (-50, -26), (-59, 14), (-62, 62)],
                             [(2, -102), (-50, -88), (-73, -40), (-79, 12), (-80, 72)]),
                            (1, [(12, -86), (38, -68), (54, -30), (60, 10), (61, 60)],
                             [(12, -102), (56, -86), (74, -40), (80, 12), (81, 70)])):
        c.hair([AMELIA["line"], hair[0], hair[1]], near, far, 34, 9, f"under{side}", 5)
        for i, (dx, end, width) in enumerate([(80, 206, 30), (66, 222, 32), (74, 176, 26), (60, 150, 22)]):
            sway = 7 if i % 2 else -7
            tress(c, hair[1:], [(side * 34, -84), (side * (dx - 6), -30), (side * dx, 30), (side * (dx + sway), 90),
                                (side * (dx - sway * 0.6), end - 40), (side * (dx + sway * 1.4 - 8), end)], width)
        c.hair(hair[1:4], near[:4], far[:4], 40, 4.4, f"mid{side}", 4)
        c.hair(hair[3:], between(near, far, 0.3)[1:4], between(near, far, 0.8)[1:4], 9, 2, f"lit{side}", 3)
        for tx, ty, bow in ((12, -16, 4), (26, -12, 8), (39, -4, 13), (50, 10, 16), (57, 34, 16)):
            x1 = tx * side + 3
            bend = (part[0] + (x1 - part[0]) * 0.66 + side * bow * 0.4, -56 + ty * 0.3)
            c.leaf(AMELIA["line"], [part, bend, (x1, ty + 2)], 21)
            c.leaf(hair[2], [part, bend, (x1, ty)], 18)
            c.leaf(hair[1], [(part[0], part[1] + 4), (bend[0] - side * 4, bend[1] + 5), (x1, ty)], 6)
            c.leaf(hair[3], [part, (bend[0] + side * 2, bend[1] - 2), (x1 + side, ty - 10)], 8)
            c.leaf(hair[4], [(part[0] + side * 6, part[1] + 2), (bend[0] + side * 3, bend[1] - 4),
                             (x1 * 0.9 + side * 5, bend[1] + 14)], 2.8)
    ribbon(c, 68, -34)


def dress(c, ink):
    """A linen blouse under a laced green bodice, with her cloak about her shoulders."""
    blouse = [(-32, 100), (-66, 116), (-104, 134), (-122, 180), (-128, 300), (128, 300), (122, 180), (104, 134),
              (66, 116), (32, 100), (18, 122), (0, 130), (-18, 122)]
    c.shape(AMELIA["line"], [(a * 1.02, b - 1.5) for a, b in blouse])
    c.shape(LINEN[2], blouse)
    with c.inside(blouse):
        c.soft(LINEN[3], [(-70, 122), (-30, 112), (-20, 140), (-50, 170), (-84, 160)], 6)
        c.soft(LINEN[1], [(60, 116), (110, 130), (120, 210), (70, 210), (44, 160)], 7)
        for k in range(-7, 8):  # gathers running down from the neck
            top = (k * 6, 134 - abs(k) * 2.4)
            c.line(LINEN[1], [top, (k * 8.5, 152 - abs(k)), (k * 10, 176)], 2, 0.6)
            c.line(LINEN[3], [(top[0] + 2, top[1]), (k * 8.5 + 2.6, 150 - abs(k))], 1.4, 0.6)
        if ink:
            spill(c)
    c.line(LINEN[0], [(-33, 100), (-18, 124), (0, 132), (18, 124), (33, 100)], 5)
    c.line(LINEN[3], [(-33, 98), (-18, 122), (0, 130), (18, 122), (33, 98)], 3)
    bodice = [(-62, 300), (-58, 196), (-48, 172), (-24, 180), (0, 186), (24, 180), (48, 172), (58, 196), (62, 300)]
    for side in (-1, 1):
        c.line(GREEN[0], [(side * 52, 184), (side * 58, 150), (side * 56, 118)], 15)
        c.line(GREEN[2], [(side * 52, 184), (side * 58, 150), (side * 56, 118)], 11)
        c.line(GREEN[3], [(side * 52 - 3, 184), (side * 58 - 3, 150), (side * 56 - 3, 120)], 2)
    c.shape(GREEN[0], [(a * 1.04, b - 2) for a, b in bodice])
    c.shape(GREEN[2], bodice)
    with c.inside(bodice):
        c.soft(GREEN[1], [(20, 170), (70, 170), (70, 300), (26, 300)], 6)
        c.line(GREEN[3], [(-46, 176), (-24, 184), (0, 190), (24, 184), (46, 176)], 2)
        c.line(GREEN[0], [(0, 188), (0, 300)], 4)
        for b in range(200, 300, 16):
            c.line(LINEN[1], [(-9, b), (9, b + 9)], 2)
            c.line(LINEN[2], [(9, b), (-9, b + 9)], 2)
    for side in (-1, 1):
        fold = [(side * 74, 108), (side * 110, 122), (side * 142, 156), (side * 160, 230), (side * 166, 310),
                (side * 84, 310), (side * 88, 220), (side * 86, 160)]
        c.shape(CLOAK[0], [(a + side * 2, b - 2) for a, b in fold])
        c.shape(CLOAK[2], fold)
        with c.inside(fold):
            c.soft(CLOAK[1], [(side * 120, 120), (side * 170, 150), (side * 176, 310), (side * 130, 310)], 8)
            for k in range(4):
                a = 94 + 19 * k
                c.line(CLOAK[0], [(side * (a - 8), 128 + 8 * k), (side * a, 200), (side * (a + 4), 310)], 1.5, 5)
                c.line(CLOAK[3], [(side * (a - 5), 130 + 8 * k), (side * (a + 4), 200), (side * (a + 9), 310)], 1, 2.4)
        c.line(CLOAK[3], [(side * 74, 110), (side * 86, 160), (side * 88, 220), (side * 84, 310)], 2.4)


def spill(c):
    """Ink thrown at her: the place it hit, the drops flung from it, and where it ran."""
    r = rnd("ink")
    heart = [(-52, 132), (-34, 126), (-16, 138), (4, 136), (12, 150), (-4, 162), (-10, 178), (-30, 172), (-46, 184),
             (-60, 166), (-54, 150)]
    c.shape(INK[2], [(a * 1.05 + 1, b * 1.015 - 1) for a, b in heart])
    c.shape(INK[1], heart)
    c.soft(INK[0], [(-44, 138), (-20, 140), (0, 146), (-14, 166), (-44, 168)], 3)
    for _ in range(46):
        turn, far = r.uniform(0, 6.28), r.uniform(30, 82)
        size = r.uniform(0.7, 4.2) * (1.15 - far / 100)
        c.oval(INK[1], -22 + far * math.cos(turn), 154 + far * 0.6 * math.sin(turn), size * 1.2, size)
    for a, top, end in ((-46, 176, 206), (-31, 170, 222), (-14, 172, 198), (2, 154, 184)):
        c.line(INK[1], [(a, top), (a + 1, end)], 4, 2)
        c.oval(INK[1], a + 1, end, 2.2, 3)


def ribbon(c, x, y):
    dark, mid, light = (62, 92, 132), (112, 152, 190), (168, 204, 226)
    for s in (-1, 1):
        c.shape(dark, [(x, y), (x + s * 6, y - 13), (x + s * 21, y - 13), (x + s * 20, y + 7), (x + s * 7, y + 7)])
        c.shape(mid, [(x, y), (x + s * 7, y - 11), (x + s * 18, y - 11), (x + s * 17, y + 4), (x + s * 7, y + 4)])
        c.line(light, [(x + s * 4, y - 3), (x + s * 10, y - 8), (x + s * 17, y - 8)], 3, 1)
        c.line(dark, [(x + s * 2, y + 4), (x + s * 8, y + 22), (x + s * 5, y + 38)], 7, 8)
        c.line(mid, [(x + s * 2, y + 4), (x + s * 8, y + 22), (x + s * 5, y + 36)], 5, 5)
    c.oval(dark, x, y - 1, 6)
    c.oval(light, x - 1, y - 2, 3.4)


def jason(c, x=340, y=128, scale=1.0, tilt=0.0, **look):
    c.place(x, y, scale, tilt)
    hair = JASON["hair"]
    c.shape(hair[0], [(-62, -50), (-68, 0), (-62, 40), (-50, 66), (50, 66), (62, 40), (68, 0), (62, -50), (0, -100)])
    c.place(x, y + 4 * scale, scale, tilt * 0.3)
    coat(c)
    c.place(x, y, scale, tilt)
    neck = [(-28, 50), (-30, 98), (-42, 116), (0, 146), (42, 116), (30, 98), (28, 50)]
    c.shape(JASON["skin"][2], neck)
    with c.inside(neck):
        c.soft(JASON["skin"][0], [(-40, 60), (40, 60), (32, 96), (4, 110), (-28, 98)], 3)
    for side in (-1, 1):
        c.oval(JASON["line"], side * 60, 18, 9, 16)
        c.oval(JASON["skin"][1], side * 60, 18, 7.6, 14.4)
        c.oval(JASON["skin"][0], side * 59, 18, 3.6, 9)
    face(c, JASON, jaw=1.0, lashes=False, **look)
    # A mass of hair with a ragged edge, then the untidy locks lying over it.
    mass = [(-61, 22), (-73, 8), (-67, -4), (-79, -18), (-70, -30), (-80, -50), (-68, -58), (-70, -80), (-54, -82),
            (-48, -102), (-32, -97), (-20, -115), (-4, -103), (16, -116), (26, -102), (48, -104), (50, -88), (70, -78),
            (65, -62), (80, -44), (70, -32), (79, -12), (67, -4), (72, 12), (60, 22), (54, -20), (0, -46), (-54, -20)]
    c.shape(JASON["line"], [(px * 1.03, py * 1.02) for px, py in mass], smooth=False)
    c.shape(hair[1], mass, smooth=False)
    crown = (12, -92)
    r = [(-62, 24, 26), (62, 22, 26), (-72, 6, 24), (72, 8, 24), (-52, 6, 26), (54, 2, 26), (-70, -20, 22),
         (71, -18, 22), (-40, -4, 26), (43, -10, 26), (-6, -14, 24), (30, -2, 26), (-27, 4, 27), (12, -8, 25)]
    for i, (tx, ty, width) in enumerate(r):
        lock(c, hair, crown, (tx, ty), width, i)
    for i, (tx, ty) in enumerate([(-66, -56), (66, -58), (-50, -90), (50, -92), (-20, -108), (20, -108)]):
        lock(c, hair, (tx * 0.1 + 10, -84), (tx, ty), 17, i)


def coat(c):
    """The heavy blue coat with its fur collar, open over a laced tunic."""
    tunic = [(-44, 100), (-70, 124), (-74, 300), (74, 300), (70, 124), (44, 100), (0, 148)]
    c.shape(TUNIC[0], [(-50, 104), (50, 104), (20, 170), (-20, 170)])
    c.shape(TUNIC[2], tunic)
    with c.inside(tunic):
        c.soft(TUNIC[1], [(16, 120), (80, 110), (80, 300), (30, 300)], 6)
        c.shape(TUNIC[0], [(-7, 138), (7, 138), (3, 214), (-3, 214)])
        for b in range(152, 214, 14):
            c.line(LINEN[1], [(-10, b), (10, b + 8)], 1.8)
            c.line(LINEN[2], [(10, b), (-10, b + 8)], 1.8)
        for k in (-46, -28, 30, 48):
            c.line(TUNIC[1], [(k, 140), (k * 1.05, 220), (k * 0.96, 300)], 2, 3)
    for side in (-1, 1):
        body = [(side * 52, 116), (side * 92, 118), (side * 138, 142), (side * 160, 200), (side * 168, 310),
                (side * 48, 310), (side * 46, 200)]
        c.shape(JASON["line"], [(a + side * 2, b - 2) for a, b in body])
        c.shape(COAT[2], body)
        with c.inside(body):
            c.soft(COAT[1], [(side * 110, 124), (side * 170, 160), (side * 176, 310), (side * 126, 310)], 8)
            c.line(COAT[0], [(side * 104, 160), (side * 114, 210), (side * 112, 310)], 3, 5)
            c.line(COAT[3], [(side * 108, 162), (side * 118, 210), (side * 117, 310)], 1.4, 2)
            c.line(COAT[1], [(side * 78, 170), (side * 82, 240), (side * 76, 310)], 2, 4)
            c.line(COAT[3], [(side * 96, 126), (side * 130, 144), (side * 150, 186)], 2.4, 1)
        for b in (220, 262):
            c.oval(JASON["line"], side * 60, b, 5)
            c.oval((190, 152, 82), side * 60, b, 3.8)
            c.oval((240, 214, 148), side * 60 - 1.2, b - 1.2, 1.4)
        r = rnd("fur", side)
        for shade in (0, 1, 2, 3):  # tufts, the lit ones on top
            for k in range(44):
                t = k / 43
                a = side * (34 + 26 * min(1, t * 3) ** 0.7 + r.uniform(-9, 9) * (1.3 - shade * 0.25))
                b = 98 + 214 * max(0, t - 0.12) - 6 * math.sin(math.pi * t)
                c.leaf(FUR[shade], [(a, b), (a + side * 4, b + 8), (a + side * r.uniform(2, 9), b + r.uniform(13, 20))],
                       10 - 1.9 * shade)


def lock(c, hair, root, tip, width, key):
    """A tuft of short hair, from the crown out to its tip."""
    (x0, y0), (x1, y1) = root, tip
    side = 1 if x1 > x0 else -1
    mx, my = x0 + (x1 - x0) * 0.68 + side * 4, y0 + (y1 - y0) * 0.42
    c.leaf(hair[0], [(x0, y0), (mx, my), (x1, y1 + 2)], width + 3)
    c.leaf(hair[2 + (key % 3 == 0)], [(x0, y0), (mx, my), (x1, y1)], width)
    c.leaf(hair[1], [(x0, y0 + 4), (mx - side * width * 0.26, my + width * 0.2), (x1, y1)], width * 0.36)
    c.leaf(hair[3], [(x0, y0), (mx + side * width * 0.16, my - width * 0.12), (x1, y1 - 9)], width * 0.4)
    c.leaf(hair[4], [(x0 + side * 5, y0 + 2), (mx + side * width * 0.2, my - width * 0.18),
                     ((mx + x1) / 2 + side * 2, (my + y1) / 2 - 2)], width * 0.16)


def jason_back(c, x, y, scale=1.0, tilt=0.0):
    """Jason from behind, down to the hem of his coat."""
    c.place(x, y, scale)
    body = [(-40, 96), (-96, 118), (-140, 150), (-160, 220), (-172, 420), (172, 420), (160, 220), (140, 150), (96, 118),
            (40, 96)]
    c.shape(JASON["line"], [(a * 1.02, b - 2) for a, b in body])
    c.shape(COAT[2], body)
    with c.inside(body):
        c.soft(COAT[1], [(40, 100), (180, 150), (190, 420), (70, 420), (50, 240)], 10)
        c.line(COAT[0], [(0, 130), (3, 260), (0, 420)], 2, 4)
        for side in (-1, 1):
            c.line(COAT[0], [(side * 106, 160), (side * 118, 230), (side * 112, 420)], 3, 6)
            c.line(COAT[3], [(side * 111, 160), (side * 123, 230), (side * 118, 420)], 1.4, 2.4)
            c.line(COAT[1], [(side * 40, 150), (side * 62, 250), (side * 56, 420)], 3, 6)
            c.line(COAT[3], [(side * 84, 122), (side * 128, 146), (side * 146, 200)], 3, 1)
    r = rnd("nape")
    for shade in range(4):
        for k in range(40):
            a = -72 + 144 * k / 39 + r.uniform(-4, 4)
            b = 82 + 22 * math.cos(a / 72 * 1.3) + r.uniform(-6, 6) * (1.2 - shade * 0.25)
            c.leaf(FUR[shade], [(a, b), (a * 1.03, b + 9), (a * 1.08 + r.uniform(-4, 4), b + r.uniform(16, 24))],
                   12 - 2.2 * shade)
    c.place(x, y, scale, tilt)
    hair = JASON["hair"]
    for side in (-1, 1):
        c.oval(JASON["line"], side * 63, 18, 8, 15)
        c.oval(JASON["skin"][1], side * 63, 18, 6.6, 13.4)
    mass = [(-61, 40), (-73, 16), (-67, 4), (-79, -18), (-70, -30), (-80, -50), (-68, -58), (-70, -80), (-54, -82),
            (-48, -102), (-32, -97), (-20, -115), (-4, -103), (16, -116), (26, -102), (48, -104), (50, -88), (70, -78),
            (65, -62), (80, -44), (70, -32), (79, -12), (67, -4), (72, 16), (60, 40), (40, 84), (16, 80), (4, 94),
            (-14, 82), (-34, 88)]
    c.shape(JASON["line"], [(a * 1.03, b * 1.02) for a, b in mass], smooth=False)
    c.shape(hair[1], mass, smooth=False)
    crown = (-6, -72)
    ends = [(-44, 84), (44, 82), (-22, 90), (24, 88), (0, 96), (-62, 52), (62, 50), (-34, 62), (36, 58), (-12, 66),
            (14, 62), (-72, 22), (73, 20), (-50, 34), (52, 30), (-24, 38), (28, 34), (2, 40), (-74, -14), (75, -16),
            (-44, 4), (46, 0), (-16, 10), (18, 8)]
    for i, tip in enumerate(ends):
        lock(c, hair, crown, tip, 27 - i % 3 * 2, i)
    for i, tip in enumerate([(-66, -56), (66, -58), (-50, -90), (50, -92), (-20, -108), (20, -108)]):
        lock(c, hair, (tip[0] * 0.1 - 6, -78), tip, 17, i)


def amelia_back(c, x, y, scale=1.0, tilt=0.0, bowed=0):
    """Amelia from behind: her hair down over her cloak. Bowed, her head sinks between her shoulders."""
    c.place(x, y, scale, tilt * 0.35)
    body = [(-34, 92), (-84, 116), (-118, 152), (-132, 220), (-168, 420), (168, 420), (132, 220), (118, 152), (84, 116),
            (34, 92)]
    c.shape(AMELIA["line"], [(a * 1.02, b - 2) for a, b in body])
    c.shape(CLOAK[2], body)
    with c.inside(body):
        c.soft(CLOAK[1], [(40, 100), (150, 150), (180, 420), (80, 420), (60, 240)], 10)
        for k in range(-6, 7):
            c.line(CLOAK[0], [(k * 13, 130), (k * 18, 250), (k * 26, 420)], 2, 8)
            c.line(CLOAK[3], [(k * 13 + 4, 130), (k * 18 + 6, 250), (k * 26 + 9, 420)], 1, 3)
    c.place(x, y + bowed * scale, scale, tilt)
    hair = AMELIA["hair"]
    c.shape(AMELIA["line"], [(-66, -50), (-80, 10), (-84, 100), (-66, 200), (66, 200), (84, 100), (80, 10), (66, -50),
                             (0, -106)])
    for i, (dx, end, width) in enumerate([(78, 214, 30), (62, 238, 34), (44, 226, 34), (26, 248, 36), (8, 236, 34)]):
        for side in (-1, 1):
            sway = 8 if (i + side) % 2 else -8
            tress(c, hair[1:], [(side * dx * 0.2, -92), (side * dx * 0.9, -52), (side * dx, 20),
                                (side * dx + sway, 90), (side * dx - sway, 160), (side * dx * 0.9 + sway, end)], width)
    c.hair(hair[1:4], [(-4, -98), (-52, -78), (-74, -30), (-76, 20)], [(4, -98), (52, -78), (74, -30), (76, 20)],
           70, 5, "crown", 3)
    c.hair(hair[3:], [(-6, -94), (-30, -80), (-42, -48)], [(2, -94), (20, -80), (26, -48)], 18, 2.4, "shine")
    ribbon(c, -62, -34)
