"""Animals on the map that can be ridden: the Cervidæ and Daniel's old horses.

`beast(kind, facing, frame, rider)` returns a sprite with the feet on its bottom row.
Frames 0-3 are a gallop, STAND is at rest. Drawn with the same shaded parts as the
battle enemies, so they are as solid as the people beside them.
"""
import pygame

from game.engine.enemies import BONE, LEATHER, Canvas, _finish

STAND = 4
W, H = 40, 36  # the canvas adds 32 pixels to each side and 40 above
HIDE = [(26, 18, 22), (50, 36, 32), (80, 58, 44), (110, 82, 60), (142, 112, 82)]
RUFF = [(52, 46, 48), (88, 78, 72), (126, 114, 98), (162, 148, 126), (194, 180, 154)]
HOOF = [(12, 10, 14), (22, 18, 24), (36, 30, 34), (52, 46, 48)]
BAY = [(20, 14, 18), (40, 26, 26), (64, 42, 36), (90, 62, 50), (118, 86, 66)]
GREY = [(30, 30, 40), (56, 56, 66), (86, 86, 94), (118, 116, 120), (150, 146, 144)]
MANE = [(10, 8, 12), (20, 16, 20), (34, 28, 32), (52, 44, 46)]
BLACK = [(6, 6, 12), (14, 14, 24), (26, 26, 38), (44, 46, 62), (84, 92, 116)]  # polished: it takes a hard light
WHITE = [(70, 72, 90), (120, 122, 136), (168, 168, 174), (204, 202, 200), (232, 228, 220)]
BROWN = [(28, 18, 18), (54, 34, 28), (86, 56, 40), (116, 78, 54), (146, 104, 72)]
DARK_BROWN = [(16, 12, 16), (32, 22, 24), (52, 36, 32), (74, 52, 44), (98, 72, 58)]
ROAN = [(34, 26, 30), (62, 48, 48), (96, 76, 72), (126, 104, 96), (156, 134, 122)]
COATS = {"cervidae": HIDE, "bay": BAY, "grey": GREY, "black": BLACK, "white": WHITE, "brown": BROWN,
         "dark_brown": DARK_BROWN, "roan": ROAN}
# Side gallop. Body height, then (knee, hoof) for the hind and fore legs, near side first.
GALLOP = [
    (-3, ((-2, 20), (-14, 26)), ((1, 21), (-9, 29)), ((44, 20), (56, 25)), ((41, 21), (51, 29))),  # flying
    (0, ((10, 22), (4, 27)), ((13, 22), (9, 29)), ((38, 23), (42, 34)), ((36, 23), (36, 34))),     # forefeet land
    (2, ((14, 23), (20, 34)), ((12, 23), (15, 34)), ((36, 22), (26, 27)), ((38, 22), (30, 29))),   # gathered
    (-1, ((6, 23), (-2, 34)), ((8, 23), (3, 34)), ((42, 17), (42, 26)), ((40, 18), (37, 27))),     # pushing off
    (0, ((5, 22), (6, 34)), ((10, 22), (12, 34)), ((34, 22), (35, 34)), ((30, 22), (29, 34))),     # standing
]


def _antlers_side(c, by, far):
    ramp = c.part(BONE, 1.4, kind="skin", bias=-0.25 if far else 0.05)
    o = 6 if far else 0
    c.stroke(ramp, [(45 + o, -15 + by, 1.6), (37 + o, -20 + by, 1.5), (28 + o, -27 + by, 1.2), (25 + o, -37 + by, .7)])
    tines = ((38, -20), (40, -33)), ((30, -26), (33, -38)), ((44, -16), (52, -25)), ((33, -23), (22, -24))
    for a, b in tines[:1] if far else tines:
        c.stroke(ramp, [(a[0] + o, a[1] + by, 1.2), ((a[0] + b[0]) / 2 + o, (a[1] + b[1]) / 2 + 1 + by, 1),
                        (b[0] + o, b[1] + by, .6)])


