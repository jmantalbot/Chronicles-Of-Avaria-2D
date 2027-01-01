"""Draw the battle enemies into assets/enemies/, in the Nordic folk style of the walking cast.

    .venv\\Scripts\\python tools/draw_enemies.py            all of them
    .venv\\Scripts\\python tools/draw_enemies.py wolf bear  only these

They should look like carved and painted wooden figures: flat shapes, one darker facet
on the side away from the light, a warm brown outline, and a little embroidery.
Each PNG holds the poses in art.ENEMY_POSES side by side, facing right.

Shapes are given in (x, height): x from the middle of the frame, height above the ground.
"""
from contextlib import contextmanager
import math
import os
from pathlib import Path
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from game.engine.art import ENEMY_POSES  # noqa: E402

OUT = ROOT / "assets" / "enemies"
LINE = "3a2016"
SKIN, CREAM, RED, GOLD = ("f0c49c", "d49a72"), ("efe3c8", "cbb48e"), ("b5402f", "83291f"), ("dba540", "a87428")
LEATHER, STEEL, IRON = ("8d5a34", "643c23"), ("d9dbdc", "a3a8b2"), ("8a8d98", "62646f")
WOOD, BONE, DARK = ("a9794a", "7c5330"), ("f1e6c6", "cdb98c"), ("544d52", "3b353b")

# Two-legged: how far the head leans (+ is toward the party), how far the knees bend, and how many
# degrees the weapon arm swings back over the shoulder (- is down, toward the party).
STANCE = {"idle": (0, 0, 0), "breathe": (-1, 1, 3), "windup": (-10, 4, 48), "strike": (14, 4, -58),
          "hurt": (-13, 5, 18)}
# Four-legged: how far the hips and the shoulders move, and how many degrees the head and forelegs lift.
PROWL = {"idle": ((0, 0), (0, 0), 0, 0), "breathe": ((0, 0), (0, -1), -2, 0), "windup": ((-8, -2), (-11, -8), -6, 0),
         "strike": ((9, 3), (20, 12), 6, 52), "hurt": ((-7, -2), (-11, 4), 24, 8)}


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def curve(pts, closed=False, steps=7):
    """A smooth line through the points (Catmull-Rom); extra numbers, such as a radius, are smoothed too."""
    ring = [pts[-1], *pts, pts[0], pts[1]] if closed else [pts[0], *pts, pts[-1]]
    out = []
    for a, b, c, d in zip(ring, ring[1:], ring[2:], ring[3:], strict=False):
        for i in range(steps):
            t = i / steps
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t ** 2
                                    + (3 * q - p - 3 * r + s) * t ** 3)
                             for p, q, r, s in zip(a, b, c, d, strict=True)))
    return out if closed else [*out, tuple(pts[-1])]


