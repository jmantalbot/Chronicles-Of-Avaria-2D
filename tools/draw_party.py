"""Draw the party's battle sprites into assets/battlers/: the walking cast, seen from behind and larger.

    .venv\\Scripts\\python tools/draw_party.py

Each PNG holds the poses in art.BATTLER_POSES side by side. Jason's swords, Eric's trident and the
Shield of Faith are sheets of their own, holding only what shows of them, to lay over the wearer's.
The enemy stands to the left and beyond, so leaning left is leaning in.
"""

import pygame
from draw_enemies import BONE, CREAM, DARK, GOLD, IRON, LEATHER, LINE, RED, ROOT, SKIN, STEEL, WOOD, Figure

from game.engine.art import BATTLER_POSES, DIRS

OUT = ROOT / "assets" / "battlers"
W, H = 224, 184
# lean: pixels the head moves (- is toward the enemy); drop: how far the knees bend; arm: degrees the weapon arm
# swings up from rest; blade: where it points (90 is straight up); behind: the arm is beyond the body.
POSES = {
    "idle": dict(lean=0, drop=0, arm=0, blade=80),
    "breathe": dict(lean=0, drop=-1, arm=2, blade=81),
    "ready": dict(lean=2, drop=4, arm=20, blade=68),
    "windup": dict(lean=9, drop=7, arm=84, blade=40),
    "strike": dict(lean=-13, drop=5, arm=196, blade=158, behind=True),
    "follow": dict(lean=-15, drop=9, arm=222, blade=200, behind=True),
    "guard": dict(lean=3, drop=8, arm=128, blade=125, behind=True),
    "cast": dict(lean=-2, drop=0, arm=112, blade=94),
    "hurt": dict(lean=12, drop=7, arm=-12, blade=48),
    "fall": dict(lean=14, drop=34, arm=-26, blade=6),
}
SHOULDER, HAND = (25, 70), (39, 47)
SWORDS = {"white": (("f4f4f6", "b9c4da"), "7092c4"), "black": (("38343f", "1d1a24"), "9680d6"),
          "green": (("bdf0b0", "7cc487"), None), "steel": (STEEL, None)}
TRIDENTS = {"trident": (GOLD, GOLD), "fish_spear": (WOOD, STEEL)}


def stand(f):
    p = POSES[f.pose]

    def move(x, y):
        up = max(0.0, y / 124)
        return x + p["lean"] * up ** 1.3, max(min(y, 0), y - p["drop"] * min(1.0, up * 2.4))
    f.move = move
    return p


def sword(f, kind, hand=HAND):
    """Held at `hand` and pointing straight up, before it is turned."""
    x, y = hand
    if kind in TRIDENTS:
        shaft, points = TRIDENTS[kind]
        f.part(shaft, f.limb((x, y - 44, 1.8), (x, y + 46, 1.8)), shade=1)
        f.part(points, f.poly((x - 11, y + 62), (x - 8, y + 46), (x, y + 42), (x + 8, y + 46), (x + 11, y + 62),
                            (x + 7, y + 60), (x + 5, y + 50), (x + 3, y + 50), (x, y + 68), (x - 3, y + 50),
                            (x - 5, y + 50), (x - 7, y + 60)), shade=2)
        return
    blade, signs = SWORDS[kind]
    f.part(blade, f.poly((x - 4, y + 8), (x - 4, y + 56), (x, y + 64), (x + 4, y + 56), (x + 4, y + 8)), shade=3)
    if signs:
        for s in range(15, 54, 8):
            f.stroke(signs, (x, y + s), (x, y + s + 3), r=0.9)
    f.part(LEATHER, f.limb((x, y - 8, 1.8), (x, y + 6, 1.8)), shade=1)
    f.part(GOLD, f.limb((x - 9, y + 7, 2), (x + 9, y + 7, 2)), shade=2)
    f.part(GOLD, f.oval(x, y - 10, 3, 3), shade=1)


def arm(f, p, sleeve, cuff, glove, weapon, wide=8):
    """The right arm and whatever it holds, swung from the shoulder."""
    with f.turn(SHOULDER, p["arm"]):
        if weapon:
            with f.turn(HAND, p["blade"] - 90 - p["arm"]):
                sword(f, weapon)
        f.part(glove, f.oval(*HAND, 6, 6), shade=3)
        f.part(sleeve, f.limb((*SHOULDER, wide), (34, 58, wide - 0.5), (37, 54, wide - 1)))
        if cuff:
            f.part(cuff, f.limb((31, 51, 3), (43, 55, 3)), shade=2)


def legs(f, colors, wrap=None, wide=7):
    for x in (-10, 10):
        f.part(colors, f.poly((x - wide, 24), (x + wide, 24), (x + wide, 6), (x + wide + 1, 0), (x - wide - 1, 0),
                              (x - wide, 6)), shade=4)
        if wrap:
            for y in (17, 11):
                f.mark(wrap, f.poly((x - wide, y + 3), (x + wide, y + 3), (x + wide, y), (x - wide, y)))


def jason(f, weapon=None, shield=False, armour=False):
    """Blue coat, cream fur, red mittens, and hair that won't lie down."""
    p = stand(f)
    coat, fur, glove, boot = ("36598c", "26406a"), CREAM, RED, LEATHER
    if armour:
        coat, fur, glove, boot = ("8b93a6", "666e82"), ("565e72", "414859"), ("6f778b", "535b6e"), ("565e72", "414859")
    hair = ("ecc466", "c4913c")
    if p.get("behind"):
        arm(f, p, coat, fur, glove, weapon)
    legs(f, boot)
    f.part(glove, f.oval(-38, 42, 6, 7), shade=3)
    f.part(coat, f.limb((-25, 70, 8), (-34, 58, 7.5), (-37, 51, 7)))
    f.part(fur, f.limb((-43, 51, 3), (-31, 48, 3)), shade=2)
    f.part(coat, f.poly((-25, 78), (25, 78), (27, 50), (33, 20), (-33, 20), (-27, 50)), shade=8)
    f.stroke(coat[1], (0, 46), (0, 20), r=1)
    f.trim((-30, 41), (30, 41), (GOLD[0], coat[1]), 2.6, 7)
    f.part(fur, f.poly((-35, 25), (35, 25), (37, 16), (-37, 16)), shade=4, under=2)
    f.part(fur, f.blob((-29, 76), (-24, 86), (0, 90), (24, 86), (29, 76), (18, 69), (0, 66), (-18, 69)),
           shade=5, under=3)
    for x in (-17, -6, 5, 16):
        f.stroke(fur[1], (x, 72), (x + 3, 76), r=0.8)
    f.part(hair, f.poly((-23, 84), (-26, 100), (-22, 116), (-10, 123), (2, 123), (6, 131), (12, 128), (11, 121),
                        (21, 115), (28, 117), (25, 108), (26, 98), (22, 82), (16, 86), (11, 78), (5, 84), (-2, 76),
                        (-8, 83), (-14, 77), (-17, 85)), shade=7, under=1)
    for a, b in (((-14, 104), (-16, 88)), ((-3, 100), (-4, 84)), ((8, 104), (9, 88)), ((-8, 117), (-13, 110))):
        f.stroke(hair[1], a, b, r=1)
    if not p.get("behind"):
        arm(f, p, coat, fur, glove, weapon)
    if shield:
        x, y = -40, 48
        f.part(GOLD, f.poly((x - 15, y + 18), (x + 15, y + 18), (x + 15, y - 2), (x + 9, y - 14), (x, y - 22),
                            (x - 9, y - 14), (x - 15, y - 2)), shade=4)
        f.mark(CREAM[0], f.poly((x - 2, y + 20), (x + 2, y + 20), (x + 2, y - 24), (x - 2, y - 24)),
               f.poly((x - 16, y + 7), (x + 16, y + 7), (x + 16, y + 3), (x - 16, y + 3)))