def _side(kind, frame):
    c = Canvas(W, H, f"{kind}{frame}")
    coat, deer = COATS[kind], kind == "cervidae"
    by, hind_n, hind_f, fore_n, fore_f = GALLOP[frame]

    def leg(top, joint, r, bias):
        (kx, ky), (hx, hy) = joint
        p = c.part(coat, 3, bias=bias)
        c.stroke(p, [(top[0], top[1] + by, r), (kx, ky + by * .5, r * .5), (hx, hy - 2, 1.7)])
        hoof = c.part(HOOF, 1.5)
        c.stroke(hoof, [(hx, hy - 1.5, 1.9), (hx + .8, hy - .5, 2.1)])

    if deer:
        _antlers_side(c, by, True)
    leg((8, 12), hind_f, 5.5, -0.22)
    leg((33, 13), fore_f, 5, -0.22)
    tail = c.part(RUFF if deer else MANE, 2)
    flow = 0 if frame == STAND else -5
    if deer:
        c.stroke(tail, [(0, 5 + by, 2.4), (-4 + flow / 3, 8 + by, 1.6)])
    else:
        c.stroke(tail, [(0, 5 + by, 2.4), (-5 + flow, 10 + by, 3), (-6 + flow * 2, 20 + by + flow, 1.6)])
    body = c.part(coat, 8)
    c.stroke(body, [(8, 9 + by, 8.5), (20, 10 + by, 7.8), (33, 9 + by, 8.8)])
    neck = c.part(coat, 5)
    c.stroke(neck, [(34, 5 + by, 7), (40, -4 + by, 5), (45, -10 + by, 4.2)])
    if deer:  # a pale, shaggy chest
        ruff = c.part(RUFF, 3, kind="fur")
        c.poly(ruff, [(44, -5 + by), (48, -2 + by), (46, 8 + by), (41, 17 + by), (36, 13 + by), (38, 3 + by)])
        c.tufts(ruff, 36, 47, 10 + by, 6, 3, lean=0.1)
    else:
        mane = c.part(MANE, 2, folds=.6, fold_len=3)
        c.poly(mane, [(47, -16 + by), (40, -13 + by), (34, -4 + by), (28, 2 + by), (33, 5 + by), (39, -2 + by),
                      (44, -8 + by)])
    head = c.part(coat, 3.5, bias=0.04)
    c.poly(head, [(42, -14 + by), (48, -16 + by), (54, -11 + by), (60, -7 + by), (59, -3 + by), (53, -4 + by),
                  (46, -4 + by), (42, -8 + by)])
    ear = c.part(coat, 1.5, bias=0.1)
    c.poly(ear, [(44, -14 + by), (37, -18 + by), (41, -11 + by)] if deer else
           [(44, -14 + by), (43, -21 + by), (48, -15 + by)])
    leg((8, 11), hind_n, 7, 0)
    leg((34, 12), fore_n, 5.8, 0)
    if deer:
        _antlers_side(c, by, False)
        c.line((-1, 9 + by), (1, 14 + by), RUFF[3])
    else:
        rein = LEATHER[1]
        c.line((53, -12 + by), (51, -4 + by), rein)
        c.line((52, -6 + by), (32, 1 + by), rein)
    c.px(50, -11 + by, (12, 10, 14))
    c.px(51, -11 + by, (12, 10, 14))
    c.px(50, -12 + by, (190, 180, 160))
    c.line((58, -7 + by), (59, -5 + by), HOOF[1])
    return _finish(c)


HOOVES = [((31, 27), -2), ((35, 31), 0), ((27, 32), -1), ((32, 35), 0), ((35, 35), 0)]


def _front_antlers(c, by):
    ramp = c.part(BONE, 1.4, kind="skin", bias=0.05)
    for m in (-1, 1):
        def x(v, m=m):
            return 20 + m * v
        c.stroke(ramp, [(x(3), -13 + by, 1.8), (x(10), -20 + by, 1.7), (x(19), -26 + by, 1.4), (x(22), -36 + by, .8)])
        for a, b in (((6, -16), (7, -25)), ((12, -21), (12, -33)), ((17, -25), (28, -28)), ((13, -22), (23, -20))):
            c.stroke(ramp, [(x(a[0]), a[1] + by, 1.2), (x(b[0]), b[1] + by, .6)])


def _ahead(kind, frame, head):
    """Seen from the front. The head is a layer of its own, so a rider can sit behind it."""
    c = Canvas(W, H, f"{kind}{frame}f{head}")
    coat, deer = COATS[kind], kind == "cervidae"
    (left, right), by = HOOVES[frame]
    if not head:
        for x, hoof in ((13, right), (27, left)):
            p = c.part(coat, 3, bias=-0.3)
            c.stroke(p, [(x, 14 + by, 4), (x, hoof - 3, 2)])
        body = c.part(coat, 9)
        c.ellipse(body, (7, -4 + by, 26, 27))
        for x, hoof in ((15, left), (25, right)):
            p = c.part(coat, 3)
            c.stroke(p, [(x, 14 + by, 4.6), (x, hoof - 7, 2.6), (x, hoof - 2, 2)])
            c.ellipse(c.part(HOOF, 1.5), (x - 3, hoof - 3, 6, 4))
        if deer:
            ruff = c.part(RUFF, 4, kind="fur")
            c.ellipse(ruff, (12, -2 + by, 16, 18))
            c.tufts(ruff, 13, 27, 15 + by, 6, 3)
        return _finish(c)
    if deer:
        _front_antlers(c, by)
    neck = c.part(coat, 5, bias=-0.08)
    c.stroke(neck, [(20, 6 + by, 7), (20, -4 + by, 5.5)])
    for m in (-1, 1):
        ear = c.part(coat, 1.5, bias=0.08)
        c.poly(ear, [(20 + m * 5, -11 + by), (20 + m * 13, -13 + by), (20 + m * 5, -7 + by)] if deer else
               [(20 + m * 2, -12 + by), (20 + m * 5, -20 + by), (20 + m * 7, -11 + by)])
    face = c.part(coat, 5, bias=0.05)
    c.poly(face, [(14, -12 + by), (26, -12 + by), (26, -5 + by), (23, 5 + by), (22, 9 + by), (18, 9 + by), (17, 5 + by),
                  (14, -5 + by)])
    if not deer:
        c.poly(c.part(MANE, 1.5), [(17, -14 + by), (23, -14 + by), (21, -4 + by), (19, -6 + by)])
    for x in (15, 24):
        c.px(x, -5 + by, (12, 10, 14))
        c.px(x + 1, -5 + by, (12, 10, 14))
        c.px(x, -6 + by, (190, 180, 160))
    c.line((18, 6 + by), (22, 6 + by), HOOF[1])
    return _finish(c)