class Figure:
    def __init__(self, w, h, pose):
        self.w, self.h, self.pose = w, h, pose
        self.size = 1  # how much larger than its numbers the figure is drawn
        self.img = pygame.Surface((w, h), pygame.SRCALPHA)
        self.tmp = pygame.Surface((w, h), pygame.SRCALPHA)
        self.turns = []  # (pivot, degrees), the innermost last
        self.last = pygame.Mask((w, h))
        self.move = lambda x, y: (x, y)

    # Posing
    def stand(self, tall=92):
        """Two-legged: lean and bend at the knees. Returns the weapon arm's swing."""
        lean, drop, arm = STANCE[self.pose]

        def move(x, y):
            up = max(0.0, y / tall)
            return x + lean * up ** 1.3, y - drop * min(1.0, up * 2)
        self.move = move
        return arm

    def prowl(self, hips, shoulders, tall):
        """Four-legged: the body follows its hips and shoulders, and the feet stay. Returns head and foreleg turns."""
        (hx, hy), (sx, sy), head, fore = PROWL[self.pose]

        def move(x, y):
            t = max(0.0, min(1.0, (x - hips) / (shoulders - hips)))
            up = max(0.0, min(1.0, y / tall))
            return x + (hx + (sx - hx) * t) * up, y + (hy + (sy - hy) * t) * up
        self.move = move
        return head, fore

    @contextmanager
    def turn(self, pivot, degrees):
        if not degrees:  # a planted leg keeps its foot on the ground
            yield
            return
        self.turns.append((pivot, math.radians(degrees)))
        yield
        self.turns.pop()

    def at(self, x, y):
        for (px, py), a in reversed(self.turns):
            dx, dy = x - px, y - py
            x, y = px + dx * math.cos(a) - dy * math.sin(a), py + dx * math.sin(a) + dy * math.cos(a)
        if self.turns:  # what turns moves as one piece with its pivot
            px, py = self.turns[0][0]
            mx, my = self.move(px, py)
            x, y = x + mx - px, y + my - py
        else:
            x, y = self.move(x, y)
        return self.w / 2 + x * self.size, self.h - 2 - y * self.size

    # Shapes, as masks
    def _mask(self, draw):
        self.tmp.fill((0, 0, 0, 0))
        draw(self.tmp)
        return pygame.mask.from_surface(self.tmp)

    def poly(self, *pts):
        return self._mask(lambda s: pygame.draw.polygon(s, "white", [self.at(*p) for p in pts]))

    def blob(self, *pts):
        return self.poly(*curve(pts, closed=True))

    def limb(self, *pts, smooth=True):
        """A tapered stroke through (x, y, radius) points."""
        pts = [(x, y, r * self.size) for x, y, r in (curve(pts) if smooth and len(pts) > 2 else pts)]

        def draw(s):
            for (x0, y0, r0), (x1, y1, r1) in zip(pts, pts[1:], strict=False):
                (x0, y0), (x1, y1) = self.at(x0, y0), self.at(x1, y1)
                if max(r0, r1) < 1:  # too thin for a circle
                    pygame.draw.line(s, "white", (x0, y0), (x1, y1))
                    continue
                n = max(1, int(math.hypot(x1 - x0, y1 - y0) * 2))
                for i in range(n + 1):
                    t = i / n
                    pygame.draw.circle(s, "white", (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t), r0 + (r1 - r0) * t)
        return self._mask(draw)

    def oval(self, x, y, rx, ry):
        return self.poly(*[(x + rx * math.cos(i * math.pi / 16), y + ry * math.sin(i * math.pi / 16))
                           for i in range(32)])

    # Painting
    def _paint(self, mask, color):
        self.img.blit(mask.to_surface(setcolor=rgb(color), unsetcolor=(0, 0, 0, 0)), (0, 0))

    def _shifted(self, mask, dx, dy):
        out = pygame.Mask((self.w, self.h))
        out.draw(mask, (dx, dy))
        return out

    def part(self, colors, *masks, shade=4, under=1, line=LINE):
        """One painted piece: outlined, with its darker facet along the right and bottom edges."""
        whole = pygame.Mask((self.w, self.h))
        for m in masks:
            whole.draw(m, (0, 0))
        if line:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                self._paint(self._shifted(whole, dx, dy), line)
        self._paint(whole, colors[0])
        facet = whole.copy()
        facet.erase(self._shifted(whole, -shade, -under), (0, 0))
        self._paint(facet, colors[1])
        self.last = whole

    def mark(self, color, *masks):
        """Paint on the last piece, staying inside its edges."""
        for m in masks:
            self._paint(self.last.overlap_mask(m, (0, 0)), color)

    def stroke(self, color, *pts, r=0.8):
        self.mark(color, self.limb(*[(*p, r) for p in pts], smooth=False))

    def trim(self, a, b, colors, wide=3.0, step=5):
        """An embroidered band across the last piece: a strip with a row of diamonds."""
        (x0, y0), (x1, y1) = a, b
        n = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / n, (y1 - y0) / n
        self.mark(colors[0], self.limb((*a, wide), (*b, wide)))
        for i in range(int(n // step) + 1):
            x, y = x0 + ux * i * step, y0 + uy * i * step
            self.mark(colors[1], self.poly((x - ux * 2, y - uy * 2), (x - uy * 2, y + ux * 2), (x + ux * 2, y + uy * 2),
                                           (x + uy * 2, y - ux * 2)))

    def box(self, x, y, w, h, color):
        """Square pixels that never turn or blur: eyes, buckles, teeth. (x, y) is the upper left."""
        px, py = self.at(x, y)
        self.img.fill(rgb(color), (round(px), round(py), round(w * self.size), round(h * self.size)))


# ------------------------------------------------------------------ people
def boots(f, back, front, colors=LEATHER, wrap=CREAM, tall=20, wide=6):
    """Two stout legs bound with thongs; `back` and `front` are where the feet stand."""
    for x in (back, front):
        f.part(colors, f.poly((x - wide, tall), (x + wide, tall), (x + wide, 7), (x + wide + 5, 5), (x + wide + 6, 0),
                              (x - wide, 0)))
        if wrap:
            for y in range(9, tall, 5):
                f.mark(wrap[0], f.poly((x - wide, y + 2), (x + wide, y + 2), (x + wide, y), (x - wide, y)))
        f.mark(colors[1], f.poly((x - wide, 2), (x + wide + 7, 2), (x + wide + 7, -1), (x - wide, -1)))


def face(f, x, y, eye="2a1510", skin=SKIN, blush="dc7a5c", brow=None, wide=13):
    """A square, carved face turned a little to the right; (x, y) is its middle."""
    f.part(skin, f.poly((x - wide, y + 13), (x + wide, y + 13), (x + wide, y), (x + wide + 3, y - 3),
                        (x + wide + 3, y - 5),
                        (x + wide, y - 6), (x + wide - 2, y - 13), (x - wide + 3, y - 13), (x - wide, y - 8)), shade=4)
    for ex in (x - 2, x + 8):
        f.box(ex, y + 3, 3, 5, "2a1510")
        f.box(ex, y + 1, 2, 2, eye)
        if brow:
            f.box(ex - 2, y + 6, 6, 2, brow)
    if blush:
        f.box(x - 7, y - 3, 4, 2, blush)
        f.box(x + 10, y - 3, 3, 2, blush)


def hand(f, x, y, colors=SKIN, r=5):
    f.part(colors, f.oval(x, y, r, r), shade=2)


def pirate(f):
    """A raider off the longboats: fur hat, red scarf, a cutlass, and rope for captives."""
    arm = f.stand()
    coat = ("4a6585", "32475f")
    f.part(RED, f.poly((-10, 62), (-26, 64), (-42, 55), (-36, 53), (-45, 46), (-26, 52), (-10, 54)), shade=3)
    f.part(coat, f.limb((-16, 54, 7), (-23, 44, 6.5), (-25, 35, 6)))
    f.part(CREAM, f.limb((-29, 32, 3), (-20, 33, 3)), shade=3)
    f.part(("c9a566", "96743f"), f.oval(-27, 18, 9, 11), shade=3)
    f.part((LINE, LINE), f.oval(-27, 18, 4, 6), line=None)
    f._paint(f.oval(-27, 18, 4, 6), LINE)
    hand(f, -25, 28, LEATHER)
    boots(f, -10, 10)
    f.part(coat, f.poly((-18, 60), (15, 60), (18, 42), (22, 18), (4, 16), (1, 24), (-3, 16), (-23, 18), (-20, 42)))
    f.trim((-24, 20), (23, 20), (CREAM[0], RED[0]), 2.6)
    f.part(LEATHER, f.poly((-20, 41), (19, 41), (19, 35), (-21, 35)))
    f.part(GOLD, f.poly((0, 42), (8, 42), (8, 34), (0, 34)), shade=2)
    face(f, 2, 69, brow="4a3026")
    f.mark("b98a6a", f.poly((-11, 62), (16, 62), (16, 50), (-11, 50)))
    f.box(4, 60, 8, 2, LINE)
    f.part(RED, f.poly((-16, 59), (17, 59), (19, 52), (12, 49), (-12, 49), (-18, 52)), under=2)
    f.part(("7a5436", "573823"), f.blob((-15, 78), (-14, 90), (0, 96), (14, 92), (18, 80), (2, 76)), under=0)
    f.part(CREAM, f.poly((-17, 83), (19, 83), (20, 75), (-18, 75)))
    for x in range(-14, 18, 6):
        f.stroke(CREAM[1], (x, 83), (x - 1, 78))
    f.part(("7a5436", "573823"), f.poly((-17, 76), (-9, 76), (-9, 62), (-13, 58), (-17, 63)), shade=3)
    with f.turn((14, 54), arm):
        f.part(STEEL, f.poly((30, 47), (36, 62), (41, 78), (41, 92), (48, 84), (49, 70), (44, 56), (37, 45)), shade=3)
        f.part(coat, f.limb((13, 53, 7), (22, 46, 6.5), (28, 44, 6)))
        f.part(CREAM, f.limb((27, 48, 3), (30, 40, 3)), shade=2)
        f.part(GOLD, f.limb((28, 50, 2), (42, 43, 2)), shade=2)
        hand(f, 34, 43, LEATHER)


def brute(f):
    """A wall of a man under a bear's pelt, with an axe and a chain."""
    arm = f.stand()
    pelt, quilt = ("7a5436", "573823"), ("b9a27a", "8f7a56")
    for i in range(5):
        f.part(IRON, f.oval(-39 + i % 2, 8 + i * 6, 3, 4), shade=2)
    f.part(quilt, f.limb((-25, 54, 11), (-34, 42, 9), (-37, 34, 7)))
    hand(f, -38, 32, r=6)
    boots(f, -16, 14, tall=20, wide=9)
    f.part(quilt, f.blob((-27, 58), (0, 64), (26, 58), (31, 38), (26, 17), (0, 15), (-28, 17), (-32, 38)), shade=6)
    for x in range(-40, 50, 11):
        f.stroke(quilt[1], (x, 10), (x + 30, 66), r=0.5)
        f.stroke(quilt[1], (x + 30, 10), (x, 66), r=0.5)
    f.trim((-34, 20), (34, 20), (RED[0], GOLD[0]), 3, 6)
    f.part(LEATHER, f.poly((-32, 39), (31, 39), (31, 31), (-32, 31)))
    f.part(GOLD, f.poly((-3, 41), (9, 41), (9, 29), (-3, 29)), shade=3)
    f.mark(LEATHER[1], f.poly((1, 37), (6, 37), (6, 33), (1, 33)))
    f.part(pelt, f.poly((-28, 66), (28, 66), (34, 52), (28, 46), (24, 51), (19, 45), (13, 51), (-10, 51), (-16, 45),
                        (-21, 51),
                        (-27, 43), (-33, 49), (-36, 54)), shade=6)
    face(f, 3, 70, brow="a04a24", wide=14)
    f.part(("d06a30", "98431d"), f.poly((-12, 66), (-6, 62), (16, 62), (19, 66), (19, 54), (14, 46), (4, 36), (-6, 46),
                                        (-12, 55)))
    f.box(3, 60, 9, 2, LINE)
    for x in (-3, 5):
        f.stroke("98431d", (x, 56), (x + 1, 46))
    f.part(GOLD, f.poly((0, 43), (8, 43), (7, 38), (1, 38)), shade=2)
    f.part(pelt, f.oval(-15, 96, 5, 5), f.oval(13, 97, 5, 5))
    f.part(pelt, f.blob((-20, 62), (-20, 84), (-10, 96), (8, 97), (20, 90), (24, 80), (8, 79), (-10, 78), (-13, 62)),
           under=0)
    f.part(("a87a50", "7a5436"), f.poly((6, 90), (22, 90), (29, 84), (29, 79), (8, 79)), shade=3)
    f.box(28, 87, 4, 4, "2a1510")
    f.box(8, 92, 3, 3, "2a1510")
    for x in (12, 18, 24):
        f.box(x, 79, 2, 4, BONE[0])
    with f.turn((24, 56), arm):
        f.part(WOOD, f.limb((34, 20, 2.5), (43, 92, 2.5)), shade=2)
        f.part(STEEL, f.poly((40, 92), (46, 91), (58, 98), (63, 82), (57, 66), (45, 76), (39, 77)), shade=5)
        f.stroke(IRON[1], (47, 88), (55, 92))
        f.stroke(IRON[1], (47, 82), (57, 82))
        f.stroke(IRON[1], (46, 79), (54, 72))
        f.part(quilt, f.limb((24, 54, 11), (33, 44, 9), (36, 41, 7.5)))
        f.part(LEATHER, f.limb((31, 48, 3.5), (38, 37, 3.5)), shade=3)
        hand(f, 39, 42, r=6)


def captain(f):
    """Leader of the raid on Sealenski: bareheaded, iron grey, in a long dark red coat."""
    arm = f.stand(100)
    coat, hair, fur = ("93302a", "661d1c"), ("9a9a9e", "6d6c75"), ("5b4a44", "3f322f")
    f.part(coat, f.limb((-19, 60, 8.5), (-27, 48, 7.5), (-29, 38, 7)))
    f.part(GOLD, f.limb((-34, 35, 2), (-24, 36, 2)), shade=2)
    hand(f, -29, 30)
    boots(f, -11, 12, ("5d3d2b", "40281c"), None, 24, 7)
    f.part(DARK, f.poly((-16, 64), (16, 64), (16, 26), (-14, 26)))
    f.part(coat, f.poly((-21, 66), (-2, 66), (-3, 42), (-7, 12), (-30, 12), (-24, 40)))
    f.trim((-33, 15), (-4, 15), (GOLD[0], RED[1]), 2.6)
    f.part(coat, f.poly((12, 66), (21, 66), (23, 42), (30, 12), (12, 12), (11, 42)))
    f.trim((10, 15), (33, 15), (GOLD[0], RED[1]), 2.6)
    for y in (53, 46):
        f.part(BONE, f.limb((-4, y, 1.6), (10, y, 1.6)), shade=2)
    f.part(LEATHER, f.poly((-24, 41), (23, 41), (24, 34), (-25, 34)))
    f.part(GOLD, f.poly((0, 43), (10, 43), (10, 32), (0, 32)), shade=3)
    face(f, 3, 80, brow="5a5960", blush=None, wide=14)
    f.part(fur, f.poly((-25, 69), (-15, 73), (18, 73), (26, 68), (27, 60), (21, 56), (17, 60), (-12, 60), (-17, 55),
                       (-22, 60), (-27, 59)))
    f.part(hair, f.poly((-12, 78), (-7, 74), (0, 75), (16, 75), (20, 77), (20, 66), (14, 56), (6, 52), (-3, 56),
                        (-11, 65)))
    f.box(3, 72, 9, 2, LINE)
    f.stroke(hair[1], (2, 66), (3, 57))
    f.stroke(hair[1], (9, 66), (8, 57))
    f.part(hair, f.poly((-13, 76), (-9, 76), (-8, 88), (18, 90), (18, 96), (12, 100), (-7, 100), (-15, 94), (-16, 82)),
           under=0)
    f.stroke(SKIN[1], (14, 86), (16, 76), r=0.6)
    with f.turn((18, 60), arm):
        f.part(STEEL, f.poly((35, 53), (43, 68), (49, 84), (50, 101), (59, 92), (61, 76), (54, 60), (45, 50)), shade=4)
        f.part(coat, f.limb((17, 59, 8.5), (27, 51, 7.5), (32, 49, 7)))
        f.part(GOLD, f.limb((31, 54, 2), (35, 44, 2)), shade=2)
        f.part(GOLD, f.limb((33, 57, 2.4), (49, 47, 2.4)), shade=2)
        hand(f, 39, 48)


def pirate_king(f):
    """Soraeen: long black hair, a crimson coat heavy with gold, and the pale green sword."""
    arm = f.stand(104)
    coat, hair = ("7c1f2b", "54131f"), ("42343a", "291f26")
    f.part(("4a4046", "322a30"), f.poly((-18, 70), (4, 70), (6, 8), (-4, 13), (-12, 5), (-21, 12), (-30, 4), (-40, 9),
                                        (-28, 44)))
    f.part(coat, f.limb((-20, 62, 9), (-29, 50, 8), (-29, 40, 7)))
    f.part(GOLD, f.limb((-35, 38, 2.4), (-24, 38, 2.4)), shade=2)
    hand(f, -28, 33)
    boots(f, -11, 13, ("5d3d2b", "40281c"), None, 26, 7)
    f.part(GOLD, f.poly((-19, 26), (-3, 26), (-3, 22), (-19, 22)), f.poly((5, 26), (21, 26), (21, 22), (5, 22)))
    f.part(CREAM, f.poly((-14, 68), (16, 68), (14, 44), (-12, 44)))
    f.part(coat, f.poly((-23, 70), (-5, 70), (-1, 44), (-5, 18), (-28, 16), (-25, 42)))
    f.trim((-4, 68), (0, 44), (GOLD[0], coat[1]), 2)
    f.trim((-30, 20), (-2, 21), (GOLD[0], coat[1]), 2.8)
    f.part(coat, f.poly((13, 70), (23, 70), (25, 42), (29, 16), (8, 18), (8, 44)))
    f.trim((12, 68), (8, 44), (GOLD[0], coat[1]), 2)
    f.trim((6, 21), (31, 20), (GOLD[0], coat[1]), 2.8)
    f.part(("c5632f", "913f1c"), f.poly((-25, 47), (25, 47), (26, 37), (-25, 37)), under=3)
    f.part(("c5632f", "913f1c"), f.poly((-14, 40), (-4, 40), (-5, 18), (-10, 22), (-15, 17)), shade=3)
    f.part(hair, f.poly((-16, 98), (-22, 84), (-25, 66), (-21, 58), (-16, 62), (-12, 56), (-6, 64), (0, 94)))
    face(f, 3, 84, eye="7fbf78", brow="291f26", blush=None, wide=14)
    f.part(hair, f.poly((-9, 82), (-5, 77), (17, 78), (20, 80), (19, 70), (11, 62), (3, 66), (-7, 71)))
    f.box(2, 76, 9, 2, "f1e6c6")
    f.part(hair, f.poly((-12, 72), (-10, 92), (-2, 96), (8, 93), (19, 97), (17, 103), (4, 107), (-12, 104), (-20, 94),
                        (-21, 76),
                        (-17, 66)), under=0)
    f.stroke("6a5660", (-14, 94), (-16, 78))
    f.part(GOLD, f.oval(-9, 76, 2.5, 3), shade=2)
    with f.turn((20, 62), arm):
        f.part(("bdf0b0", "7cc487"), f.poly((36, 55), (43, 72), (49, 88), (52, 108), (61, 96), (61, 80), (54, 64),
                                            (45, 52)), shade=4)
        f.stroke("effce4", (42, 62), (52, 88), (53, 100))
        f.part(coat, f.limb((19, 61, 9), (28, 53, 8), (33, 51, 7)))
        f.part(GOLD, f.limb((32, 57, 2.4), (36, 46, 2.4)), shade=2)
        f.part(GOLD, f.limb((34, 60, 2.6), (50, 49, 2.6)), shade=2)
        hand(f, 40, 50)


def daniel(f):
    """The blacksmith, as in his walking sheet: cropped hair, a great beard, a leather apron."""
    arm = f.stand(100)
    shirt, hair, apron = ("a19c9a", "77716f"), ("c2a878", "94794f"), ("8d5a34", "643c23")
    f.part(shirt, f.limb((-22, 62, 9), (-28, 52, 8.5)))
    f.part(SKIN, f.limb((-30, 48, 7), (-31, 34, 6)), shade=3)
    f.part(CREAM, f.limb((-36, 47, 2.4), (-23, 47, 2.4)), shade=2)
    boots(f, -12, 12, wrap=None, tall=22, wide=9)
    for x in (-12, 12):
        f.part(GOLD, f.limb((x - 8, 19, 1.5), (x + 8, 19, 1.5)), shade=2)
    f.part(shirt, f.poly((-23, 70), (22, 70), (25, 40), (22, 20), (-23, 20), (-26, 40)), shade=6)
    f.part(apron, f.poly((-14, 60), (16, 60), (20, 42), (23, 12), (-21, 12), (-18, 42)), shade=6)
    f.trim((-23, 19), (24, 19), (GOLD[0], apron[1]), 2.6)
    f.part(("643c23", "4a2a18"), f.poly((-23, 42), (23, 42), (23, 36), (-23, 36)))
    face(f, 3, 80, brow="94794f", wide=15)
    f.part(hair, f.poly((-13, 80), (-7, 74), (16, 74), (21, 77), (22, 60), (14, 48), (-5, 48), (-13, 60)), shade=5)
    f.box(2, 71, 10, 2, LINE)
    for x in (-5, 12):
        f.part(RED, f.poly((x - 4, 53), (x + 4, 53), (x + 4, 48), (x - 4, 48)), shade=2)
        f.part(hair, f.poly((x - 4, 47), (x + 4, 47), (x + 3, 40), (x - 3, 40)), shade=3)
    f.part(hair, f.poly((-14, 76), (-10, 76), (-9, 90), (20, 90), (20, 98), (16, 101), (-13, 101), (-17, 96),
                        (-17, 80)), under=0)
    with f.turn((21, 62), arm):
        f.part(STEEL, f.poly((38, 54), (50, 88), (56, 97), (57, 86), (45, 51)), shade=3)
        f.part(shirt, f.limb((21, 62, 9), (28, 54, 8.5)))
        f.part(SKIN, f.limb((31, 51, 7), (37, 47, 6)), shade=3)
        f.part(CREAM, f.limb((27, 57, 2.4), (33, 46, 2.4)), shade=2)
        f.part(GOLD, f.limb((33, 58, 2), (49, 51, 2)), shade=2)
        hand(f, 39, 47, r=6)


def vithia(f):
    """The elf, as in his walking sheet, with the stick he teaches with."""
    arm = f.stand(104)
    cloak, hair, skin = DARK, ("d9dbdc", "a3a8b2"), ("e6cdb8", "bd9a88")
    f.part(hair, f.poly((-14, 100), (-20, 84), (-22, 50), (-16, 42), (-4, 46), (4, 96)))
    f.part(cloak, f.limb((-17, 66, 7), (-23, 54, 6), (-20, 44, 6)))
    boots(f, -8, 9, ("5d3d2b", "40281c"), None, 22, 5)
    f.part(("4f5f55", "38463e"), f.poly((-14, 72), (13, 72), (15, 18), (-15, 18)))
    f.trim((-16, 21), (16, 21), (RED[0], CREAM[0]), 2.6)
    f.part(LEATHER, f.poly((-16, 48), (16, 48), (16, 43), (-16, 43)))
    f.part(GOLD, f.poly((0, 50), (7, 50), (7, 41), (0, 41)), shade=2)
    f.part(cloak, f.poly((-18, 74), (-2, 74), (-6, 48), (-7, 20), (-12, 9), (-16, 18), (-22, 6), (-26, 16), (-33, 7),
                         (-28, 40)))
    f.trim((-34, 24), (-5, 24), (RED[0], CREAM[0]), 2.2)
    f.part(cloak, f.poly((9, 74), (17, 74), (19, 48), (25, 10), (20, 17), (16, 8), (13, 18), (11, 46)))
    f.part(cloak, f.poly((-18, 75), (16, 75), (18, 67), (4, 63), (-19, 67)), under=2)
    f.part(skin, f.poly((-8, 92), (-22, 99), (-30, 101), (-24, 91), (-9, 84)), shade=2, under=3)
    face(f, 3, 87, eye="f0a028", skin=skin, brow="a3a8b2", blush=None, wide=12)
    f.stroke(skin[1], (-3, 82), (0, 77))
    f.stroke(skin[1], (12, 82), (11, 77))
    f.box(4, 79, 6, 2, LINE)
    f.part(hair, f.poly((-12, 56), (-8, 82), (-7, 92), (2, 99), (14, 94), (16, 99), (10, 105), (-4, 107), (-14, 102),
                        (-17, 90), (-18, 58)),
           under=0)
    f.stroke(hair[1], (-11, 98), (-13, 64))
    with f.turn((14, 66), arm):
        f.part(WOOD, f.limb((29, 30, 2), (38, 60, 2.2), (50, 104, 2)), shade=2)
        f.part(cloak, f.limb((14, 65, 7), (24, 56, 6), (29, 54, 6)))
        f.trim((29, 60), (33, 49), (RED[0], CREAM[0]), 1.6)
        hand(f, 36, 53, skin)


def aicra(f):
    """Crusada Aicra, a Warrior of Blood: nothing under the hood but two eyes."""
    arm = f.stand(94)
    cloak, scythe = ("9c2430", "6a1422"), ("c9c2c6", "8f868e")
    hem = [(24, 10), (17, 16), (12, 3), (4, 13), (-3, 1), (-10, 12), (-18, 2), (-23, 13), (-33, 4), (-35, 14), (-44, 9)]
    f.part(("6a1422", "470b17"), f.poly((-12, 66), (-30, 54), (-50, 22), (-38, 28), (-36, 16), (-10, 30)))
    f.part(cloak, f.poly((-16, 68), (14, 68), (22, 44), *hem, (-30, 40)), shade=7)
    for a, b in (((-10, 50), (-19, 12)), ((0, 46), (-3, 10)), ((9, 46), (12, 14))):
        f.stroke(cloak[1], a, b, r=1)
    f.trim((-44, 20), (26, 22), ("2a1510", GOLD[0]), 2.4, 6)
    f.part(cloak, f.blob((-19, 62), (-20, 80), (-8, 94), (8, 94), (20, 82), (22, 66), (4, 58)), shade=5)
    f.part(("1d0c12", "1d0c12"), f.blob((-7, 66), (-8, 78), (0, 86), (11, 86), (17, 76), (16, 66), (5, 62)))
    for x in (0, 9):
        f.box(x, 78, 4, 3, "f05a3c")
        f.box(x + 1, 77, 2, 1, "ffd08a")
    f.part(BONE, f.oval(4, 59, 4, 4), shade=2)
    with f.turn((12, 56), arm):
        f.part(("5a3a2c", "3e261c"), f.limb((16, 8, 2.2), (30, 88, 2.2)), shade=2)
        f.part(scythe, f.poly((26, 92), (32, 96), (48, 96), (62, 86), (70, 68), (58, 79), (44, 85), (29, 85)),
               shade=3, under=2)
        f.mark(RED[0], f.poly((62, 82), (72, 82), (72, 64), (62, 66)))
        f.part(cloak, f.limb((10, 54, 9), (18, 50, 9), (22, 50, 9)))
        f.trim((25, 60), (28, 41), ("2a1510", GOLD[0]), 1.8)
        f.part(BONE, f.oval(25, 50, 4, 5), shade=2)
        for y in (52, 49):
            f.stroke(LINE, (23, y), (29, y), r=0.4)


def witch(f):
    """The old woman of Fenitas, bent over her black pot, with a skull at her belt."""
    arm = f.stand(84)
    robe, shawl, hair = ("6b4a63", "4a3046"), ("3f3a48", "2b2733"), ("d6d2c8", "a29d97")
    skin, foam = ("dcc3a6", "b0937a"), ("a9cf7c", "78a356")
    f.part(hair, f.poly((-16, 78), (-26, 62), (-30, 34), (-24, 38), (-20, 28), (-12, 40), (0, 72)), shade=3)
    f.part(robe, f.limb((-16, 52, 7), (-25, 42, 7), (-20, 33, 7)))
    hand(f, -15, 31, skin, 4)
    f.part(robe, f.poly((-17, 60), (14, 58), (18, 38), (25, 6), (20, 9), (15, 1), (8, 7), (1, 0), (-7, 7), (-14, 1),
                        (-21, 8), (-29, 3), (-22, 38)), shade=6)
    f.trim((-28, 13), (26, 13), (GOLD[0], RED[1]), 2.4)
    f.part(LEATHER, f.poly((-20, 38), (18, 38), (18, 33), (-21, 33)))
    f.part(BONE, f.oval(-8, 28, 5, 5), f.poly((-11, 26), (-5, 26), (-5, 21), (-11, 21)), shade=2)
    for x in (-11, -7):
        f.box(x, 30, 2, 3, "2a1510")
    face(f, 6, 66, eye="a9cf7c", skin=skin, brow="a29d97", blush=None, wide=12)
    f.part(skin, f.poly((15, 67), (25, 61), (24, 58), (15, 60)), shade=2)
    f.stroke(skin[1], (-1, 62), (3, 57))
    f.box(8, 56, 7, 2, LINE)
    f.part(hair, f.poly((-9, 82), (-6, 72), (-8, 46), (-14, 52), (-17, 72)), shade=3)
    f.part(shawl, f.poly((-12, 58), (-19, 74), (-14, 88), (2, 92), (17, 84), (20, 77), (8, 80), (-3, 79), (-8, 70),
                         (-7, 58)), shade=3, under=0)
    for x, y in ((-12, 78), (-5, 85), (5, 86), (13, 82)):
        f.mark(RED[0], f.oval(x, y, 1.8, 1.8))
    f.part(shawl, f.poly((-23, 54), (-10, 62), (12, 59), (19, 52), (9, 43), (2, 47), (-6, 40), (-13, 47)), under=2)
    f.part(GOLD, f.oval(4, 52, 3, 3), shade=2)
    with f.turn((12, 50), arm):
        f.part(WOOD, f.limb((26, 20, 2), (38, 74, 2)), shade=1)
        f.part(IRON, f.blob((29, 76), (30, 88), (42, 90), (49, 82), (45, 74), (37, 71)), shade=3)
        f.part(foam, f.blob((31, 84), (34, 94), (41, 91), (48, 93), (49, 84), (40, 80)), shade=2)
        f.part(robe, f.limb((12, 50, 7), (22, 44, 7), (26, 42, 7.5)))
        hand(f, 32, 44, skin, 4)
    # The pot stands still whatever she does.
    f.move = lambda x, y: (x, y)
    for x in (37, 57):
        f.part(IRON, f.limb((x, 6, 2), (x + (x - 47) * 0.2, 0, 2)), shade=1)
    f.part(DARK, f.blob((28, 18), (33, 28), (61, 28), (66, 18), (58, 5), (36, 5)), shade=6, under=2)
    f.part(foam, f.blob((31, 28), (35, 35), (42, 32), (48, 37), (54, 32), (60, 34), (63, 28), (47, 25)),
           shade=3, under=2)
    f.part(DARK, f.limb((30, 27, 2), (64, 27, 2)), shade=1)
    for x, y in ((38, 43), (51, 47), (45, 55)):
        f.part(foam, f.oval(x, y, 2.5, 2.5), shade=1)


def robber(f):
    """Out of the trees with a hood, a scarf to the eyes, and a nailed club."""
    arm = f.stand()
    cloak, coat = ("7b7a45", "57572f"), ("9a7650", "6f5234")
    f.part(cloak, f.poly((-12, 62), (-26, 50), (-37, 14), (-28, 18), (-23, 9), (-14, 17), (4, 14), (4, 60)))
    f.part(coat, f.limb((-14, 52, 6.5), (-22, 42, 6), (-18, 34, 5.5)))
    hand(f, -14, 33)
    boots(f, -9, 11)
    f.part(coat, f.poly((-15, 60), (15, 60), (18, 40), (20, 20), (-18, 20), (-17, 40)))
    f.part(("b5402f", "83291f"), f.poly((6, 33), (16, 33), (17, 23), (7, 24)), shade=2)   # a patch, badly sewn
    for x in (6, 11, 16):
        f.box(x, 35, 1, 3, CREAM[0])
    f.part(LEATHER, f.poly((-18, 42), (18, 42), (18, 37), (-18, 37)))
    f.part(STEEL, f.poly((-13, 37), (-8, 37), (-9, 24), (-12, 22)), shade=2)
    face(f, 3, 72, brow="573823")
    f.part(("5b7690", "415a72"), f.poly((-11, 69), (18, 69), (20, 62), (14, 55), (4, 49), (-10, 56)), under=2)
    for x in (-4, 4, 12):
        f.mark(CREAM[0], f.oval(x, 61, 1.5, 1.5))
    f.part(cloak, f.poly((-19, 62), (-20, 80), (-25, 92), (-12, 94), (2, 95), (16, 89), (20, 80), (11, 83), (-3, 83),
                         (-9, 76), (-9, 60),
                         (-14, 54)), under=0)
    f.part(cloak, f.poly((-20, 62), (-9, 62), (-4, 54), (8, 50), (17, 56), (20, 50), (12, 43), (-8, 44), (-22, 50)),
           under=2)
    f.part(GOLD, f.oval(8, 49, 3, 3), shade=2)
    with f.turn((14, 53), arm):
        f.part(WOOD, f.limb((27, 32, 2.5), (34, 54, 3.5), (41, 80, 6), (42, 84, 6)), shade=4)
        for x, y in ((33, 76), (49, 80), (36, 88), (47, 70), (46, 90)):
            f.part(IRON, f.oval(x, y, 1.8, 1.8), shade=1)
        f.part(coat, f.limb((13, 52, 6.5), (22, 45, 6), (28, 44, 5.5)))
        f.part(CREAM, f.limb((27, 48, 2), (30, 40, 2)), shade=2)
        hand(f, 32, 43)


def robber_chief(f):
    """Their chief: a fox-fur hat, a painted shield and a long spear."""
    arm = f.stand(100)
    coat, fox, hair = ("4f7360", "365443"), ("cf7a35", "99521d"), ("6b4630", "4a2e1e")
    f.part(("8a4a2a", "62321b"), f.poly((-14, 66), (-24, 60), (-34, 12), (-26, 17), (-19, 8), (-10, 16), (6, 12),
                                        (6, 62)))
    boots(f, -10, 13, wide=7, tall=22)
    f.part(coat, f.poly((-19, 66), (18, 66), (21, 42), (25, 18), (-23, 18), (-21, 42)), shade=6)
    f.trim((-25, 22), (27, 22), (CREAM[0], RED[0]), 3)
    f.part(LEATHER, f.poly((-21, 45), (21, 45), (22, 38), (-22, 38)))
    face(f, 4, 78, brow="4a2e1e", wide=14)
    f.part(hair, f.poly((-10, 76), (-5, 71), (16, 72), (21, 75), (20, 64), (9, 54), (-4, 58), (-10, 66)))
    f.box(4, 70, 8, 2, CREAM[0])
    f.stroke("b5402f", (13, 88), (16, 76), r=0.7)
    f.part(fox, f.poly((-17, 86), (-17, 64), (-23, 56), (-13, 52), (-7, 62), (-8, 86)), shade=3)
    f.mark(CREAM[0], f.poly((-26, 58), (-8, 56), (-8, 48), (-26, 48)))
    f.part(fox, f.blob((-16, 88), (-14, 99), (2, 104), (17, 100), (21, 88), (2, 86)), under=0)
    f.part(CREAM, f.poly((-18, 91), (21, 91), (22, 84), (-18, 84)))
    f.part(RED, f.poly((10, 99), (4, 116), (-6, 112), (-2, 108), (-7, 104), (4, 99)), shade=3)
    f.part(CREAM, f.oval(-23, 42, 18, 20), shade=5)   # the shield, quartered like a painted plate
    f.mark(RED[0], f.poly((-23, 42), (-23, 66), (-45, 66), (-45, 42)), f.poly((-23, 42), (-23, 18), (-1, 18), (-1, 42)))
    f.mark(RED[1], f.poly((-10, 42), (-10, 18), (-1, 18), (-1, 42)))
    for a in range(0, 360, 30):
        f.mark(GOLD[0], f.oval(-23 + 15 * math.cos(math.radians(a)), 42 + 17 * math.sin(math.radians(a)), 1.5, 1.5))
    f.part(IRON, f.oval(-23, 42, 6, 6.5), shade=3)
    with f.turn((17, 58), arm * 0.8):
        f.part(WOOD, f.limb((25, 4, 2), (43, 92, 2)), shade=2)
        f.part(STEEL, f.poly((40, 90), (37, 98), (46, 115), (50, 96), (46, 89)), shade=4)
        f.part(RED, f.poly((39, 90), (47, 89), (50, 80), (45, 83), (42, 78), (38, 83)), shade=2)
        f.part(coat, f.limb((17, 57, 8), (26, 50, 7), (30, 49, 6.5)))
        f.part(CREAM, f.limb((29, 54, 2.4), (33, 44, 2.4)), shade=2)
        hand(f, 35, 48)


# ------------------------------------------------------------------ beasts
def paw(f, colors, *leg, claws=None):
    """A leg from the body down, ending in a square foot."""
    x = leg[-1][0]
    r = leg[-1][2]
    f.part(colors, f.limb(*leg), f.poly((x - r, 7), (x + r, 7), (x + r + 5, 4), (x + r + 5, 0), (x - r, 0)), shade=3)
    for i in range(2):
        f.stroke(LINE, (x + r + 1 - i * 4, 0), (x + r + 1 - i * 4, 3), r=0.4)
    if claws:
        for i in range(3):
            f.box(x + r + 3 - i * 4, 1, 2, 2, claws)


def wolf(f, coat=("8f929c", "686a76"), dark=("5c5e6b", "454653"), pale=("e4dccb", "bdb19c"),
         scarred=False, eye="f0a028",
         mane=None):
    """Grey over cream, like a painted toy; the old ones are scarred, and a leader is black-backed."""
    head, fore = f.prowl(-28, 20, 46)
    f.part(coat, f.blob((-34, 48), (-46, 44), (-56, 30), (-60, 12), (-52, 16), (-44, 20), (-36, 34)), shade=3)
    f.mark(dark[0], f.poly((-64, 24), (-44, 18), (-44, 6), (-66, 6)))
    if mane:
        f.part(mane, f.poly((-38, 50), (-36, 64), (-26, 54), (-22, 72), (-12, 56), (-6, 80), (2, 60), (10, 88),
                            (16, 66),
                            (28, 90), (30, 60), (0, 40)), shade=3)
    paw(f, dark, (-16, 32, 9), (-22, 18, 5), (-16, 4, 4))
    with f.turn((26, 34), fore * 1.15):
        paw(f, dark, (26, 34, 8), (29, 18, 5), (29, 4, 4))
    f.part(coat, f.poly((-40, 48), (-34, 54), (-20, 56), (0, 54), (10, 58), (16, 65), (24, 64), (38, 58), (38, 42),
                        (33, 32), (28, 35), (25, 25),
                        (19, 30), (14, 23), (6, 29), (-10, 31), (-24, 28), (-40, 32)), shade=3, under=4)
    f.mark(dark[0], f.poly((-44, 62), (-44, 49), (-34, 47), (-28, 50), (-20, 46), (-12, 50), (-4, 45), (4, 50),
                           (12, 46), (22, 52), (30, 70)))
    f.mark(pale[0], f.poly((42, 54), (28, 48), (18, 38), (4, 32), (4, 20), (42, 20)))
    for a, b in (((30, 42), (26, 34)), ((23, 38), (19, 30)), ((34, 44), (33, 37))):
        f.stroke(pale[1], a, b)
    paw(f, coat, (-30, 38, 12), (-37, 20, 6), (-31, 4, 4.5))
    with f.turn((16, 38), fore):
        paw(f, coat, (16, 38, 10), (17, 20, 5.5), (17, 4, 4.5))
    gape = {"strike": 9, "windup": 4, "hurt": 5}.get(f.pose, 1)
    with f.turn((26, 56), head):
        f.part(dark, f.poly((36, 72), (41, 87), (47, 71)), shade=3)
        if gape > 1:
            f.part(("8c2f35", "6a1f28"), f.poly((40, 54), (64, 54), (61, 50 - gape), (42, 48)))
        f.part(pale, f.poly((32, 52), (48, 51), (62, 52 - gape), (60, 47 - gape), (44, 44 - gape / 2), (32, 45)),
               shade=3)
        f.part(coat, f.poly((20, 68), (27, 76), (42, 76), (51, 67), (66, 63), (69, 59), (67, 53), (48, 52), (42, 46),
                            (37, 50), (33, 42), (28, 48),
                            (22, 44), (18, 54)), shade=2, under=2)
        f.mark(pale[0], f.poly((70, 59), (54, 60), (46, 64), (42, 58), (34, 58), (27, 51), (20, 40), (70, 40)))
        f.mark(dark[0], f.poly((20, 80), (20, 71), (30, 70), (38, 70), (48, 66), (68, 62), (68, 80)))
        if scarred:
            f.stroke(RED[0], (35, 73), (40, 57), r=1)
        f.part(coat, f.poly((23, 72), (25, 91), (37, 75)), shade=3)
        f.part(("c98a78", "a86a5c"), f.poly((27, 75), (27, 84), (32, 76)), shade=1, line=None)
        f.box(65, 65, 6, 5, "2a1510")
        f.box(44, 66, 5, 4, "2a1510")
        f.box(45, 65, 3, 2, eye)
        f.stroke(LINE, (41, 69), (50, 65), r=0.8)
        if gape > 1:
            for x in (50, 55, 61):
                f.box(x, 53, 2, 4, BONE[0])
            for x in (52, 57):
                f.box(x, 53 - gape, 2, 3, BONE[0])
        else:
            f.stroke(LINE, (46, 52), (64, 53), r=0.4)
            f.box(60, 53, 2, 3, BONE[0])


def old_wolf(f):
    wolf(f, ("a89c88", "7f7464"), ("7c6c5c", "5d5045"), ("f1eadc", "cdc2ac"), scarred=True)


def pack_leader(f):
    wolf(f, ("5b5966", "42404d"), ("35323e", "26242e"), ("c9bfb4", "9d9289"), scarred=True)


def hound(f):
    """Black as a doorway at night, with coals for eyes: something else, wearing the shape of a dog."""
    f.size = 1.35
    wolf(f, ("3a3440", "27222c"), ("27222c", "19151d"), ("6a1f28", "47121b"), eye="ff7a3c", mane=("9c2430", "6a1422"))


def bear(f, coat=("efeae0", "c4c3c8"), far=("b9b9c2", "9a9aa6"), muzzle=("dcd2c2", "b3a999"), ruff="ffffff"):
    """An Arctian Bear, ten feet of it, built like a carved block."""
    head, fore = f.prowl(-28, 24, 60)
    paw(f, far, (-14, 30, 13), (-14, 16, 10), (-14, 6, 9), claws="2a1510")
    with f.turn((34, 36), fore * 1.2):
        paw(f, far, (34, 36, 12), (36, 18, 9.5), (36, 6, 8.5), claws="2a1510")
    f.part(far, f.oval(-51, 44, 5, 5), shade=2)
    f.part(coat, f.blob((-50, 44), (-44, 62), (-24, 68), (0, 66), (20, 74), (40, 68), (46, 48), (38, 28), (10, 22),
                        (-20, 22), (-44, 26)), shade=5, under=5)
    for x, y in ((-30, 56), (-18, 52), (-4, 56), (8, 48), (-10, 40), (4, 34)):
        f.stroke(coat[1], (x, y), (x - 3, y - 5))
    paw(f, coat, (-33, 36, 17), (-36, 18, 12), (-36, 6, 10.5), claws="2a1510")
    with f.turn((20, 42), fore):
        paw(f, coat, (20, 42, 15), (19, 20, 11), (19, 6, 10), claws="2a1510")
    gape = {"strike": 9, "windup": 5, "hurt": 5}.get(f.pose, 0)
    with f.turn((34, 56), head):
        f.part(far, f.oval(50, 79, 5, 6), shade=2)
        if gape:
            f.part(("8c2f35", "6a1f28"), f.poly((54, 52), (72, 53), (68, 47 - gape), (54, 44)))
            f.part(muzzle, f.poly((46, 48), (54, 47), (70, 49 - gape), (68, 43 - gape), (50, 40 - gape / 2)), shade=3)
        f.part(coat, f.blob((26, 62), (30, 76), (42, 82), (54, 77), (60, 66), (58, 50), (44, 43), (30, 48)), shade=3)
        f.part(muzzle, f.poly((52, 66), (68, 65), (74, 60), (73, 52), (54, 50), (50, 56)), shade=3, under=2)
        f.part(coat, f.oval(33, 80, 6, 6), shade=2)
        f.part(("c98a78", "a86a5c"), f.oval(33, 79, 2.5, 3), line=None, shade=1)
        f.box(69, 66, 7, 5, "2a1510")
        f.box(50, 70, 4, 4, "2a1510")
        f.box(50, 70, 1, 1, "ffffff")
        f.box(62, 69, 3, 4, "2a1510")
        if gape:
            for x in (58, 69):
                f.box(x, 52, 3, 5, BONE[0])
            f.box(65, 52 - gape, 2, 4, BONE[0])
        else:
            f.stroke(LINE, (57, 54), (72, 55), r=0.5)


def brown_bear(f):
    bear(f, ("94613a", "6a4127"), ("6a4127", "4e2e1b"), ("cfa674", "a47c4f"))


def boar(f, hide=("8a6248", "634331"), far=("5d4030", "452d21"), mane=("4a3430", "33231f"), old=False):
    """All shoulder and bristle, with its tusks forward. An old one carries the spears that failed."""
    head, fore = f.prowl(-26, 20, 46)
    paw(f, far, (-16, 26, 8), (-16, 14, 4.5), (-15, 4, 4))
    with f.turn((24, 28), fore):
        paw(f, far, (24, 28, 8), (26, 14, 4.5), (26, 4, 4))
    f.part(hide, f.limb((-42, 42, 2), (-50, 40, 1.6), (-50, 32, 1.4)), f.oval(-50, 29, 2.6, 4), shade=2)
    f.part(mane, f.poly((-36, 52), (-30, 60), (-28, 55), (-20, 65), (-17, 58), (-8, 71), (-5, 63), (4, 77), (8, 68),
                        (18, 80), (20, 69), (31, 76), (34, 60),
                        (0, 46)), shade=3)
    f.part(hide, f.blob((-44, 42), (-36, 54), (-14, 59), (10, 67), (30, 64), (40, 48), (36, 28), (14, 18), (-16, 18),
                        (-38, 24)), shade=5, under=5)
    for x, y in ((-28, 48), (-16, 44), (-4, 50), (-20, 34), (-6, 34), (8, 40), (6, 56)):
        f.stroke(hide[1], (x, y), (x - 4, y - 4))
    if old:
        for x, y, tip in ((-26, 50, -40), (-8, 54, -16), (4, 60, 2)):
            f.part(WOOD, f.limb((x, y, 1.3), (tip, y + 30, 1.3)), shade=1)
            f.part(RED, f.limb((x, y + 3, 1.8), (x + (tip - x) * 0.2, y + 8, 1.8)), shade=1)
        f.part(("7f9a4f", "5a7038"), f.blob((-34, 50), (-24, 58), (-10, 59), (-14, 52), (-26, 47)), shade=2)
        f.part(("7f9a4f", "5a7038"), f.blob((8, 64), (18, 68), (28, 64), (20, 58)), shade=2)
    paw(f, hide, (-29, 30, 12), (-33, 15, 6), (-30, 4, 4.5))
    with f.turn((15, 32), fore):
        paw(f, hide, (15, 32, 11), (14, 15, 5.5), (15, 4, 4.5))
    with f.turn((30, 46), head - (8 if f.pose == "windup" else 0)):
        f.part(mane, f.poly((34, 62), (36, 74), (45, 62)), shade=3)
        f.part(hide, f.poly((22, 62), (34, 66), (46, 60), (64, 46), (68, 42), (67, 31), (54, 30), (40, 27), (26, 30),
                            (18, 44)), shade=3, under=3)
        f.part(("c98a78", "a06253"), f.poly((63, 47), (70, 45), (71, 31), (64, 30)), shade=3)
        for y in (41, 36):
            f.box(67, y, 2, 2, "2a1510")
        f.part(hide, f.poly((23, 62), (20, 79), (36, 65)), shade=3)
        f.part(("c98a78", "a86a5c"), f.poly((26, 64), (24, 72), (31, 65)), line=None, shade=1)
        f.part(BONE, f.poly((50, 33), (56, 34), (62, 42), (62, 52), (57, 45)), shade=2)
        f.part(BONE, f.poly((41, 32), (47, 32), (52, 39), (52, 48), (47, 42)), shade=2)
        f.stroke(LINE, (38, 31), (64, 33), r=0.4)
        f.box(44, 54, 4, 4, "2a1510")
        f.box(45, 53, 2, 1, "e0542f")
        f.stroke(mane[0], (40, 58), (50, 52), r=1)


def bristleback(f):
    """The great boar of Hinshawt, grey and mossed over, with dwarven spears still in its hide."""
    f.size = 1.45
    boar(f, ("7f7a78", "5b5757"), ("5b5757", "423f41"), ("c9c2b4", "978f82"), old=True)


def adder(f):
    """Coiled on itself, with the zigzag down its back."""
    skin, zig, belly = ("b9a05a", "8a743a"), "4a3026", ("efe0b0", "cbb67c")
    dx, dy, gape = {"breathe": (0, -2, 0), "windup": (-14, -6, 3), "strike": (30, -14, 8),
                    "hurt": (-14, 2, 5)}.get(f.pose, (0, 0, 0))
    f.part(skin, f.limb((-16, 8, 7), (-40, 7, 5), (-54, 10, 3), (-60, 18, 1)), shade=3)
    for x in range(-50, -18, 9):
        f.mark(zig, f.poly((x - 4, 12), (x, 6), (x + 4, 12)))
    for y, r in ((9, 34), (21, 27), (32, 19)):
        f.part(skin, f.blob((-r, y), (-r + 7, y + 7), (0, y + 9), (r - 7, y + 7), (r, y), (r - 7, y - 7), (0, y - 9),
                            (-r + 7, y - 7)), shade=5, under=3)
        pts = [(x, y + (4 if i % 2 else -2)) for i, x in enumerate(range(-r - 3, r + 8, 7))]
        f.stroke(zig, *pts, r=1.7)
    neck = curve([(-4, 36, 8), (-14 + dx * 0.2, 46 + dy * 0.3, 8), (-10 + dx * 0.7, 60 + dy, 7.5),
                  (8 + dx, 66 + dy, 7)])
    f.part(skin, f.limb(*neck), shade=3)
    f.mark(belly[0], f.limb(*[(x + 6, y - 5, 4) for x, y, _ in neck]))
    f.stroke(zig, *[(x - 3 + (2 if i % 4 < 2 else -2), y + 2) for i, (x, y, _) in enumerate(neck[3:])], r=1.4)
    x, y = 12 + dx, 66 + dy
    if gape:
        f.part(("c4525a", "94343f"), f.poly((x + 4, y), (x + 23, y + 1), (x + 20, y - 4 - gape), (x + 4, y - 6)))
        f.part(belly, f.poly((x - 2, y - 4), (x + 8, y - 5), (x + 21, y - 3 - gape), (x + 18, y - 8 - gape),
                             (x, y - 10)), shade=3)
    else:
        f.part(belly, f.poly((x - 4, y - 3), (x + 21, y - 3), (x + 16, y - 9), (x - 2, y - 9)), shade=3)
    f.part(RED, f.limb((x + 21, y - 3, 0.7), (x + 31, y - 5, 0.7)), f.limb((x + 31, y - 5, 0.6), (x + 36, y - 2, 0.6)),
           f.limb((x + 31, y - 5, 0.6), (x + 35, y - 9, 0.6)), shade=0, line=None)
    f.part(skin, f.poly((x - 8, y + 3), (x - 1, y + 11), (x + 10, y + 10), (x + 24, y + 4), (x + 25, y - 1),
                        (x + 8, y - 4), (x - 6, y - 5)), shade=3)
    f.mark(zig, f.poly((x - 8, y + 12), (x - 1, y + 5), (x + 4, y + 8), (x + 9, y + 12)))
    f.box(x + 9, y + 6, 4, 4, "2a1510")
    f.box(x + 10, y + 6, 2, 2, "e0542f")
    if gape:
        for tx in (x + 15, x + 20):
            f.box(tx, y, 2, 6, BONE[0])


def lynx(f, coat=("d0a06a", "a07444"), far=("a07444", "7b5631"), pale=("f4ead2", "d0bf9b"), spot="6b4630", broom=False):
    """Tufted ears, a ruffed face and spots, as if stencilled."""
    head, fore = f.prowl(-24, 18, 46)
    if broom:
        f.part(coat, f.limb((-36, 46, 5), (-50, 46, 8), (-58, 62, 10), (-54, 80, 8), (-46, 90, 2)), shade=5)
        for y in (54, 64, 74):
            f.stroke(spot, (-70, y), (-44, y + 4), r=1.6)
    else:
        f.part(coat, f.limb((-36, 46, 5), (-46, 50, 5), (-52, 56, 4.5)), shade=3)
        f.mark(LINE, f.poly((-60, 66), (-46, 62), (-50, 50), (-62, 50)))
    paw(f, far, (-14, 32, 9), (-20, 18, 6), (-14, 5, 6))
    with f.turn((22, 34), fore * 1.15):
        paw(f, far, (22, 34, 8), (26, 18, 6), (26, 5, 6))
    f.part(coat, f.blob((-40, 44), (-34, 56), (-14, 56), (6, 54), (22, 60), (34, 52), (32, 34), (16, 27), (-10, 31),
                        (-34, 30)), shade=4, under=4)
    f.mark(pale[0], f.blob((40, 46), (26, 40), (10, 32), (-10, 31), (-10, 22), (40, 22)))
    for x, y in ((-28, 50), (-18, 52), (-8, 48), (2, 51), (12, 52), (-22, 43), (-12, 40), (-2, 42), (8, 44)):
        f.mark(spot, f.oval(x, y, 2, 1.5))
    paw(f, coat, (-28, 38, 13), (-36, 20, 7), (-29, 5, 6.5))
    for x, y in ((-32, 40), (-25, 36), (-33, 31), (-26, 45)):
        f.mark(spot, f.oval(x, y, 2, 1.5))
    with f.turn((14, 38), fore):
        paw(f, coat, (14, 38, 10), (15, 20, 6.5), (15, 5, 6.5))
        for x, y in ((12, 36), (17, 29), (12, 22)):
            f.mark(spot, f.oval(x, y, 1.8, 1.4))
    gape = {"strike": 7, "windup": 4, "hurt": 4}.get(f.pose, 0)
    with f.turn((28, 56), head):
        for a, b, c, tip in (((40, 76), (47, 91), (52, 74), (49, 99)), ((22, 74), (22, 92), (35, 79), (21, 100))):
            f.part((LINE, LINE), f.limb((*b, 1.6), (*tip, 0.6)), line=None)
            f.part(coat, f.poly(a, b, c), shade=3)
            f.mark("c98a78", f.poly((a[0] + 4, a[1] + 2), (b[0] + 1, b[1] - 6), (c[0] - 4, c[1] + 2)))
        f.part(pale, f.poly((18, 66), (14, 52), (20, 54), (20, 44), (28, 50), (36, 41), (42, 48), (52, 43), (52, 52),
                            (57, 53), (54, 66)), shade=4, under=2)
        f.part(coat, f.blob((20, 62), (21, 75), (36, 81), (51, 75), (54, 62), (38, 55)), shade=3)
        for x in (31, 37, 43):
            f.stroke(spot, (x, 79), (x + 1, 73), r=0.9)
        f.part(pale, f.blob((31, 58), (35, 65), (46, 65), (55, 59), (51, 51), (36, 51)), shade=3)
        if gape:
            f.part(("8c2f35", "6a1f28"), f.poly((37, 56), (51, 56), (49, 54 - gape), (39, 54 - gape)), shade=2)
            f.box(38, 56, 2, 4, BONE[0])
            f.box(48, 56, 2, 4, BONE[0])
        else:
            f.stroke(LINE, (38, 55), (44, 57), (50, 55), r=0.5)
        f.part(("b5604c", "8a4236"), f.poly((41, 64), (49, 64), (45, 59)), shade=1, line=None)
        for x in (29, 46):
            f.box(x, 72, 6, 5, "2a1510")
            f.box(x + 1, 71, 4, 3, "c9d05a")
            f.box(x + 3, 71, 1, 3, "2a1510")


def raven(f):
    """Blue-black and hanging in the air, wings up, or folded to strike."""
    body, wing, edge = ("4a5068", "333850"), ("3b4058", "272b40"), "7785a8"
    dx, dy, lift = {"breathe": (0, 3, -14), "windup": (-10, 8, 12), "strike": (16, -6, -40),
                    "hurt": (-12, 4, -24)}.get(f.pose, (0, 0, 0))
    f.move = lambda x, y: (x + dx, y + dy)

    def spread(root, colors, sign, turn):
        with f.turn(root, turn):
            x, y = root
            tips = [(-34, 48), (-46, 38), (-50, 26), (-46, 14), (-36, 4)]
            pts = [(x + 10, y + 2), (x + 2 * sign, y + 26), (x - 14, y + 44)]
            for i, (tx, ty) in enumerate(tips):
                pts.append((x + tx, y + ty))
                if i < len(tips) - 1:
                    nx, ny = tips[i + 1]
                    pts.append((x + (tx + nx) / 2 + 10, y + (ty + ny) / 2))
            f.part(colors, f.poly(*pts, (x - 6, y - 8)), shade=2, under=4)
            for tx, ty in tips:
                f.stroke(colors[1], (x - 8 + tx * 0.2, y + 8 + ty * 0.3), (x + tx * 0.85, y + ty * 0.9), r=0.7)
            f.stroke(edge, (x + 2, y + 24), (x - 12, y + 41), r=1)

    spread((12, 52), ("2c3046", "1f2235"), -1, lift - 42)
    f.part(wing, f.poly((-20, 46), (-50, 40), (-46, 35), (-52, 30), (-45, 28), (-46, 22), (-16, 34)), shade=3)
    f.part(body, f.blob((-24, 42), (-10, 54), (10, 60), (22, 54), (20, 40), (4, 29), (-14, 32)), shade=4, under=3)
    for x in (-2, 8):
        f.part(("6b5a50", "4a3d36"), f.limb((x, 31, 1.6), (x + 4, 22, 1.4)), f.limb((x + 4, 22, 1.2), (x + 10, 20, 1)),
               f.limb((x + 4, 22, 1.2), (x + 6, 16, 1)), shade=1)
    f.part(body, f.poly((6, 62), (12, 74), (24, 78), (34, 72), (36, 62), (30, 52), (26, 56), (24, 46), (18, 52),
                        (14, 44), (8, 52)), shade=3)
    gape = {"strike": 5, "windup": 3, "hurt": 4}.get(f.pose, 0)
    f.part(("5d5752", "3f3a37"), f.poly((31, 62), (48, 60 - gape), (46, 57 - gape), (31, 57)), shade=2)
    f.part(("7b746c", "5d5752"), f.poly((30, 71), (42, 71), (52, 64), (53, 58), (46, 62), (31, 62)), shade=3)
    f.box(23, 72, 5, 5, "2a1510")
    f.box(24, 71, 3, 3, "dba540")
    f.box(25, 71, 1, 2, "2a1510")
    spread((2, 50), wing, 1, lift)


def forest_cat(f):
    """A grey cat the size of a horse, with a winter ruff and a tail like a broom."""
    f.size = 1.5
    lynx(f, ("8d8f96", "676872"), ("676872", "4d4e58"), ("efe8da", "c9bfae"), "4a4752", broom=True)


# ------------------------------------------------------------------ the great ones
SEA = ("7fb06a", "4f8457")


def scales(f, spine, color, gap=9):
    """Rows of carved scales, like shingles, across the last piece along its spine."""
    for i in range(1, len(spine) - 1, 3):
        (x, y, r), (x1, y1, _) = spine[i], spine[i + 1]
        n = math.hypot(x1 - x, y1 - y) or 1
        ux, uy = (x1 - x) / n, (y1 - y) / n
        for k in range(-3, 4):
            s = k * gap + (gap / 2 if i // 3 % 2 else 0)
            if abs(s) < r:
                cx, cy = x - uy * s, y + ux * s
                f.stroke(color, (cx - uy * 4, cy + ux * 4), (cx - ux * 3.5, cy - uy * 3.5), (cx + uy * 4, cy - ux * 4),
                         r=0.6)


def leviathan(f):
    """The Queen of the Seas, as much of her as will fit: pale green above, yellow beneath, and horned."""
    lean, drop, _ = STANCE[f.pose]
    f.move = lambda x, y: (x + lean * max(0, y / 100) ** 1.3, y - drop * max(0, y / 100))
    gape = {"strike": 11, "windup": 6, "hurt": 4}.get(f.pose, 2)
    belly, fin, horn = ("eed98c", "c7a656"), ("3f8f8a", "2a6468"), ("e8d6a8", "b89a62")
    loop = curve([(18, -12, 12), (30, 14, 13), (48, 26, 13), (68, 16, 12), (78, -12, 10)])
    f.part(fin, f.poly((20, 18), (20, 38), (31, 31), (38, 50), (48, 38), (60, 49), (64, 33), (78, 36), (76, 10)))
    for a, b in (((26, 20), (22, 34)), ((38, 28), (38, 44)), ((54, 28), (59, 43)), ((68, 20), (75, 32))):
        f.stroke(fin[1], a, b)
    f.part(SEA, f.limb(*loop), shade=5)
    scales(f, loop, SEA[1], 8)
    spine = curve([(-34, -14, 31), (-48, 18, 29), (-54, 48, 25), (-46, 76, 21), (-26, 94, 18), (-2, 100, 16)])
    f.part(fin, f.poly((-70, 2), (-104, 12), (-84, 22), (-103, 42), (-82, 46), (-96, 72), (-74, 69), (-78, 96),
                       (-58, 88), (-52, 112), (-36, 100),
                       (-50, 20)), shade=3)
    for a, b in (((-72, 10), (-98, 13)), ((-74, 32), (-97, 41)), ((-74, 54), (-91, 69)), ((-64, 74), (-75, 91)),
                 ((-50, 88), (-51, 107))):
        f.stroke(fin[1], a, b, r=1)
        f.stroke(GOLD[0], (b[0] + (a[0] - b[0]) * .15, b[1] + (a[1] - b[1]) * .15), b, r=1.6)
    f.part(SEA, f.limb(*spine), shade=3)
    scales(f, spine, SEA[1])
    under = []
    for (x, y, r), (x1, y1, _) in zip(spine, spine[1:], strict=False):
        n = math.hypot(x1 - x, y1 - y) or 1
        under.append((x + (y1 - y) / n * r * 0.72, y - (x1 - x) / n * r * 0.72, r * 0.42))
    f.part(belly, f.limb(*under, smooth=False), shade=4)
    for (x, y, r), (x1, y1, _) in list(zip(under, under[1:], strict=False))[1::3]:
        n = math.hypot(x1 - x, y1 - y) or 1
        ux, uy = (x1 - x) / n, (y1 - y) / n
        f.stroke(belly[1], (x - uy * r * 1.2, y + ux * r * 1.2), (x + uy * r * 1.2, y - ux * r * 1.2), r=0.8)
    f.part((horn[1], "8f7546"), f.limb((6, 112, 6), (-4, 126, 5), (-20, 131, 3.5), (-34, 128, 1.2)), shade=2)
    f.part(fin, f.poly((0, 104), (-26, 110), (-20, 98), (-32, 92), (-20, 84), (-24, 72), (-8, 78), (6, 88)), shade=3)
    for b in ((-23, 108), (-27, 92), (-20, 75)):
        f.stroke(fin[1], (-4, 94), b)
    f.part(("8c2f35", "6a1f28"), f.poly((12, 90), (66, 98), (68, 84 - gape), (36, 76 - gape), (12, 80)))
    f.part(("e58a96", "b85c6c"), f.limb((20, 84, 4), (44, 84 - gape, 3.5), (66, 90 - gape, 2.2), (80, 88 - gape, 1.4)),
           f.limb((80, 88 - gape, 1.4), (90, 93 - gape, 0.8)), f.limb((80, 88 - gape, 1.4), (90, 83 - gape, 0.8)),
           shade=2, under=2)
    for x in (30, 39, 48, 57):
        f.part(BONE, f.poly((x - 3, 79 - gape), (x + 3, 79 - gape), (x - 1, 89 - gape)), shade=1)
    f.part(SEA, f.poly((-4, 90), (10, 86), (26, 82 - gape), (50, 81 - gape), (70, 86 - gape), (71, 78 - gape),
                       (58, 70 - gape), (30, 67 - gape), (8, 72 - gape / 2),
                       (-6, 80)), shade=2, under=3)
    f.mark(belly[0], f.poly((-6, 79), (10, 76 - gape / 2), (32, 73 - gape), (58, 75 - gape), (72, 80 - gape), (72, 60),
                            (30, 50), (-6, 60)))
    for x in (18, 32, 46, 58):
        f.part(SEA, f.poly((x - 3, 70 - gape), (x + 4, 70 - gape), (x - 3, 60 - gape)), shade=1)
    for x, n in ((27, 8), (35, 10), (43, 8), (51, 10), (64, 15)):
        f.part(BONE, f.poly((x - 3, 96), (x + 3, 96), (x - 1, 94 - n)), shade=2)
    f.part(SEA, f.poly((-16, 92), (-12, 108), (0, 118), (16, 120), (28, 114), (44, 108), (58, 110), (68, 113),
                       (76, 107), (76, 97), (64, 94), (46, 95), (28, 92),
                       (14, 86), (-4, 82)), shade=3, under=4)
    for x, y in ((-6, 104), (-4, 95), (4, 99), (4, 90), (36, 103), (44, 100), (54, 102)):
        f.stroke(SEA[1], (x - 3, y + 3), (x - 5, y), (x - 3, y - 3), r=0.6)
    f.part(("a4cb85", "7fb06a"), f.poly((6, 114), (24, 118), (40, 107), (38, 102), (24, 109), (8, 108)), shade=2)
    f.box(21, 107, 10, 7, "2a1510")
    f.box(22, 107, 7, 5, "f5c542")
    f.box(25, 107, 2, 5, "2a1510")
    f.box(67, 109, 4, 3, "2a1510")
    curl = curve([(-4, 112, 8), (-16, 126, 7), (-36, 131, 5.5), (-56, 124, 4), (-68, 108, 1.2)])
    f.part(horn, f.limb(*curl, smooth=False), shade=3, under=2)
    for i in range(3, 26, 5):
        (x, y, r), (x1, y1, _) = curl[i], curl[i + 1]
        n = math.hypot(x1 - x, y1 - y) or 1
        f.stroke(horn[1], (x - (y1 - y) / n * r, y + (x1 - x) / n * r), (x + (y1 - y) / n * r, y - (x1 - x) / n * r),
                 r=0.7)
    for i in range(7, 20, 2):                               # Dona A Praetia
        x, y, _ = curl[i]
        f.stroke("c07f1e", (x - 1, y + 2), (x + 1, y - 1), r=0.7)
    waves(f, -98, 94)


def waves(f, x0, x1):
    """The sea at her waist, cut like the edge of a wooden stage."""
    f.move = lambda x, y: (x, y)
    for color, top, shift in ((("5f93ad", "47768f"), 12, 0), (("8fbccb", "6a9cb2"), 7, 6)):
        pts = [(x0, -2)]
        for x in range(x0, x1, 12):
            pts += [(x + shift * (x > x0), top - 4), (x + 4 + shift, top), (x + 9 + shift, top - 1),
                    (x + 10 + shift, top - 4)]
        f.part(color, f.poly(*[(min(x, x1), y) for x, y in pts], (x1, -2)), shade=0)
        for x in range(x0 + 4, x1, 12):
            f.mark("eef4ee", f.poly((x + shift, top + 1), (x + 5 + shift, top), (x + 5 + shift, top - 2),
                                    (x + shift, top - 1)))


def throat(f):
    """The Leviathan's tongue, from inside her mouth: forked, and bleeding gold."""
    lean, drop, _ = STANCE[f.pose]
    f.move = lambda x, y: (x + lean * max(0, y / 70) ** 1.3, y - drop * max(0,
                                                                            y / 70) * (2 if f.pose == "strike" else -1))
    pink, sheen = ("df8591", "b25a6b"), "f4b3b6"
    for fork in (((52, 60, 9), (72, 70, 6), (84, 86, 3.5), (90, 98, 1.2)), ((50, 56, 10), (72, 52, 7), (92, 56, 4),
                                                                            (104, 50, 1.2))):
        f.part(pink, f.limb(*fork), shade=2, under=3)
    spine = curve([(-60, -22, 38), (-44, 10, 32), (-22, 44, 25), (8, 64, 19), (38, 62, 15), (58, 58, 10)])
    f.part(pink, f.limb(*spine), shade=4, under=6)
    f.mark(pink[0], f.limb((48, 60, 9), (62, 62, 7)), f.limb((48, 58, 8), (64, 55, 7)))
    f.stroke(sheen, *[(x - r * 0.45, y + r * 0.6) for x, y, r in spine[4:30]], r=2)
    for x, y in ((-56, 18), (-38, 8), (-44, 34), (-22, 22), (-28, 48), (-6, 42), (-8, 62), (12, 56), (28, 66),
                 (34, 54)):
        f.mark(pink[1], f.oval(x, y, 2.4, 2))
        f.mark(sheen, f.oval(x - 0.8, y + 0.8, 1, 1))
    for x, y in ((-44, 22), (-14, 56), (18, 68)):
        f.mark("6a1f28", f.poly((x - 7, y + 9), (x - 2, y + 8), (x + 8, y - 9), (x + 3, y - 8)))
        f.mark("f5c542", f.poly((x - 4, y + 7), (x - 1, y + 6), (x + 6, y - 7), (x + 3, y - 6)))
        f.mark("f5c542", f.poly((x + 3, y - 6), (x + 6, y - 6), (x + 6, y - 16), (x + 4, y - 18), (x + 3, y - 14)))


def ziz(f):
    """The Phoenix in his true form, wings thrown wide. He faces left, toward whoever he comes down on."""
    red, gold = ("d1502a", "98321d"), ("f2b544", "c97f28")
    flap = {"breathe": -4, "windup": 8, "strike": -12, "hurt": -8}.get(f.pose, 0)
    for side in (1, -1):
        with f.turn((side * 14, 92), flap * side):
            def w(x, y, side=side):
                return side * x, y
            tips = [(98, 166), (108, 150), (112, 132), (108, 114), (98, 98), (84, 84), (68, 74), (50, 68), (34, 66)]
            for group, colors, size in ((tips, red, 1.0), (tips[1:], ("f08a3c", "c05a24"), 0.74), (tips[2:],
                                                                                                   gold, 0.5)):
                for tx, ty in group:
                    x, y = 30 + (tx - 30) * size, 104 + (ty - 104) * size
                    f.part(colors, f.limb((*w(26, 106), 5), (*w((26 + x) / 2, (106 + y) / 2), 8 * size + 1), (*w(x, y),
                                                                                                              1.6)),
                                                                                                              shade=2,
                                                                                                              under=2)
            f.part(red, f.limb((*w(10, 96), 9), (*w(40, 118), 8), (*w(70, 142), 6), (*w(92, 164), 2)), shade=2, under=4)
            for i in range(6):
                f.mark(gold[0], f.oval(*w(22 + i * 11, 104 + i * 9.5), 2, 2))
    for x, y in ((-14, 10), (14, 10), (-7, 2), (7, 2), (0, -2)):
        f.part(red, f.limb((x / 4, 54, 4), (x * 0.7, 30, 5), (x, y + 6, 1.6)), shade=2)
        f.mark(gold[0], f.oval(x * 0.92, y + 12, 2.4, 4))
    for x in (-9, 9):
        f.part(gold, f.limb((x, 58, 3.5), (x, 44, 2.5)), f.limb((x, 44, 1.8), (x - 6, 38, 1.2)), f.limb((x, 44, 1.8),
                                                                                                        (x, 36, 1.2)),
               f.limb((x, 44, 1.8), (x + 6, 38, 1.2)), shade=1)
    f.part(("f08a3c", "c05a24"), f.blob((-16, 100), (0, 110), (16, 100), (19, 78), (10, 58), (0, 50), (-10, 58),
                                        (-19, 78)), shade=5, under=2)
    for row, y in enumerate((94, 85, 76, 67)):
        for x in range(-16 + row % 2 * 4, 20, 8):
            f.stroke(gold[0], (x - 3, y + 2), (x, y - 2), (x + 3, y + 2), r=0.7)
    f.part(red, f.poly((4, 132), (18, 148), (14, 134), (27, 138), (18, 126), (29, 124), (14, 116)), shade=2)
    f.part(gold, f.poly((-17, 128), (-8, 137), (6, 136), (16, 126), (18, 108), (12, 98), (8, 104), (2, 95), (-4, 103),
                        (-10, 96), (-12, 110)), shade=5)
    f.part(red, f.poly((-17, 128), (-8, 137), (6, 136), (15, 127), (4, 124), (-8, 122)), shade=3, under=0)
    f.part(("6a5a4e", "4a3d36"), f.poly((-14, 124), (-26, 122), (-34, 115), (-33, 106), (-27, 112), (-14, 113)),
           shade=2, under=3)
    f.box(-10, 124, 6, 5, "2a1510")
    f.box(-9, 123, 4, 3, "f0a028")
    f.stroke(LINE, (-14, 122), (-2, 127), r=1)


FRAMES = {"bristleback": (284, 190), "hound": (270, 182), "forest_cat": (270, 176), "leviathan": (232, 144),
          "throat": (244, 116), "ziz": (244, 182)}
ENEMIES = (wolf, old_wolf, pack_leader, bear, brown_bear, boar, adder, lynx, raven, robber, robber_chief, pirate, brute,
           captain, pirate_king, daniel, vithia, aicra, witch, bristleback, forest_cat, hound, leviathan, throat, ziz)


def sheet(draw):
    w, h = FRAMES.get(draw.__name__, (200, 148))
    out = pygame.Surface((w * len(ENEMY_POSES), h), pygame.SRCALPHA)
    for i, pose in enumerate(ENEMY_POSES):
        f = Figure(w, h, pose)
        draw(f)
        out.blit(f.img, (i * w, 0))
    return out


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for make in ENEMIES:
        if len(sys.argv) < 2 or make.__name__ in sys.argv[1:]:
            pygame.image.save(sheet(make), str(OUT / f"{make.__name__}.png"))