def eric(f, weapon=None):
    """The long drab coat, a blue scarf, and short hair."""
    p = stand(f)
    coat, scarf, hair = ("857b5e", "625a44"), ("7f9db5", "5b7690"), ("dcb868", "a47f42")
    if p.get("behind"):
        arm(f, p, coat, CREAM, SKIN, weapon, 7.5)
    legs(f, LEATHER, CREAM[0])
    f.part(SKIN, f.oval(-36, 41, 5, 6), shade=2)
    f.part(coat, f.limb((-24, 70, 7.5), (-33, 58, 7), (-35, 50, 7)))
    f.part(CREAM, f.limb((-41, 49, 2.6), (-30, 47, 2.6)), shade=2)
    f.part(coat, f.poly((-24, 79), (24, 79), (26, 50), (33, 13), (2, 13), (0, 40), (-2, 13), (-33, 13), (-26, 50)),
           shade=8)
    f.part(("b06a3c", "7f4826"), f.limb((-12, 50, 2), (12, 50, 2)), shade=2)
    for a, b in (((-16, 42), (-20, 18)), ((15, 42), (18, 18))):
        f.stroke(coat[1], a, b, r=1)
    f.part(SKIN, f.poly((-11, 92), (11, 92), (11, 80), (-11, 80)), shade=4)
    f.part(scarf, f.blob((-22, 79), (-12, 87), (12, 87), (22, 79), (12, 72), (-12, 72)), shade=5, under=2)
    f.part(SKIN, f.oval(-23, 100, 4, 5), f.oval(23, 100, 4, 5), shade=2)
    f.part(hair, f.poly((-21, 92), (-24, 104), (-22, 117), (-10, 124), (12, 124), (22, 117), (24, 104), (21, 92),
                        (12, 88), (-12, 88)), shade=7)
    for a, b in (((-10, 112), (-12, 97)), ((0, 108), (-1, 94)), ((10, 112), (11, 98)), ((-4, 120), (6, 117))):
        f.stroke(hair[1], a, b, r=1)
    if not p.get("behind"):
        arm(f, p, coat, CREAM, SKIN, weapon, 7.5)


def collin(f):
    """Broad and green, one long plait, and the bow."""
    stand(f)
    aim = f.pose in ("windup", "strike")
    coat, hair = ("7f8f40", "596a2e"), ("d99c36", "a96f24")
    hx, hy = (-58, 76) if aim else (-50, 66) if f.pose in ("guard", "follow") else (-42, 48)
    tips = curve_bow(hx, hy, 52)
    pull = (18, 84) if f.pose == "windup" else None
    string = [tips[0], pull or tips[-1], tips[-1]]
    f.part((CREAM[1], CREAM[1]), f.limb(*[(*q, 0.5) for q in string], smooth=False), shade=0, line=None)
    if pull:
        f.part(WOOD, f.limb((*pull, 1.2), (hx - 18, hy + 1, 1.2)), shade=0)
        f.part(STEEL, f.poly((hx - 17, hy + 5), (hx - 28, hy + 1), (hx - 17, hy - 3)), shade=1)
    f.part(WOOD, f.limb(*[(*q, 2.4) for q in tips], smooth=False), shade=2)
    legs(f, LEATHER, CREAM[0], 8)
    f.part(SKIN, f.oval(hx, hy, 6, 6), shade=2)
    f.part(coat, f.limb((-28, 72, 9), ((hx - 28) / 2 - 3, (hy + 72) / 2 - 2, 8.5), (hx + 6, hy + 5, 7.5)))
    f.part(LEATHER, f.limb((hx + 7, hy + 11, 3), (hx + 11, hy - 1, 3)) if aim else
           f.limb((hx - 4, hy + 8, 3), (hx + 10, hy + 5, 3)), shade=2)
    f.part(coat, f.poly((-29, 78), (29, 78), (29, 52), (32, 21), (-32, 21), (-29, 52)), shade=8)
    f.trim((-32, 24), (32, 24), (CREAM[0], RED[0]), 3, 7)
    f.part(LEATHER, f.poly((-30, 46), (30, 46), (30, 39), (-30, 39)), shade=4)
    f.part(LEATHER, f.poly((9, 74), (23, 70), (15, 30), (1, 34)), shade=5)  # the quiver
    f.mark(GOLD[0], f.limb((5, 53, 1.5), (20, 49, 1.5)))
    f.part(CREAM, f.poly((-37, 72), (-28, 86), (0, 90), (28, 86), (37, 72), (26, 65), (17, 69), (8, 62), (0, 67),
                         (-9, 62),
                         (-18, 69), (-27, 65)), shade=6, under=3)
    for x in (13, 19, 25):
        f.part(WOOD, f.limb((x, 74, 1), (x + 3, 90, 1)), shade=0)
        f.part(RED, f.poly((x, 84), (x + 1, 94), (x + 6, 93), (x + 5, 84)), shade=2)
    f.part(hair, f.poly((-22, 88), (-24, 104), (-20, 118), (-8, 123), (10, 123), (21, 118), (24, 104), (22, 88),
                        (10, 82),
                        (-10, 82)), shade=7)
    for a, b in (((-12, 114), (-9, 92)), ((0, 117), (0, 92)), ((12, 114), (9, 92))):
        f.stroke(hair[1], a, b, r=1)
    for i, y in enumerate((80, 71, 62, 53)):
        f.part(hair, f.oval(-2 + i % 2 * 3, y, 6.5 - i * 0.5, 6), shade=3)
    f.part(RED, f.limb((-5, 47, 2), (4, 47, 2)), shade=1)
    f.part(hair, f.poly((-4, 46), (4, 46), (2, 36), (-2, 36)), shade=2)
    back = {"windup": ((40, 76), (20, 84)), "strike": ((44, 76), (34, 92)), "cast": ((42, 84), (38, 106)),
            "guard": ((42, 62), (40, 76))}.get(f.pose, ((37, 58), (40, 47)))
    f.part(SKIN, f.oval(*back[1], 6, 6), shade=2)
    (ex, ey), (px, py) = back
    f.part(coat, f.limb((28, 72, 9), (ex, ey, 8.5), (ex + (px - ex) * 0.55, ey + (py - ey) * 0.55, 7.5)))