def _behind(kind, frame):
    c = Canvas(W, H, f"{kind}{frame}b")
    coat, deer = COATS[kind], kind == "cervidae"
    (left, right), by = HOOVES[frame]
    if deer:
        _front_antlers(c, by)
    neck = c.part(coat, 5, bias=-0.1)
    c.stroke(neck, [(20, 4 + by, 7), (20, -8 + by, 5)])
    if not deer:
        for m in (-1, 1):
            c.poly(c.part(coat, 1.5), [(20 + m * 2, -11 + by), (20 + m * 4, -18 + by), (20 + m * 6, -9 + by)])
        c.poly(c.part(MANE, 2), [(18, -12 + by), (22, -12 + by), (23, 4 + by), (17, 4 + by)])
    for x, hoof in ((14, left), (26, right)):
        p = c.part(coat, 4)
        c.stroke(p, [(x, 12 + by, 6), (x, hoof - 8, 2.8), (x, hoof - 2, 2)])
        c.ellipse(c.part(HOOF, 1.5), (x - 3, hoof - 3, 6, 4))
    rump = c.part(coat, 9)
    c.ellipse(rump, (7, -4 + by, 26, 25))
    if deer:
        patch = c.part(RUFF, 3, kind="fur")
        c.ellipse(patch, (15, 4 + by, 10, 13))
    tail = c.part(coat if deer else MANE, 2)
    c.stroke(tail, [(20, 3 + by, 2.4), (20, (11 if deer else 24) + by, 1.4)])
    return _finish(c)


def _seat(out, rider, x, y):
    """Sit someone at (x, y), their legs lost against the animal."""
    out.blit(rider, (x - rider.get_width() // 2, y - rider.get_height() + 13),
             (0, 0, rider.get_width(), rider.get_height() - 13))


def beast(kind, facing, frame, rider=None, look=None):
    """`rider` is a person's sprite facing the same way (facing right when `facing` is left), and `look` theirs."""
    out = pygame.Surface((W + 64, H + 60), pygame.SRCALPHA)
    if facing in ("left", "right"):
        by = GALLOP[frame][0]
        out.blit(_side(kind, frame), (0, 20))
        if rider:
            _seat(out, rider, 32 + 21, 60 + 6 + by)
            hip, knee, heel = (32 + 21, 60 + 5 + by), (32 + 26, 60 + 11 + by), (32 + 23, 60 + 19 + by)
            cloth = look.get("legs", look["body"])  # a skirt covers the leg
            for grow, legs, boot in ((2, (14, 10, 16), (14, 10, 16)), (0, cloth, look["boots"])):
                pygame.draw.line(out, legs, hip, knee, 5 + grow)
                pygame.draw.line(out, boot, knee, heel, 4 + grow)
                pygame.draw.line(out, boot, heel, (heel[0] + 3, heel[1] + 1), 3 + grow)
        return pygame.transform.flip(out, True, False) if facing == "left" else out
    by = HOOVES[frame][1]
    if facing == "down":
        out.blit(_ahead(kind, frame, False), (0, 20))
        if rider:
            _seat(out, rider, 52, 60 + 4 + by)
        out.blit(_ahead(kind, frame, True), (0, 20))
    else:
        out.blit(_behind(kind, frame), (0, 20))
        if rider:
            _seat(out, rider, 52, 60 + 8 + by)
    return out


def dove(flap):
    """Amelia's dove: 0 at rest, 1 and 2 with its wings up and down."""
    s = pygame.Surface((17, 13), pygame.SRCALPHA)
    white, shade, dark = (222, 222, 226), (168, 172, 188), (96, 100, 122)
    rows = ["....ww...", "...wwek..", "..wwww...", "wwwwww...", "ssssw....", "..o.o...."]
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                s.set_at((x + 4, y + 6), {"w": white, "s": shade, "e": (30, 24, 34), "k": (190, 130, 90),
                                          "o": (170, 110, 90)}[ch])
    if flap:
        tip = 0 if flap == 1 else 12
        pygame.draw.polygon(s, white, [(6, 9), (10, 9), (3, tip)])
        pygame.draw.line(s, dark, (10, 9), (3, tip))
    return s
