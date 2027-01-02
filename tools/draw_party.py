"""Draw the party's battle sprites into assets/battlers/: the walking cast, seen from behind and larger.

    .venv\\Scripts\\python tools/draw_party.py

Each PNG holds the poses in art.BATTLER_POSES side by side. Jason's swords, Eric's trident and the
Shield of Faith are sheets of their own, holding only what shows of them, to lay over the wearer's.
The enemy stands to the left and beyond, so leaning left is leaning in.
"""

import pygame
from draw_enemies import CREAM, GOLD, LEATHER, RED, ROOT, SKIN, STEEL, WOOD, Figure

from game.engine.art import BATTLER_POSES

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
    if kind == "trident":
        f.part(GOLD, f.limb((x, y - 44, 1.8), (x, y + 46, 1.8)), shade=1)
        f.part(GOLD, f.poly((x - 11, y + 62), (x - 8, y + 46), (x, y + 42), (x + 8, y + 46), (x + 11, y + 62),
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
              "collin": sheet(collin), "vithia": sheet(vithia), "shield": added(jason, both, shield=True),
              **{f"jason_{kind}": added(jason, both, weapon=kind) for kind in SWORDS},
              **{f"eric_{kind}": added(eric, weapon=kind) for kind in ("steel", "trident")}}
    for name, img in sheets.items():
        pygame.image.save(img, str(OUT / f"{name}.png"))