def curve_bow(x, y, tall):
    """The bow's back, bulging toward the enemy, tip to tip."""
    return [(x + 14 * (i / 8) ** 2 - 1, y + tall * i / 8) for i in range(8, -9, -1)]


def vithia(f):
    """White hair to the waist, long ears, and a ragged dark cloak banded in red."""
    p = stand(f)
    cloak, hair, skin = ("544d52", "3b353b"), ("d9dbdc", "a3a8b2"), ("e6cdb8", "bd9a88")
    blade = dict(p, blade={"idle": -46, "breathe": -45}.get(f.pose, p["blade"]))  # he lets it hang
    if p.get("behind"):
        arm(f, blade, cloak, None, skin, "steel", 7)
    legs(f, ("5d3d2b", "40281c"), None, 5)
    f.part(cloak, f.limb((-22, 72, 7), (-29, 60, 7), (-31, 50, 6)))
    f.part(cloak, f.poly((-20, 82), (20, 82), (27, 56), (34, 14), (28, 20), (24, 7), (16, 18), (9, 5), (2, 17),
                         (-6, 5), (-13, 17),
                         (-21, 7), (-27, 19), (-35, 12), (-27, 56)), shade=8)
    f.trim((-34, 29), (34, 29), (RED[0], CREAM[0]), 3, 8)
    f.part(skin, f.poly((-18, 100), (-32, 109), (-41, 111), (-34, 101), (-18, 92)), shade=2, under=3)
    f.part(skin, f.poly((18, 100), (32, 109), (41, 111), (34, 101), (18, 92)), shade=2, under=3)
    f.part(hair, f.poly((-20, 92), (-23, 106), (-18, 120), (-6, 127), (7, 127), (19, 120), (23, 106), (21, 90),
                        (17, 66), (9, 48),
                        (1, 36), (-7, 48), (-17, 66)), shade=7)
    for a, b in (((-11, 114), (-9, 62)), ((0, 120), (1, 48)), ((11, 112), (9, 64))):
        f.stroke(hair[1], a, b, r=1)
    if not p.get("behind"):
        arm(f, blade, cloak, None, skin, "steel", 7)


def gown(f, color, hem):
    """A long skirt and the cloak over it, to the ground."""
    f.part(LEATHER, f.oval(-9, 3, 8, 4), f.oval(9, 3, 8, 4), shade=2)
    f.part(color, f.poly((-20, 78), (20, 78), (25, 54), (37, 8), (22, 4), (0, 3), (-22, 4), (-37, 8), (-25, 54)),
           shade=8)
    f.trim((-36, 11), (36, 11), hem, 3, 7)
    for a, b in (((-9, 52), (-15, 20)), ((10, 52), (16, 20))):
        f.stroke(color[1], a, b, r=1)


def katelyn(f):
    """Slight and fair, in a grey cloak, with two plaits and a satchel of medicine. She throws from a jar."""
    p = stand(f)
    cloak, dress, hair = ("a39f9f", "7b7777"), ("80559a", "5b3a72"), ("f5dc9a", "cfae68")

    def reach():
        with f.turn(SHOULDER, p["arm"]):
            if f.pose in ("ready", "windup", "strike", "cast"):
                f.part(RED, f.oval(HAND[0] + 1, HAND[1] - 6, 6, 7), shade=3)
                f.part(CREAM, f.limb((HAND[0] - 3, HAND[1] - 13, 2), (HAND[0] + 5, HAND[1] - 13, 2)), shade=1)
            f.part(SKIN, f.oval(*HAND, 5, 5), shade=2)
            f.part(dress, f.limb((SHOULDER[0] - 5, SHOULDER[1], 7), (31, 58, 6.5), (36, 53, 6)))
    if p.get("behind"):
        reach()
    f.part(SKIN, f.oval(-33, 44, 5, 5), shade=2)
    f.part(dress, f.limb((-20, 70, 7), (-28, 59, 6.5), (-32, 51, 6)))
    gown(f, cloak, (CREAM[0], dress[0]))
    f.part(LEATHER, f.limb((17, 76, 1.6), (-20, 42, 1.6)), shade=0)
    f.part(LEATHER, f.poly((-32, 44), (-12, 44), (-10, 25), (-32, 25)), shade=4)
    f.part(CREAM, f.poly((-33, 45), (-11, 45), (-14, 36), (-30, 36)), shade=2)
    for a, b in (((-22, 37), (-22, 43)), ((-22, 39), (-25, 42)), ((-22, 39), (-19, 42))):  # a sprig, sewn on
        f.stroke("3c7a52", a, b, r=0.9)
    f.part(CREAM, f.blob((-21, 77), (-12, 85), (12, 85), (21, 77), (11, 71), (-11, 71)), shade=4, under=2)
    f.part(hair, f.poly((-21, 86), (-25, 102), (-21, 117), (-9, 123), (9, 123), (21, 117), (25, 102), (21, 86),
                        (9, 80), (0, 84), (-9, 80)), shade=7)
    f.stroke(hair[1], (0, 121), (0, 86), r=1)
    for a, b in (((-4, 112), (-15, 96)), ((4, 112), (15, 96))):
        f.stroke(hair[1], a, b, r=1)
    for x in (-19, 19):
        for i, y in enumerate((82, 74, 66)):
            f.part(hair, f.oval(x + i % 2 * 2 - 1, y, 5.5 - i * 0.5, 5.5), shade=2)
        f.part(RED, f.limb((x - 4, 60, 1.8), (x + 4, 60, 1.8)), shade=1)
    if not p.get("behind"):
        reach()


def amelia(f):
    """Red hair loose to the waist, a blue cloak, a green dress and a light blue ribbon. Her hands are empty."""
    p = stand(f)
    cloak, dress, hair = ("7f9db5", "5b7690"), ("3c7a52", "285639"), ("d4532c", "9c3219")

    def reach():
        with f.turn(SHOULDER, p["arm"]):
            f.part(SKIN, f.oval(*HAND, 5, 5), shade=2)
            f.part(dress, f.limb((SHOULDER[0] - 5, SHOULDER[1], 7), (31, 58, 6.5), (36, 53, 6)))
            f.part(CREAM, f.limb((32, 49, 2), (40, 53, 2)), shade=1)
    if p.get("behind"):
        reach()
    f.part(SKIN, f.oval(-33, 44, 5, 5), shade=2)
    f.part(dress, f.limb((-20, 70, 7), (-28, 59, 6.5), (-32, 51, 6)))
    gown(f, cloak, (CREAM[0], RED[0]))
    f.part(hair, f.poly((-20, 90), (-25, 104), (-21, 118), (-9, 124), (9, 124), (21, 118), (25, 104), (24, 88),
                        (28, 72), (24, 56), (16, 46), (8, 50), (0, 42), (-9, 50), (-17, 45), (-25, 57), (-28, 72),
                        (-24, 88)), shade=8)
    for a, b in (((-11, 112), (-15, 60)), ((0, 84), (0, 52)), ((11, 112), (15, 60)), ((-5, 118), (6, 116))):
        f.stroke(hair[1], a, b, r=1)
    ribbon = ("bfe0ef", "8db6cc")
    f.part(ribbon, f.limb((-1, 88, 2), (-5, 72, 1.6)), f.limb((1, 88, 2), (6, 74, 1.6)), shade=1)
    f.part(ribbon, f.poly((0, 91), (-12, 97), (-12, 85)), f.poly((0, 91), (12, 97), (12, 85)), shade=2)
    f.part(ribbon, f.oval(0, 91, 3.5, 3.5), shade=1)
    if not p.get("behind"):
        reach()


def mark(f):
    """Younger than the others and thin, all in patched brown, with black hair in his eyes and a short knife."""
    p = stand(f)
    shirt, hose, hair, skin = ("75664c", "504533"), ("4a423c", "332c28"), ("3b332f", "231d1b"), ("b98560", "8e6144")

    def reach():
        with f.turn(SHOULDER, p["arm"]):
            x, y = HAND
            with f.turn(HAND, p["blade"] - 90 - p["arm"]):
                f.part(STEEL, f.poly((x - 3, y + 6), (x - 3, y + 22), (x + 1, y + 29), (x + 3, y + 22), (x + 3, y + 6)),
                       shade=2)
                f.part(LEATHER, f.limb((x, y - 6, 2), (x, y + 6, 2)), shade=1)
            f.part(skin, f.oval(*HAND, 5, 5), shade=2)
            f.part(shirt, f.limb((SHOULDER[0] - 4, SHOULDER[1] - 2, 6.5), (32, 58, 6), (35, 54, 5.5)))
    if p.get("behind"):
        reach()
    legs(f, hose, None, 6)
    f.part(skin, f.oval(-33, 42, 5, 5), shade=2)
    f.part(shirt, f.limb((-21, 68, 6.5), (-29, 57, 6), (-32, 49, 5.5)))
    f.part(shirt, f.poly((-21, 77), (21, 77), (20, 50), (25, 25), (14, 28), (5, 23), (-6, 28), (-16, 23), (-25, 27),
                         (-20, 50)), shade=7)
    f.part(LEATHER, f.poly((-22, 46), (22, 46), (22, 40), (-22, 40)), shade=2)
    f.part(LEATHER, f.oval(-13, 36, 5, 6), shade=2)
    patch = ("9c6a3e", "70482a")
    f.part(patch, f.poly((5, 66), (15, 67), (15, 56), (6, 55)), shade=1)
    for a, b in (((3, 64), (7, 64)), ((13, 59), (17, 59))):
        f.stroke(CREAM[1], a, b, r=0.7)
    f.part(skin, f.poly((-9, 90), (9, 90), (9, 76), (-9, 76)), shade=3)
    f.part(skin, f.oval(-22, 99, 4, 5), f.oval(22, 99, 4, 5), shade=2)
    f.part(hair, f.poly((-19, 88), (-26, 92), (-24, 103), (-28, 110), (-20, 116), (-17, 124), (-6, 122), (1, 128),
                        (8, 121), (18, 123), (20, 114), (27, 109), (24, 101), (26, 91), (18, 89), (11, 82), (5, 87),
                        (-2, 81), (-8, 87), (-14, 82)), shade=7)
    for a, b in (((-11, 113), (-14, 96)), ((0, 112), (-1, 92)), ((11, 113), (13, 97))):
        f.stroke(hair[1], a, b, r=1)
    if not p.get("behind"):
        reach()


def serpirca(f):
    """The Water Snake, coiled: green scales, a pale belly, and golden eyes. Her head does the striking."""
    f.move = lambda x, y: (x, y)  # she has no knees to bend
    scale, belly, gold = ("7fae74", "527f55"), ("dccf96", "b3a268"), ("f0c64a", "b98a28")
    hx, hy, tilt = {"idle": (0, 112, 0), "breathe": (1, 115, -2), "ready": (4, 110, 4), "windup": (26, 116, -16),
                    "strike": (-50, 84, 16), "follow": (-44, 70, 22), "guard": (4, 78, 6), "cast": (2, 126, -14),
                    "hurt": (26, 92, -20), "fall": (-46, 16, 0)}[f.pose]
    for cx, cy, rx, ry in ((0, 15, 54, 15), (4, 33, 43, 13), (-2, 48, 31, 11)):  # the coils, the widest lowest
        f.part(scale, f.oval(cx, cy, rx, ry), shade=7)
        for i in range(-3, 4):
            x = cx + i * rx * 0.25
            f.mark(belly[0], f.poly((x - 5, cy - ry * 0.35), (x, cy - ry * 0.05), (x + 5, cy - ry * 0.35),
                                    (x, cy - ry * 0.65)))
    f.part(scale, f.limb((50, 12, 6), (62, 9, 4), (72, 14, 2)), shade=2)  # the tip of her tail
    mid = (hx * 0.25 + 9, 48 + (hy - 48) * 0.55)
    f.part(scale, f.limb((2, 46, 14), (*mid, 12), (hx + 2, hy - 2, 11)), shade=6)
    for t in (0.25, 0.5, 0.75):
        x, y = 2 + (mid[0] - 2) * t, 46 + (mid[1] - 46) * t
        f.mark(belly[0], f.poly((x - 6, y), (x, y + 5), (x + 6, y), (x, y - 5)))
    with f.turn((hx, hy), tilt):
        if f.pose in ("ready", "strike", "follow", "cast"):
            f.part(("d9607a", "a53f58"), f.limb((hx - 26, hy - 4, 1.4), (hx - 37, hy - 5, 1.2), smooth=False),
                   f.limb((hx - 37, hy - 5, 1), (hx - 43, hy - 1, 0.8), smooth=False),
                   f.limb((hx - 37, hy - 5, 1), (hx - 43, hy - 9, 0.8), smooth=False), shade=0)
        f.part(scale, f.blob((hx + 17, hy + 1), (hx + 10, hy + 13), (hx - 5, hy + 15), (hx - 20, hy + 7), (hx - 30, hy),
                             (hx - 29, hy - 7), (hx - 14, hy - 11), (hx + 6, hy - 12)), shade=5)
        f.mark(belly[0], f.poly((hx - 34, hy - 4), (hx - 4, hy - 5), (hx + 6, hy - 14), (hx - 34, hy - 14)))
        f.stroke(LINE, (hx - 30, hy - 4), (hx - 14, hy - 5), (hx - 3, hy - 3), r=0.7)
        f.box(hx - 26, hy + 2, 2, 2, LINE)
        slit_eye(f, hx - 9, hy + 5, gold, scale)


def slit_eye(f, x, y, iris, lid):
    """A dragon's eye, looking left: a slit pupil, a glint, and a heavy brow."""
    f.part(iris, f.oval(x, y, 5, 5), shade=2)
    f.box(x - 2, y + 4, 2, 8, LINE)
    f.box(x + 1, y + 3, 2, 2, "fff6d8")
    f.part(lid, f.poly((x - 7, y + 3), (x + 6, y + 8), (x + 7, y + 5), (x - 6, y)), shade=0)


def dressed(f, cloak, sleeve, hem, head, held=None, skin=SKIN):
    """A woman in a long skirt. `head` draws her hair; `held`, whatever is in her right hand, pointing up."""
    p = stand(f)

    def reach():
        with f.turn(SHOULDER, p["arm"]):
            if held:
                with f.turn(HAND, p["blade"] - 90 - p["arm"]):
                    held(*HAND)
            f.part(skin, f.oval(*HAND, 5, 5), shade=2)
            f.part(sleeve, f.limb((SHOULDER[0] - 5, SHOULDER[1], 7), (31, 58, 6.5), (36, 53, 6)))
    if p.get("behind"):
        reach()
    f.part(skin, f.oval(-33, 44, 5, 5), shade=2)
    f.part(sleeve, f.limb((-20, 70, 7), (-28, 59, 6.5), (-32, 51, 6)))
    gown(f, cloak, hem)
    head()
    if not p.get("behind"):
        reach()


def sierra(f):
    """Plum wool, a cream apron tied in a bow, yellow hair pinned up, and her skillet."""
    hair, dress = ("ecc466", "c4913c"), ("8a4a68", "63324a")

    def skillet(x, y):
        f.part(IRON, f.limb((x, y - 6, 2), (x, y + 20, 2)), shade=1)
        f.part(DARK, f.oval(x, y + 31, 13, 13), shade=4)
        f.mark("6d666c", f.oval(x - 1, y + 32, 8, 8))

    def head():
        f.part(CREAM, f.poly((-24, 53), (24, 53), (24, 47), (-24, 47)), shade=2)
        f.part(CREAM, f.limb((-2, 48, 2.5), (-7, 26, 3)), f.limb((2, 48, 2.5), (8, 29, 3)), shade=2)
        f.part(CREAM, f.oval(-8, 52, 7, 5), f.oval(8, 52, 7, 5), shade=2)
        f.part(CREAM, f.blob((-20, 77), (-11, 84), (11, 84), (20, 77), (10, 72), (-10, 72)), shade=4, under=2)
        f.part(hair, f.poly((-20, 90), (-24, 103), (-20, 117), (-9, 123), (9, 123), (20, 117), (24, 103), (20, 90),
                            (9, 85), (-9, 85)), shade=7)
        for x in (-12, 0, 12):
            f.stroke(hair[1], (x, 89), (x * 0.5, 104), r=1)
        f.part(hair, f.oval(0, 116, 12, 10), shade=4)
        f.stroke(hair[1], (-7, 114), (0, 119), (7, 115), r=1)
        f.part(RED, f.limb((-9, 107, 1.8), (9, 107, 1.8)), shade=1)
    dressed(f, dress, dress, (CREAM[0], RED[0]), head, skillet)


def sofia(f):
    """Plain brown and undyed wool, a white kerchief, one dark braid, and a roll of bandage."""
    hair, cloak = ("6b4a36", "472f23"), ("b7a98c", "8d8068")

    def bandage(x, y):
        f.part(CREAM, f.oval(x, y + 7, 7, 6), shade=2)
        f.part(CREAM, f.limb((x + 5, y + 4, 2), (x + 9, y - 8, 2), (x + 6, y - 17, 1.6)), shade=1)

    def head():
        f.part(hair, f.poly((-19, 84), (-22, 100), (22, 100), (19, 84), (8, 80), (-8, 80)), shade=6)
        f.part(CREAM, f.poly((-23, 94), (-24, 107), (-19, 119), (-8, 124), (8, 124), (19, 119), (24, 107), (23, 94),
                             (10, 89), (0, 80), (-10, 89)), shade=7)
        f.trim((-22, 97), (22, 97), (CREAM[0], "7092c4"), 2.2, 6)
        for i, y in enumerate((78, 69, 60, 52)):
            f.part(hair, f.oval(i % 2 * 3 - 1, y, 6 - i * 0.5, 6), shade=3)
        f.part(("7f9db5", "5b7690"), f.limb((-4, 45, 1.8), (4, 45, 1.8)), shade=1)
    dressed(f, cloak, ("8a6a4c", "654a33"), (CREAM[0], "8a6a4c"), head, bandage, ("e0ae86", "bd8762"))


def calypso(f):
    """A plain pale gown, a garland of leaves, and hair the green of lake weed."""
    hair, gown_, leaf = ("7f9a5a", "586f3e"), ("e4dcc4", "b9ae92"), ("4f8a4a", "356234")

    def head():
        f.part(hair, f.poly((-20, 90), (-25, 104), (-20, 118), (-8, 124), (8, 124), (20, 118), (25, 104), (25, 86),
                            (29, 68), (23, 50), (17, 34), (10, 42), (3, 28), (-5, 41), (-13, 31), (-20, 46),
                            (-28, 62), (-25, 84)), shade=8)
        for a, b in (((-11, 104), (-15, 52)), ((1, 104), (2, 42)), ((12, 104), (15, 50))):
            f.stroke(hair[1], a, b, r=1)
        for i in range(7):
            x = -24 + i * 8
            f.part(leaf, f.oval(x, 109 - abs(x) * 0.12, 5.5, 3.5), shade=2)
        for x in (-16, 0, 16):
            f.part(CREAM, f.oval(x, 112, 2.5, 2.5), shade=1)
    dressed(f, gown_, gown_, ("9cc0c4", "4f8a94"), head, skin=("ecd2b4", "c6a482"))


def aguardia(f):
    """Young for an elf: a short green cloak, fair brown hair tied back, long ears, and a plain good sword."""
    p = stand(f)
    cloak, hair, skin = ("5a8a62", "3d6346"), ("c39a62", "936f41"), ("eed3b8", "c8a184")
    if p.get("behind"):
        arm(f, p, ("e4dcc4", "b9ae92"), LEATHER, skin, "steel", 7)
    legs(f, LEATHER, None, 6)
    f.part(skin, f.oval(-34, 43, 5, 5), shade=2)
    f.part(("e4dcc4", "b9ae92"), f.limb((-22, 70, 7), (-30, 59, 6.5), (-33, 51, 6)))
    f.part(cloak, f.poly((-23, 80), (23, 80), (26, 54), (31, 26), (-31, 26), (-26, 54)), shade=8)
    f.trim((-31, 30), (31, 30), (GOLD[0], cloak[1]), 2.8, 7)
    f.stroke(cloak[1], (0, 66), (1, 34), r=1)
    f.part(skin, f.poly((-18, 100), (-30, 108), (-38, 109), (-32, 101), (-18, 93)), shade=2, under=3)
    f.part(skin, f.poly((18, 100), (30, 108), (38, 109), (32, 101), (18, 93)), shade=2, under=3)
    f.part(hair, f.poly((-20, 90), (-23, 105), (-18, 119), (-7, 125), (7, 125), (18, 119), (23, 105), (20, 90),
                        (9, 84), (-9, 84)), shade=7)
    for a, b in (((-12, 115), (-5, 99)), ((0, 119), (0, 100)), ((12, 115), (5, 99))):
        f.stroke(hair[1], a, b, r=1)
    f.part(hair, f.poly((-6, 97), (6, 97), (8, 74), (1, 56), (-6, 74)), shade=3)
    f.part(GOLD, f.limb((-6, 96, 2.2), (6, 96, 2.2)), shade=1)
    if not p.get("behind"):
        arm(f, p, ("e4dcc4", "b9ae92"), LEATHER, skin, "steel", 7)


def devin(f):
    """The General of Men: plate armour, a red cloak banded in green, and short dark hair, all in order."""
    p = stand(f)
    plate, cape, hair = ("a9afba", "7b818e"), RED, ("5a4740", "3b2e29")
    if p.get("behind"):
        arm(f, p, plate, GOLD, LEATHER, "steel", 8)
    legs(f, plate, None, 7)
    f.part(LEATHER, f.oval(-37, 42, 6, 6), shade=2)
    f.part(plate, f.limb((-25, 70, 8), (-33, 58, 7.5), (-36, 50, 7)))
    f.part(cape, f.poly((-25, 80), (25, 80), (29, 50), (35, 14), (-35, 14), (-29, 50)), shade=9)
    f.trim((-35, 19), (35, 19), ("3c7a52", GOLD[0]), 3.6, 8)
    for a, b in (((-10, 66), (-15, 26)), ((11, 66), (16, 26))):
        f.stroke(cape[1], a, b, r=1)
    for x in (-25, 25):
        f.part(plate, f.blob((x - 10, 70), (x - 8, 80), (x + 8, 80), (x + 10, 70), (x, 66)), shade=4, under=2)
        f.stroke(GOLD[0], (x - 8, 70), (x + 8, 70), r=1)
    f.part(SKIN, f.poly((-11, 92), (11, 92), (11, 80), (-11, 80)), shade=4)
    f.part(GOLD, f.limb((-13, 80, 2.4), (13, 80, 2.4)), shade=1)
    f.part(SKIN, f.oval(-23, 101, 4, 5), f.oval(23, 101, 4, 5), shade=2)
    f.part(hair, f.poly((-20, 93), (-23, 105), (-20, 117), (-9, 123), (9, 123), (20, 117), (23, 105), (20, 93),
                        (11, 90), (-11, 90)), shade=7)
    for a, b in (((-9, 117), (-11, 100)), ((1, 118), (1, 97)), ((11, 116), (12, 100))):
        f.stroke(hair[1], a, b, r=1)
    if not p.get("behind"):
        arm(f, p, plate, GOLD, LEATHER, "steel", 8)


def phoenix(f):
    """Amptavæen, on the wing: red and gold, with three long tail feathers."""
    f.move = lambda x, y: (x, y)
    red, gold, ember = ("d4532c", "9c3219"), ("f0b64a", "b97f28"), ("f5dc9a", "dba540")
    x, y, lift = {"idle": (0, 74, 10), "breathe": (0, 78, -14), "ready": (4, 84, 26), "windup": (20, 104, 40),
                  "strike": (-40, 72, -26), "follow": (-34, 60, -34), "guard": (4, 64, -48), "cast": (0, 92, 48),
                  "hurt": (20, 62, -30), "fall": (24, 24, -52)}[f.pose]
    for dx, c in ((-15, gold), (15, gold), (0, red)):
        low = max(3, y - 66)
        f.part(c, f.limb((x, y - 10, 5), (x + dx * 0.8 + 4, (y + low) / 2 - 6, 4.5), (x + dx * 1.5 + 8, low, 3)),
               shade=2)
        f.part(ember, f.oval(x + dx * 1.5 + 8, low + 3, 5, 5), shade=2)
    for side in (-1, 1):
        with f.turn((x + side * 9, y + 6), side * lift):
            tip = x + side * 62
            f.part(gold, f.poly((x + side * 6, y + 12), (x + side * 34, y + 24), (tip, y + 20), (tip - side * 4, y + 8),
                                (tip - side * 11, y + 9), (tip - side * 14, y - 3), (tip - side * 22, y - 1),
                                (tip - side * 27, y - 13), (tip - side * 36, y - 8), (x + side * 8, y - 12)), shade=4)
            f.part(red, f.poly((x + side * 5, y + 13), (x + side * 34, y + 25), (tip - side * 4, y + 21),
                               (x + side * 36, y + 10), (x + side * 9, y - 2)), shade=3)
    f.part(red, f.blob((x - 12, y - 8), (x - 14, y + 8), (x - 7, y + 20), (x + 7, y + 20), (x + 14, y + 8),
                       (x + 12, y - 8), (x, y - 18)), shade=5)
    for dy in (-6, 2, 10):
        f.stroke(gold[0], (x - 6, y + dy + 3), (x, y + dy), (x + 6, y + dy + 3), r=1)
    hx, hy = x - 5, y + 27
    f.part(gold, f.poly((hx - 8, hy + 3), (hx - 19, hy - 2), (hx - 8, hy - 5)), shade=1)
    f.part(red, f.oval(hx, hy, 10, 9), shade=3)
    for dx, up in ((-3, 17), (3, 20), (9, 16)):
        f.part(ember, f.limb((hx + dx * 0.5, hy + 7, 2), (hx + dx * 1.6, hy + up, 1)), shade=1)


def behemoth(f):
    """The golden dragon, as small as he will go: wings folded, a spined back, and a tail as thick as a tree."""
    f.move = lambda x, y: (x, y)
    gold, dark, web = ("e3ad3f", "a87428"), ("b07a2a", "7c5320"), ("c4703a", "8d4a25")
    hx, hy, tilt, wing = {"idle": (-30, 128, 0, 0), "breathe": (-29, 131, 2, 3), "ready": (-26, 134, -4, 10),
                          "windup": (4, 142, -22, 24), "strike": (-70, 92, 22, 16), "follow": (-66, 78, 28, 8),
                          "guard": (-28, 92, 10, -10), "cast": (-20, 148, -16, 30), "hurt": (6, 118, -20, -6),
                          "fall": (-58, 22, 0, -24)}[f.pose]
    low = 0.62 if f.pose == "fall" else 1
    f.part(gold, f.limb((20, 20, 17), (54, 13, 12), (78, 17, 7), (90, 32, 3)), shade=5)
    f.part(dark, f.poly((84, 30), (90, 48), (98, 33), (90, 27)), shade=2)
    for side in (-1, 1):
        with f.turn((side * 20, 74 * low), -side * wing):
            f.part(web, f.poly((side * 14, 84 * low), (side * 44, 122 * low), (side * 58, 92 * low),
                               (side * 50, 70 * low), (side * 42, 78 * low), (side * 34, 52 * low),
                               (side * 20, 62 * low)), shade=5)
            f.part(gold, f.limb((side * 14, 82 * low, 5), (side * 44, 122 * low, 3)),
                   f.limb((side * 44, 122 * low, 3), (side * 57, 93 * low, 1.5)), shade=2)
    for x in (-32, 30):
        f.part(gold, f.blob((x - 15, 4), (x - 15, 26), (x, 36), (x + 15, 26), (x + 15, 4)), shade=5)
        for dx in (-9, 0, 9):
            f.part(BONE, f.poly((x + dx - 4, 5), (x + dx + 4, 5), (x + dx, 0)), shade=1)
    f.part(gold, f.blob((-36, 14), (-38, 50 * low), (-24, 82 * low), (0, 92 * low), (24, 82 * low), (36, 50 * low),
                        (34, 14), (0, 7)), shade=9)
    for y in (24, 40, 56):
        for x in range(-22, 24, 11):
            f.stroke(gold[1], (x - 4, y * low + 3), (x, y * low), (x + 4, y * low + 3), r=0.8)
    nx, ny = (hx - 2) * 0.35 + 3, 84 * low + (hy - 84 * low) * 0.55
    f.part(gold, f.limb((0, 74 * low, 19), (nx, ny, 14), (hx + 3, hy - 3, 11)), shade=6)
    for i in range(6):  # the spines down his back
        t = i / 5
        x, y = nx * (1 - t) ** 2, ny * (1 - t) + 26 * t
        f.part(dark, f.poly((x - 5, y - 4), (x + 5, y - 4), (x + 1, y + 9)), shade=2)
    with f.turn((hx, hy), tilt):
        for dx in (-6, 11):
            f.part(BONE, f.limb((hx + dx, hy + 8, 4), (hx + dx * 1.5 + 5, hy + 20, 2.6),
                                (hx + dx * 1.5 + 13, hy + 27, 1)), shade=1)
        f.part(gold, f.poly((hx + 15, hy + 9), (hx + 4, hy + 14), (hx - 12, hy + 9), (hx - 30, hy + 2),
                            (hx - 31, hy - 7), (hx - 12, hy - 10), (hx + 10, hy - 11), (hx + 18, hy - 2)), shade=4)
        f.stroke(gold[1], (hx - 29, hy - 3), (hx - 10, hy - 4), r=1)
        f.box(hx - 27, hy + 2, 2, 2, LINE)
        slit_eye(f, hx - 6, hy + 4, ("f08a34", "b9541e"), gold)


def penguin(f, x=0, size=1.0):
    """Small, and blue-footed."""
    black, white, blue = ("3d4657", "282f3d"), ("f3efe4", "cfc8b6"), ("5a9fd0", "3a739c")

    def s(a, b):
        return x + a * size, b * size
    f.part(blue, f.oval(*s(-9, 3), 8 * size, 4 * size), f.oval(*s(9, 3), 8 * size, 4 * size), shade=1)
    f.part(black, f.limb((*s(-17, 42), 5 * size), (*s(-24, 22), 3 * size)),
           f.limb((*s(17, 42), 5 * size), (*s(24, 22), 3 * size)), shade=2)
    f.part(black, f.blob(s(-18, 8), s(-21, 30), s(-15, 52), s(-14, 66), s(0, 75), s(14, 66), s(15, 52), s(21, 30),
                         s(18, 8), s(0, 4)), shade=5)
    return black, white, blue, s


def menistra(f):
    """A small penguin, until there is work to do; then a huge white bear of ice."""
    if f.pose in ("idle", "breathe", "cast", "fall"):
        f.move = (lambda x, y: (x * 1.1, y * 0.55)) if f.pose == "fall" else lambda x, y: (x, y)
        *_, s = penguin(f, size=1.06 if f.pose == "breathe" else 1.1)
        f.stroke("5a6579", s(0, 62), s(0, 20), r=1)
        return
    f.move = lambda x, y: (x, y)
    fur, ice = ("f1f1ee", "bccbd8"), ("bfe0ef", "7fb0cc")
    hx, hy, paw = {"ready": (-12, 112, (-46, 62)), "windup": (10, 128, (-30, 120)), "strike": (-48, 92, (-86, 70)),
                   "follow": (-46, 78, (-80, 40)), "guard": (-14, 90, (-44, 96)), "hurt": (16, 102, (-28, 52))}[f.pose]
    for x in (-26, 28):
        f.part(fur, f.blob((x - 16, 2), (x - 15, 30), (x, 40), (x + 15, 30), (x + 16, 2)), shade=6)
        for dx in (-8, 0, 8):
            f.part(DARK, f.poly((x + dx - 3, 4), (x + dx + 3, 4), (x + dx, -1)), shade=0)
    f.part(fur, f.limb((-22, 84, 15), ((paw[0] - 22) / 2 - 2, (paw[1] + 84) / 2, 14), (*paw, 12)), shade=5)
    for d in (-6, 0, 6):
        f.part(DARK, f.limb((paw[0] - 7, paw[1] + d, 2), (paw[0] - 17, paw[1] + d - 4, 0.8)), shade=0)
    f.part(fur, f.blob((-36, 14), (-40, 52), (-30, 92), (hx * 0.3, 106), (32, 92), (42, 52), (38, 14), (0, 8)),
           shade=10)
    f.part(fur, f.limb((30, 86, 15), (46, 64, 13), (44, 42, 11)), shade=5)
    f.part(fur, f.oval(6, 24, 8, 7), shade=3)
    f.part(fur, f.oval(hx - 15, hy + 15, 7, 7), f.oval(hx + 15, hy + 15, 7, 7), shade=2)
    f.part(fur, f.blob((hx - 22, hy - 8), (hx - 20, hy + 10), (hx, hy + 19), (hx + 20, hy + 10), (hx + 22, hy - 8),
                       (hx, hy - 17)), shade=6)
    f.part(fur, f.oval(hx - 22, hy - 5, 10, 8), shade=2)
    f.part(DARK, f.oval(hx - 31, hy - 3, 3.5, 3), shade=0)
    for x, y, tall in ((-20, 88, 20), (-5, 92, 26), (11, 90, 24), (25, 82, 17)):  # ice along the shoulders
        f.part(ice, f.poly((x - 6, y - 7), (x + 6, y - 7), (x + 2, y + tall)), shade=2)


def map_sheet(draw):
    """Someone who isn't a person, walking the map: a row for each way, with three frames."""
    w, h = 32, 48
    out = pygame.Surface((w * 3, h * 4), pygame.SRCALPHA)
    for row, way in enumerate(DIRS):
        for frame in range(3):
            f = Figure(w, h, "idle")
            f.move = lambda x, y, hop=(0, 2, 1)[frame]: (x, y + hop)
            draw(f, way, (0, 1.5, -1.5)[frame])
            out.blit(f.img, (frame * w, row * h))
    return out


def penguin_walking(f, way, sway):
    side = {"left": -1, "right": 1}.get(way, 0)
    black, white, blue, s = penguin(f, sway, 0.4)
    if way == "up":
        return
    shift = side * 5
    f.mark(white[0], f.oval(*s(shift * 1.6, 27), 5.2, 8.5), f.oval(*s(-6 + shift * 1.6, 61), 2.4, 2.6),
           f.oval(*s(6 + shift * 1.6, 61), 2.4, 2.6))
    for ex in ((-6, 6) if not side else (side * 7,)):
        x, y = s(ex, 63)
        f.box(x, y, 1, 2, "1a1a22")
    f.part(GOLD, f.poly(s(side * 8 - 4, 58), s(side * 8 + 4, 58), s(side * 20, 53)), shade=0)


def dragon_walking(f, way, sway):
    gold, web = ("e3ad3f", "a87428"), ("c4703a", "8d4a25")
    side = {"left": -1, "right": 1}.get(way, 0)
    for s in (-1, 1):
        f.part(web, f.poly((s * 4, 23), (s * 13, 34 + sway), (s * 14, 20), (s * 9, 16)), shade=2)
    f.part(gold, f.limb((-side * 4 + 4, 5, 4), (-side * 9 + 6, 4, 3), (-side * 13 + 2, 7, 1)), shade=1)
    for x in (-6, 6):
        f.part(gold, f.oval(x, 4, 4.5, 4), shade=1)
    f.part(gold, f.blob((-8, 5), (-9, 15), (-5, 25), (5, 25), (9, 15), (8, 5)), shade=3)
    if way != "up":
        f.mark("f1dc9c", f.oval(side * 4, 13, 4, 8))
    hx, hy = side * 5 + sway * 0.4, 32
    f.part(gold, f.limb((side * 2, 22, 5), (hx, hy - 2, 4)), shade=2)
    for s in (-1, 1):
        f.part(BONE, f.limb((hx + s * 4, hy + 4, 1.5), (hx + s * 7, hy + 11, 0.6)), shade=0)
    f.part(gold, f.oval(hx, hy, 7, 6), shade=2)
    if way != "up":
        f.part(gold, f.oval(hx + side * 6, hy - 3, 5, 3.5), shade=1)
        for ex in ((-4, 3) if not side else (side * 2,)):
            f.box(hx + ex, hy + 3, 2, 2, "7c2a12")


def sheet(draw, **kwargs):
    out = pygame.Surface((W * len(BATTLER_POSES), H), pygame.SRCALPHA)
    for i, pose in enumerate(BATTLER_POSES):
        f = Figure(W, H, pose)
        draw(f, **kwargs)
        out.blit(f.img, (i * W, 0))
    return out


def added(draw, clothes=({},), **held):
    """Only what the weapon or shield adds. Two sets of clothes find the pixels that match one of them by chance."""
    pairs = [(sheet(draw, **c), sheet(draw, **c, **held)) for c in clothes]
    out = pygame.Surface(pairs[0][0].get_size(), pygame.SRCALPHA)
    for y in range(out.get_height()):
        for x in range(out.get_width()):
            for bare, full in pairs:
                if full.get_at((x, y)) != bare.get_at((x, y)):
                    out.set_at((x, y), full.get_at((x, y)))
    return out


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    both = {}, {"armour": True}
    sheets = {"jason": sheet(jason), "jason_armour": sheet(jason, armour=True), "eric": sheet(eric),
              "collin": sheet(collin), "vithia": sheet(vithia), "katelyn": sheet(katelyn), "mark": sheet(mark),
              "amelia": sheet(amelia), "serpent": sheet(serpirca), "sierra": sheet(sierra), "sofia": sheet(sofia),
              "calypso": sheet(calypso), "aguardia": sheet(aguardia), "devin": sheet(devin),
              "phoenix": sheet(phoenix), "behemoth": sheet(behemoth), "menistra": sheet(menistra),
              "shield": added(jason, both, shield=True),
              **{f"jason_{kind}": added(jason, both, weapon=kind) for kind in SWORDS},
              **{f"eric_{kind}": added(eric, weapon=kind) for kind in TRIDENTS}}
    for name, img in sheets.items():
        pygame.image.save(img, str(OUT / f"{name}.png"))
    for name, draw in (("menistra", penguin_walking), ("behemoth", dragon_walking)):
        pygame.image.save(map_sheet(draw), str(ROOT / "assets" / "sprites" / f"{name}.png"))
