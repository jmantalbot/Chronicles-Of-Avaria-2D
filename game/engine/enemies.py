"""Battle enemies, about 80-96 pixels tall, facing right (toward the party).

`enemy(name)` returns the sprite; `name` is the "sprite" field in data/enemies.json.

Each enemy is built from shaped parts (a coat, a sleeve, a blade), each with
its own material ramp. Every part is shaded as a rounded form lit from the
upper left: a distance-to-edge height map gives the normals, cloth adds folds,
fur adds tufts, steel gets a hard specular. Values snap to the ramp with a
checkerboard only where two shades meet, parts get a dark line where a nearer
part overlaps them, and the whole sprite gets a 1-pixel dark outline.
"""
from contextlib import contextmanager
from itertools import pairwise
import math

import pygame

from game.engine.pixel import OUTLINE, outline, rnd

SIZE = 96
# lean: pixels the head moves (+ is toward the party); drop: how far the knees bend;
# arm: degrees the weapon arm swings back over the shoulder (- is down, toward the party).
POSES = {
    "idle": dict(lean=0, drop=0, arm=0),
    "breathe": dict(lean=-1, drop=1.5, arm=2),
    "windup": dict(lean=-11, drop=6, arm=52),
    "strike": dict(lean=15, drop=6, arm=-62),
    "hurt": dict(lean=-15, drop=7, arm=20),
}
LIGHT = (-0.56, -0.66, 0.5)

# Material ramps, dark to light: muted, weathered and low (dark fantasy). Shadows lean
# blue-violet; the only warm, saturated colours are blood and the Aicra's crimson.
NAVY = [(16, 16, 28), (26, 30, 44), (40, 48, 64), (58, 68, 86), (82, 92, 110)]
FUR = [(30, 30, 42), (54, 54, 64), (84, 82, 88), (118, 114, 112), (156, 150, 140)]
LEATHER = [(22, 16, 22), (40, 28, 30), (62, 44, 38), (88, 64, 48), (116, 88, 64)]
SKIN = [(40, 28, 36), (72, 50, 52), (106, 80, 72), (138, 110, 92), (166, 140, 116)]
STEEL = [(24, 26, 38), (48, 52, 66), (82, 88, 102), (124, 130, 142), (196, 200, 208)]
RED = [(34, 16, 22), (58, 26, 28), (86, 38, 34), (114, 54, 42), (140, 74, 54)]
ROPE = [(30, 24, 26), (54, 44, 40), (82, 70, 56), (110, 96, 74), (138, 124, 96)]
BRASS = [(36, 28, 26), (70, 56, 38), (100, 82, 52), (138, 112, 64), (176, 148, 90)]
WOOL = [(18, 16, 24), (30, 28, 36), (46, 42, 48), (64, 60, 64), (84, 80, 80)]
STUBBLE = [(20, 16, 22), (34, 26, 30), (50, 38, 38), (68, 52, 48)]
GINGER = [(36, 20, 22), (62, 34, 30), (90, 52, 38), (118, 74, 50), (144, 98, 66)]
BEAR = [(18, 14, 20), (32, 24, 28), (50, 38, 38), (72, 56, 48), (96, 76, 60)]
QUILT = [(30, 28, 34), (52, 48, 50), (78, 72, 66), (106, 98, 84), (134, 126, 106)]
IRON = [(14, 14, 22), (28, 30, 40), (48, 50, 62), (76, 80, 92), (120, 124, 134)]
WOOD = [(24, 18, 20), (42, 30, 30), (62, 46, 40), (88, 66, 52), (116, 90, 68)]
CLOAK = [(10, 4, 12), (26, 6, 16), (46, 10, 22), (74, 14, 26), (108, 22, 32)]
SHROUD = [(6, 4, 10), (14, 8, 16), (24, 10, 22), (38, 14, 30), (54, 20, 40)]
BONE = [(40, 34, 40), (72, 64, 64), (108, 100, 90), (150, 140, 120), (190, 180, 158)]
BLOODSTEEL = [(18, 10, 18), (40, 20, 28), (70, 44, 52), (108, 92, 100), (168, 160, 166)]
EBONY = [(12, 8, 14), (24, 16, 22), (38, 28, 32), (56, 42, 44), (76, 60, 58)]
GREATCOAT = [(16, 10, 18), (34, 18, 26), (56, 28, 34), (80, 42, 44), (108, 62, 58)]
FAIR = [(52, 32, 36), (96, 62, 56), (142, 100, 80), (180, 134, 106), (208, 166, 136)]
FLAX = [(44, 34, 32), (82, 64, 48), (122, 98, 66), (158, 130, 88), (190, 164, 118)]
SMOCK = [(24, 26, 36), (42, 46, 58), (66, 70, 82), (92, 96, 106), (120, 122, 128)]
APRON = [(26, 18, 20), (46, 32, 28), (70, 48, 36), (96, 68, 48), (124, 92, 64)]
PELT = [(18, 18, 28), (38, 38, 50), (64, 62, 72), (94, 90, 94), (128, 122, 120)]
WOLFSKIN = [(16, 15, 24), (32, 32, 44), (52, 51, 62), (76, 73, 80), (102, 97, 98), (132, 125, 120), (164, 156, 146),
            (194, 187, 176)]
WHITE = [(58, 60, 80), (98, 102, 120), (142, 146, 158), (184, 186, 190), (220, 218, 212)]
MAW = [(20, 8, 14), (52, 18, 26), (92, 36, 42), (128, 58, 58)]
VOID = (6, 2, 10)


class Canvas:
    """A grid of part ids; each part is one material, shaded as a rounded form."""

    def __init__(self, w, h, seed, pose="idle"):
        self.dx, self.dy = 32, 40  # room around the figure for a weapon to swing
        self.w, self.h = w, h = w + 2 * self.dx, h + self.dy
        self.pose = POSES[pose]
        self.pivot = None  # set while drawing whatever swings with the weapon arm
        self.map = [-1] * (w * h)
        self.parts = []
        self.tmp = pygame.Surface((w, h), pygame.SRCALPHA)
        self.rng = rnd("enemy", seed)
        self.offsets = {}  # (x, y) -> shade steps added after shading
        self.details = {}  # (x, y) -> colour painted over everything
        self.post = {}  # (x, y) -> colour painted after the outline (smoke, breath)

    def part(self, ramp, round_=5.0, kind="cloth", folds=0.0, fold_len=7.0, fold_dir=(1.0, 0.25),
             amb=0.12, dif=1.0, bias=0.0, line=True, dither=True):
        self.parts.append(dict(ramp=ramp, round=round_, kind=kind, folds=folds, fold_len=fold_len,
                               fold_dir=fold_dir, amb=amb, dif=dif, bias=bias, line=line, dither=dither))
        return len(self.parts) - 1

    # Rasterising: draw with pygame onto a scratch surface, stamp its pixels.
    def _stamp(self, pid, draw):
        self.tmp.fill((0, 0, 0, 0))
        draw(self.tmp)
        m = pygame.mask.from_surface(self.tmp)
        for r in m.get_bounding_rects():
            for y in range(max(r.top, 0), min(r.bottom, self.h)):
                row = y * self.w
                for x in range(max(r.left, 0), min(r.right, self.w)):
                    if m.get_at((x, y)):
                        self.map[row + x] = pid

    @contextmanager
    def swing(self, pivot, scale=1.0):
        """Everything drawn inside turns about `pivot` (the shoulder) with the pose."""
        self.pivot, self.scale = pivot, scale
        yield
        self.pivot = None

    def to(self, x, y):
        """Where a point of the still drawing goes in this pose."""
        if self.pivot:
            a = math.radians(self.pose["arm"] * self.scale)
            dx, dy = x - self.pivot[0], y - self.pivot[1]
            x = self.pivot[0] + dx * math.cos(a) + dy * math.sin(a)
            y = self.pivot[1] - dx * math.sin(a) + dy * math.cos(a)
        up = max(0.0, (93 - y) / 93)
        return x + self.pose["lean"] * up ** 1.3 + self.dx, y + self.pose["drop"] * min(1.0, up * 2) + self.dy

    def poly(self, pid, pts):
        pts = [self.to(*p) for p in pts]
        self._stamp(pid, lambda s: pygame.draw.polygon(s, (255, 255, 255), pts))

    def ellipse(self, pid, rect, width=0):
        x, y, w, h = rect
        x, y = self.to(x + w / 2, y + h / 2)
        rect = (round(x - w / 2), round(y - h / 2), w, h)
        self._stamp(pid, lambda s: pygame.draw.ellipse(s, (255, 255, 255), rect, width))

    def rect(self, pid, rect):
        x, y, w, h = rect
        x, y = self.to(x, y)
        self._stamp(pid, lambda s: s.fill((255, 255, 255), (round(x), round(y), w, h)))

    def stroke(self, pid, pts):
        """A tapered limb through (x, y, radius) points."""
        pts = [(*self.to(x, y), r) for x, y, r in pts]

        def draw(s):
            for (x0, y0, r0), (x1, y1, r1) in zip(pts, pts[1:], strict=False):
                n = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2))
                for i in range(n + 1):
                    t = i / n
                    pygame.draw.circle(s, (255, 255, 255), (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t),
                                       r0 + (r1 - r0) * t)
        self._stamp(pid, draw)

    def tufts(self, pid, x0, x1, y, length, spacing=3, lean=0.0):
        """A row of downward fur tufts along y between x0 and x1."""
        pts = []
        x = x0
        while x < x1:
            ln = length * (0.6 + 0.6 * self.rng.random())
            tuft = (x, y - 2), (x + spacing, y - 2), (x + spacing * 0.5 + lean * ln, y + ln)
            pts.append([self.to(*q) for q in tuft])
            x += spacing
        self._stamp(pid, lambda s: [pygame.draw.polygon(s, (255, 255, 255), p) for p in pts])

    def erase(self, pts):
        self.poly(-1, pts)

    def shade(self, pts, steps):
        """Move every pixel inside `pts` by `steps` shades (a cast shadow, a lit edge)."""
        self.tmp.fill((0, 0, 0, 0))
        pygame.draw.polygon(self.tmp, (255, 255, 255), [self.to(*p) for p in pts])
        m = pygame.mask.from_surface(self.tmp)
        for r in m.get_bounding_rects():
            for y in range(r.top, r.bottom):
                for x in range(r.left, r.right):
                    if m.get_at((x, y)):
                        self.offsets[(x, y)] = self.offsets.get((x, y), 0) + steps

    def px(self, x, y, color):
        x, y = self.to(x, y)
        self.details[(math.floor(x + 0.5), math.floor(y + 0.5))] = color  # round() would merge rows at .5

    def mist(self, x, y, color):
        """A pixel painted after the outline (breath, smoke)."""
        x, y = self.to(x, y)
        self.post[(round(x), round(y))] = color

    def line(self, a, b, color):
        (x0, y0), (x1, y1) = a, b
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(int(n) + 1):
            t = i / n
            self.px(round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t), color)

    def at(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.map[y * self.w + x]
        return -1

    # Shading
    def _levels(self, pid):
        p = self.parts[pid]
        w = self.w
        pix = [(i % w, i // w) for i, v in enumerate(self.map) if v == pid]
        if not pix:
            return {}
        inside = set(pix)
        # Chamfer distance to the part's edge.
        big = 1e9
        d = {xy: big for xy in pix}
        order = sorted(pix, key=lambda q: (q[1], q[0]))
        for x, y in order:
            v = d[(x, y)]
            for dx, dy, c in ((-1, 0, 1), (0, -1, 1), (-1, -1, 1.41), (1, -1, 1.41)):
                q = (x + dx, y + dy)
                v = min(v, d.get(q, 0) + c) if q in inside else min(v, c)
            d[(x, y)] = v
        for x, y in reversed(order):
            v = d[(x, y)]
            for dx, dy, c in ((1, 0, 1), (0, 1, 1), (1, 1, 1.41), (-1, 1, 1.41)):
                q = (x + dx, y + dy)
                v = min(v, d.get(q, 0) + c) if q in inside else min(v, c)
            d[(x, y)] = v
        R = p["round"]
        fx, fy = p["fold_dir"]
        rng = rnd("fur", pid, len(pix))
        H = {}
        for x, y in pix:
            t = min(d[(x, y)] - 0.5, R) / R
            hv = R * math.sqrt(max(0.0, 1 - (1 - t) ** 2))
            if p["folds"]:
                wob = math.sin(y * 0.35 + x * 0.1) * 1.3
                hv += p["folds"] * math.sin((x * fx + y * fy + wob) * 2 * math.pi / p["fold_len"])
            if "bump" in p:  # scales, or the plates of a belly
                hv += p["bump"](x, y)
            H[(x, y)] = hv
        if p["kind"] == "fur":  # tufts: little downward-pointing bumps scattered over the pelt
            for x, y in pix:
                if rng.random() < 0.09:
                    for dy, a in ((0, 1.4), (1, 1.1), (2, 0.6)):
                        if (x, y + dy) in H:
                            H[(x, y + dy)] += a
                    if (x + 1, y) in H:
                        H[(x + 1, y)] += 0.6
        lx, ly, lz = LIGHT
        n = len(p["ramp"])
        ys = [q[1] for q in pix]
        top, bot = min(ys), max(ys)
        out = {}
        for x, y in pix:
            gx = (H.get((x + 1, y), 0) - H.get((x - 1, y), 0)) / 2
            gy = (H.get((x, y + 1), 0) - H.get((x, y - 1), 0)) / 2
            nx, ny, nz = -gx, -gy, 1.0
            ln = math.sqrt(nx * nx + ny * ny + nz * nz)
            dot = (nx * lx + ny * ly + nz * lz) / ln
            v = p["amb"] + p["dif"] * max(0.0, dot)
            v += p["bias"] - 0.12 * (y - top) / max(1, bot - top)
            if p["kind"] == "metal":
                v = (v - 0.15) * 1.5
                if dot > 0.93:
                    v = 2.0
            t = max(0.0, min(0.999, v)) * (n - 1)
            lo = int(t)
            f = t - lo
            if p["dither"] and 0.38 < f < 0.62:
                lvl = lo + ((x + y) % 2)
            else:
                lvl = lo + (f >= 0.5)
            out[(x, y)] = lvl
        return out

    def render(self):
        s = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        levels = {}
        for pid in range(len(self.parts)):
            levels.update(self._levels(pid))
        w = self.w
        for (x, y), lvl in levels.items():
            pid = self.map[y * w + x]
            p = self.parts[pid]
            ramp = p["ramp"]
            lvl += self.offsets.get((x, y), 0)
            if p["line"]:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    q = self.at(x + dx, y + dy)
                    if q > pid and self.parts[q]["ramp"] is not ramp:
                        lvl = min(lvl, 0)
                        break
            s.set_at((x, y), ramp[max(0, min(len(ramp) - 1, lvl))])
        for (x, y), c in self.details.items():
            if 0 <= x < self.w and 0 <= y < self.h:
                s.set_at((x, y), c)
        return s


def _finish(c, color=OUTLINE, rim=(70, 84, 116), rim_mix=0.4):
    """Cool rim light, then outline. The figure stands in the middle, feet on the bottom row.

    The rim is the cold sky catching the side away from the light, so the dark
    figures still read against a dark ground.
    """
    s = c.render()
    edge = [(x, y) for y in range(c.h - 1) for x in range(c.w - 1)
            if s.get_at((x, y))[3] and not s.get_at((x + 1, y))[3] and s.get_at((x, y + 1))[3]]
    for x, y in edge:
        r, g, b, a = s.get_at((x, y))
        s.set_at((x, y), (int(r + (rim[0] - r) * rim_mix), int(g + (rim[1] - g) * rim_mix),
                          int(b + (rim[2] - b) * rim_mix), a))
    s = outline(s, color)
    for (x, y), col in c.post.items():
        if 0 <= x < c.w and 0 <= y < c.h and s.get_at((x, y))[3] == 0:
            s.set_at((x, y), col)
    return s




# ---------------------------------------------------------------- Pirate Raider
def _pirate(pose):
    c = Canvas(SIZE, SIZE, "pirate", pose)
    # Scarf tails streaming back in the wind.
    scarf_b = c.part(RED, 2.5, folds=0.6, fold_len=5, fold_dir=(0.3, 1), bias=-0.05)
    c.stroke(scarf_b, [(36, 31, 3), (27, 35, 3.5), (18, 34, 3), (10, 39, 2.5), (4, 38, 1.5)])
    c.stroke(scarf_b, [(36, 33, 2.5), (27, 41, 3), (19, 44, 2.5), (13, 49, 1.5)])
    # Far arm, holding a coil of rope with an iron shackle: he takes captives.
    arm_f = c.part(NAVY, 4, folds=0.4, bias=-0.2)
    c.stroke(arm_f, [(33, 34, 5), (27, 44, 4.5), (22, 53, 4)])
    for i, (x, y) in enumerate(((8, 54), (10, 56), (12, 55))):
        ring = c.part(ROPE, 1.5, folds=0.8, fold_len=3, fold_dir=(1, 1), bias=0.1 * i)
        c.ellipse(ring, (x, y, 17, 20), 3)
    rope_end = c.part(ROPE, 1.4, folds=0.8, fold_len=3, fold_dir=(1, 1))
    c.stroke(rope_end, [(14, 74, 1.4), (12, 79, 1.4), (13, 82, 1.2)])
    shackle = c.part(IRON, 1.5, kind="metal")
    c.ellipse(shackle, (7, 81, 11, 8), 2)
    c.rect(shackle, (11, 80, 3, 3))
    glove_f = c.part(LEATHER, 3, kind="leather")
    c.ellipse(glove_f, (17, 51, 9, 8))
    # Legs: wool trousers, fur-cuffed boots bound with straps.
    leg_b = c.part(WOOL, 4.5, folds=0.5, bias=-0.15)
    c.stroke(leg_b, [(38, 60, 5.5), (32, 72, 4.8), (27, 83, 4.2)])
    boot_b = c.part(LEATHER, 3.5, kind="leather", bias=-0.1)
    c.poly(boot_b, [(21, 80), (32, 80), (33, 89), (35, 93), (13, 93), (14, 89), (21, 87)])
    leg_f = c.part(WOOL, 4.5, folds=0.5)
    c.stroke(leg_f, [(48, 60, 6), (56, 71, 5.2), (60, 82, 4.6)])
    boot_f = c.part(LEATHER, 3.5, kind="leather")
    c.poly(boot_f, [(54, 80), (65, 80), (66, 87), (74, 89), (75, 93), (53, 93)])
    cuff = c.part(FUR, 2.5, kind="fur")
    c.ellipse(cuff, (18, 77, 17, 6))
    c.ellipse(cuff, (52, 77, 16, 6))
    # Coat skirt, split at the front.
    skirt = c.part(NAVY, 5, folds=1.2, fold_len=7, fold_dir=(1, 0.1))
    c.poly(skirt, [(30, 50), (55, 50), (63, 73), (56, 76), (50, 66), (45, 62), (38, 72), (24, 76), (25, 62)])
    coat = c.part(NAVY, 6, folds=0.5, fold_len=9, fold_dir=(1, -0.3))
    c.poly(coat, [(30, 29), (53, 29), (57, 40), (55, 54), (30, 54), (28, 41)])
    belt = c.part(LEATHER, 2, kind="leather")
    c.poly(belt, [(28, 50), (56, 49), (57, 55), (28, 56)])
    strap = c.part(LEATHER, 1.5, kind="leather", bias=0.05)
    c.stroke(strap, [(31, 31, 2), (43, 41, 2), (53, 50, 2)])
    buckle = c.part(BRASS, 1.5, kind="metal")
    c.rect(buckle, (44, 49, 6, 7))
    # Fur mantle over the shoulders.
    mantle = c.part(FUR, 4, kind="fur")
    c.ellipse(mantle, (24, 23, 36, 14))
    c.tufts(mantle, 26, 58, 35, 4, 3, lean=-0.2)
    # Head: weathered, stubbled, scowling, under a fur hat with ear flaps.
    face = c.part(SKIN, 4, kind="skin")
    c.poly(face, [(38, 11), (50, 11), (53, 16), (57, 21), (54, 23), (53, 28), (47, 31), (38, 30), (36, 20)])
    beard = c.part(STUBBLE, 2.5, kind="fur")
    c.poly(beard, [(41, 24), (47, 26), (53, 25), (53, 28), (47, 32), (39, 31)])
    hat = c.part(BEAR, 5, kind="fur", bias=0.05)
    c.poly(hat, [(32, 13), (32, 7), (36, 3), (44, 1), (51, 3), (55, 8), (55, 13)])
    band = c.part(FUR, 2.5, kind="fur", bias=0.05)
    c.poly(band, [(31, 10), (55, 10), (56, 15), (31, 15)])
    flap = c.part(BEAR, 2.5, kind="fur", bias=-0.1)
    c.poly(flap, [(33, 14), (40, 14), (41, 23), (37, 26), (33, 21)])
    # Near arm and the cutlass.
    with c.swing((52, 33)):
        blade = c.part(STEEL, 1.6, kind="metal", line=False)
        c.poly(blade, [(69, 42), (72, 34), (76, 26), (80, 18), (83, 11), (86, 5), (88, 9), (87, 14),
                       (84, 21), (80, 29), (76, 37), (73, 44)])
        arm_n = c.part(NAVY, 4.5, folds=0.5)
        c.stroke(arm_n, [(52, 33, 5.5), (59, 41, 5), (64, 45, 4.5)])
        cuff_n = c.part(FUR, 2.5, kind="fur")
        c.ellipse(cuff_n, (60, 40, 7, 10))
        guard = c.part(BRASS, 1.5, kind="metal")
        c.poly(guard, [(64, 41), (77, 44), (76, 47), (64, 44)])
        c.ellipse(guard, (64, 46, 10, 8), 2)
        glove = c.part(LEATHER, 2.5, kind="leather")
        c.ellipse(glove, (65, 41, 8, 8))

    # Cast shadows and details.
    c.shade([(36, 15), (56, 15), (57, 18), (36, 19)], -1)       # under the brim
    c.shade([(30, 29), (56, 29), (56, 33), (30, 33)], -1)       # under the mantle
    c.shade([(28, 56), (58, 56), (58, 59), (28, 59)], -1)       # under the belt
    c.line((45, 16), (51, 18), (34, 18, 26))                    # scowling brow
    c.px(48, 19, (150, 144, 136))
    c.px(49, 19, (24, 14, 24))
    c.px(50, 19, (24, 14, 24))
    c.line((42, 19), (44, 24), SKIN[1])                         # an old scar
    c.line((50, 27), (53, 27), (44, 28, 34))                    # a hard, thin mouth
    c.shade([(44, 20), (52, 20), (52, 22), (44, 22)], -1)       # hollow under the brow
    c.px(39, 25, BRASS[4])                                      # gold earring
    c.px(39, 26, BRASS[2])
    with c.swing((52, 33)):
        c.line((72, 40), (85, 9), STEEL[4])                         # light along the back of the blade
    c.line((56, 83), (65, 85), LEATHER[0])                      # boot bindings
    c.line((55, 87), (67, 89), LEATHER[0])
    c.line((16, 84), (31, 83), LEATHER[0])
    c.line((15, 88), (32, 88), LEATHER[0])
    for x, y in ((59, 23), (61, 22), (60, 25), (62, 24), (64, 21), (63, 23), (66, 23)):
        c.mist(x, y, (124, 134, 156))                        # breath in the cold
    return _finish(c)


# ---------------------------------------------------------------- Pirate Brute
def _brute(pose):
    c = Canvas(SIZE, SIZE, "brute", pose)
    # The chain he drags along for captives, with a shackle at the end.
    chain = c.part(IRON, 1.4, kind="metal")
    for i in range(6):
        y = 60 + i * 5
        if i % 2:
            c.ellipse(chain, (13, y, 4, 6), 1)
        else:
            c.ellipse(chain, (12, y, 6, 5), 1)
    c.ellipse(chain, (8, 88, 12, 6), 2)
    arm_f = c.part(QUILT, 6, folds=0.6, fold_len=5, fold_dir=(0.2, 1), bias=-0.2)
    c.stroke(arm_f, [(28, 34, 8), (21, 47, 7), (18, 56, 6)])
    fist_f = c.part(SKIN, 3.5, kind="skin", bias=-0.1)
    c.ellipse(fist_f, (11, 54, 11, 10))
    bracer_f = c.part(LEATHER, 3, kind="leather", bias=-0.1)
    c.stroke(bracer_f, [(21, 45, 6.2), (18, 53, 6)])
    # Legs, boots.
    leg_b = c.part(WOOL, 6, folds=0.5, bias=-0.15)
    c.stroke(leg_b, [(36, 64, 8), (31, 77, 7), (28, 85, 6.5)])
    boot_b = c.part(LEATHER, 4, kind="leather", bias=-0.1)
    c.poly(boot_b, [(20, 82), (36, 82), (37, 93), (13, 93), (14, 88)])
    leg_f = c.part(WOOL, 6, folds=0.5)
    c.stroke(leg_f, [(54, 64, 8.5), (60, 77, 7.5), (62, 85, 7)])
    boot_f = c.part(LEATHER, 4, kind="leather")
    c.poly(boot_f, [(54, 82), (70, 82), (71, 87), (79, 89), (80, 93), (52, 93)])
    cuff = c.part(BEAR, 3, kind="fur")
    c.ellipse(cuff, (17, 79, 22, 7))
    c.ellipse(cuff, (52, 79, 21, 7))
    # Barrel body in a quilted gambeson.
    body = c.part(QUILT, 11)
    c.ellipse(body, (24, 32, 48, 40))
    c.poly(body, [(28, 60), (68, 58), (70, 70), (26, 72)])
    belt = c.part(LEATHER, 2.5, kind="leather")
    c.poly(belt, [(24, 58), (70, 55), (71, 63), (25, 66)])
    buckle = c.part(IRON, 2, kind="metal")
    c.rect(buckle, (48, 55, 9, 9))
    # Bearskin mantle, the bear's head worn as a hood.
    pelt = c.part(BEAR, 6, kind="fur")
    c.ellipse(pelt, (16, 18, 62, 26))
    c.tufts(pelt, 18, 76, 40, 6, 3, lean=-0.3)
    c.poly(pelt, [(22, 26), (34, 30), (26, 52), (18, 56), (14, 46)])  # the pelt falls down his back
    c.tufts(pelt, 12, 26, 52, 5, 3)
    # Head.
    face = c.part(SKIN, 4, kind="skin")
    c.poly(face, [(45, 13), (60, 13), (63, 18), (66, 22), (63, 24), (62, 28), (47, 31), (44, 21)])
    beard = c.part(GINGER, 3.5, kind="fur", folds=0.7, fold_len=3, fold_dir=(1, 0.1))
    c.poly(beard, [(46, 23), (52, 26), (62, 25), (64, 29), (62, 37), (58, 45), (53, 41), (48, 35), (45, 29)])
    braid = c.part(GINGER, 2, folds=0.8, fold_len=3, fold_dir=(0.3, 1))
    c.stroke(braid, [(57, 41, 2.5), (56, 49, 2), (57, 54, 1.6)])
    bead = c.part(IRON, 1.2, kind="metal")
    c.ellipse(bead, (54, 53, 6, 4))
    ears = c.part(BEAR, 2.5, kind="fur", bias=0.1)
    c.ellipse(ears, (38, 1, 8, 8))
    c.ellipse(ears, (49, 0, 8, 8))
    bearhead = c.part(BEAR, 5, kind="fur", bias=0.08)
    c.poly(bearhead, [(41, 18), (38, 10), (42, 5), (50, 3), (58, 4), (64, 7), (66, 12), (64, 17), (44, 19)])
    snout = c.part(BEAR, 2.5, kind="fur", bias=0.15)
    c.poly(snout, [(61, 8), (69, 9), (73, 12), (73, 15), (69, 17), (62, 16)])
    fangs = c.part(BONE, 1, kind="skin", line=False, bias=0.2)
    c.poly(fangs, [(63, 16), (65, 16), (64, 19)])
    c.poly(fangs, [(68, 16), (70, 16), (69, 19)])
    # The great axe: haft held in the near fist, bearded blade facing the party.
    with c.swing((64, 32), 0.8):
        haft = c.part(WOOD, 2, kind="leather")
        c.stroke(haft, [(66, 86, 2.2), (75, 50, 2.2), (82, 14, 2)])
        axe = c.part(IRON, 3, kind="metal", line=False)
        c.poly(axe, [(80, 11), (86, 6), (93, 3), (94, 14), (94, 28), (92, 36), (86, 30), (84, 22), (80, 20)])
        c.poly(axe, [(81, 13), (74, 14), (72, 18), (81, 18)])  # back spike
        edge = c.part(STEEL, 1.2, kind="metal", line=False, bias=0.3)
        c.poly(edge, [(93, 3), (95, 3), (95, 30), (92, 37), (92, 34), (93, 28)])
        arm_n = c.part(QUILT, 6.5, folds=0.6, fold_len=5, fold_dir=(0.2, 1))
        c.stroke(arm_n, [(64, 32, 9), (71, 42, 8), (73, 50, 7)])
        shoulder = c.part(BEAR, 5, kind="fur", bias=0.05)
        c.ellipse(shoulder, (60, 27, 18, 12))
        c.tufts(shoulder, 61, 77, 37, 4, 3, lean=0.2)
        bracer = c.part(LEATHER, 3, kind="leather")
        c.stroke(bracer, [(71, 42, 6.8), (73, 50, 6.6)])
        fist = c.part(SKIN, 3.5, kind="skin")
        c.ellipse(fist, (69, 50, 12, 11))

    c.shade([(45, 17), (66, 17), (64, 21), (45, 22)], -1)       # the bear's brow
    c.shade([(24, 42), (76, 42), (74, 47), (26, 47)], -1)       # under the pelt
    c.shade([(25, 66), (71, 63), (70, 69), (26, 71)], -1)       # under the belt
    for y in range(48, 58, 4):                                  # quilting seams
        c.line((30, y), (66, y - 1), QUILT[1])
    for x in range(34, 66, 8):
        c.line((x, 46), (x + 1, 56), QUILT[1])
    # Eyes deep under the bear's brow, glinting.
    c.line((53, 20), (60, 21), (30, 16, 26))
    c.px(57, 22, (150, 144, 136))
    c.px(58, 22, (20, 12, 20))
    c.px(59, 22, (20, 12, 20))
    c.line((52, 23), (49, 29), SKIN[1])                         # an old scar
    c.px(61, 9, (150, 122, 74))                                 # the bear's glass eye
    c.px(60, 9, (20, 12, 20))
    c.px(72, 12, (16, 10, 16))                                  # its nose
    c.px(73, 13, (16, 10, 16))
    with c.swing((64, 32), 0.8):
        for y in (52, 54, 56):                                      # fingers on the haft
            c.line((71, y), (79, y - 1), SKIN[1])
        c.line((94, 5), (94, 27), STEEL[4])
    for x, y in ((50, 57), (55, 57), (50, 62), (55, 62)):
        c.px(x, y, IRON[4])
    for x, y in ((70, 20), (72, 21), (71, 19), (74, 20), (73, 22), (76, 21)):
        c.mist(x, y, (124, 134, 156))                        # breath like a bull's
    return _finish(c)


# ---------------------------------------------------------------- Crusada Aicra
def _aicra(pose):
    c = Canvas(SIZE, SIZE, "aicra", pose)
    snath = c.part(EBONY, 1.8, kind="leather", bias=-0.2)
    with c.swing((48, 54), 0.5):
        c.stroke(snath, [(72, 90, 2), (18, 8, 2)])  # behind the cloak, emerging at the top
    # Ragged cloak: no body inside, only the shape it keeps.
    cloak = c.part(CLOAK, 9, folds=1.5, fold_len=8, fold_dir=(1, -0.2), amb=0.05)
    hem = [(66, 74), (63, 82), (60, 76), (56, 86), (52, 78), (47, 88), (43, 79), (38, 86),
           (34, 77), (28, 84), (25, 75), (18, 80), (16, 71), (8, 74), (10, 64), (3, 66)]
    c.poly(cloak, [(32, 28), (56, 28), (62, 42), (66, 56), (68, 66)] + hem + [(12, 52), (22, 38)])
    lining = c.part(SHROUD, 4, folds=1.0, fold_len=5, amb=0.0)
    c.poly(lining, [(50, 40), (58, 42), (61, 58), (63, 72), (60, 76), (56, 84), (52, 77), (47, 85), (46, 60)])
    # Capelet over the shoulders with torn points.
    cape = c.part(CLOAK, 5, folds=1.0, fold_len=5, fold_dir=(1, -0.1), bias=0.08, amb=0.05)
    c.poly(cape, [(28, 26), (58, 26), (66, 38), (64, 46), (59, 42), (56, 49), (51, 43), (46, 51),
                  (41, 43), (35, 50), (31, 42), (24, 48), (22, 38)])
    # Far sleeve reaching across to grip the snath.
    sleeve_f = c.part(CLOAK, 4, folds=0.8, fold_len=4, fold_dir=(1, 0.4), bias=-0.2, amb=0.03)
    c.poly(sleeve_f, [(26, 36), (34, 38), (46, 52), (52, 60), (46, 66), (38, 58), (28, 48)])
    # Hood, peaked, leaning toward the party.
    hood = c.part(CLOAK, 6, folds=0.6, fold_len=5, fold_dir=(1, 0.5), bias=0.1, amb=0.05)
    c.poly(hood, [(28, 30), (28, 20), (33, 13), (40, 9), (46, 7), (48, 9), (56, 12), (62, 19),
                  (64, 28), (58, 35), (34, 35)])
    face = c.part(SHROUD, 3, line=False, bias=-0.5, amb=0.0, dither=False)
    c.poly(face, [(46, 16), (54, 14), (61, 20), (62, 29), (57, 33), (49, 32), (45, 25)])
    # Near sleeve, bell-mouthed, nothing inside it.
    sleeve_n = c.part(CLOAK, 5, folds=0.8, fold_len=4, fold_dir=(0.3, 1), amb=0.05)
    c.poly(sleeve_n, [(52, 32), (60, 33), (64, 44), (66, 56), (54, 58), (52, 46)])
    hollow = c.part(SHROUD, 1.5, line=False, bias=-0.6, amb=0.0, dither=False)
    c.ellipse(hollow, (54, 53, 11, 6))
    c.ellipse(hollow, (43, 60, 9, 6))
    snath_f = c.part(EBONY, 1.8, kind="leather")
    with c.swing((48, 54), 0.5):
        c.stroke(snath_f, [(72, 90, 2), (46, 50, 2)])  # the snath in front, below the sleeves
    ring = c.part(BONE, 1.2, kind="metal", line=False)
    with c.swing((48, 54), 0.5):
        for t in (0.12, 0.17, 0.85, 0.9):
            x, y = 72 + (18 - 72) * t, 90 + (8 - 90) * t
            c.stroke(ring, [(x - 1, y - 1, 2.3), (x, y, 2.3)])
    clasp = c.part(BONE, 1.5, kind="metal")
    c.ellipse(clasp, (44, 33, 7, 6))
    # The blade, a long crescent over the hood, its point toward the party.
    blade = c.part(BLOODSTEEL, 2.5, kind="metal", line=False)
    with c.swing((48, 54), 0.5):
        c.poly(blade, [(16, 7), (24, 3), (34, 1), (46, 0), (58, 1), (68, 4), (77, 9), (84, 15), (89, 23),
                       (82, 18), (74, 13), (64, 9), (54, 7), (42, 7), (32, 8), (24, 11), (18, 12)])
        tang = c.part(IRON, 1.5, kind="metal")
        c.poly(tang, [(14, 5), (21, 5), (22, 12), (15, 13)])

    for x, y in ((50, 21), (51, 21), (56, 21), (57, 21)):
        c.px(x, y, (226, 92, 64))
    for x, y in ((49, 20), (52, 22), (55, 20), (58, 22), (49, 21), (58, 21)):
        c.px(x, y, (150, 24, 32))
    for x, y in ((48, 20), (53, 23), (54, 20), (59, 23), (51, 24), (56, 24)):
        c.px(x, y, (70, 10, 22))
    with c.swing((48, 54), 0.5):
        c.line((30, 2), (60, 2), BLOODSTEEL[4])                    # a thin cold glint on the blade
    for x, y in ((47, 19), (52, 19), (55, 19), (60, 20), (48, 23), (53, 25), (57, 24), (59, 23),
                 (50, 26), (55, 27), (46, 21), (61, 22)):
        c.px(x, y, (34, 6, 16))                                # the faint glow in the empty hood
    with c.swing((48, 54), 0.5):
        for x, y in ((88, 25), (88, 27), (88, 29), (88, 31)):
            c.mist(x, y, (128, 16, 28))                         # blood running off the point
        c.mist(88, 33, (84, 10, 22))
    for x, y in ((53, 50), (56, 60), (52, 68), (58, 70), (54, 78), (50, 62)):
        c.px(x, y, (104, 16, 26))                              # embers in the hollow
    rng = rnd("aicra smoke")
    for y in range(76, 95):  # smoke where feet should be
        for x in range(2, 70):
            sx, sy = x + c.dx, y + c.dy
            if (x + y) % 2 == 0 and c.at(sx, sy) == -1 and rng.random() < 0.55 * (1 - (y - 76) / 19):
                if any(c.at(sx, yy) != -1 for yy in range(sy - 7, sy)):
                    c.post[(sx, sy)] = (30, 8, 20) if rng.random() < 0.6 else (52, 12, 26)
    return _finish(c, (12, 4, 14), rim=(96, 30, 44), rim_mix=0.35)


# ---------------------------------------------------------------- Pirate Captain
def _captain(pose):
    c = Canvas(SIZE, SIZE, "captain", pose)
    # Far arm: a boarding hook hangs from his fist.
    arm_f = c.part(GREATCOAT, 5, folds=0.5, bias=-0.2)
    c.stroke(arm_f, [(31, 33, 7), (22, 45, 6), (18, 55, 5)])
    hook = c.part(IRON, 1.5, kind="metal")
    c.stroke(hook, [(16, 57, 1.6), (15, 74, 1.5)])
    c.ellipse(hook, (7, 70, 11, 13), 2)
    c.erase([(5, 69), (13, 69), (12, 77), (5, 78)])
    glove_f = c.part(LEATHER, 3, kind="leather", bias=-0.1)
    c.ellipse(glove_f, (12, 52, 10, 9))
    # High sea boots.
    leg_b = c.part(WOOL, 5, folds=0.4, bias=-0.2)
    c.stroke(leg_b, [(39, 60, 6), (34, 72, 5.4), (30, 82, 5)])
    boot_b = c.part(LEATHER, 4, kind="leather", bias=-0.15)
    c.poly(boot_b, [(24, 71), (39, 72), (37, 89), (39, 93), (18, 93), (19, 89), (25, 87)])
    leg_f = c.part(WOOL, 5, folds=0.4)
    c.stroke(leg_f, [(51, 60, 6.5), (57, 72, 5.6), (60, 82, 5)])
    boot_f = c.part(LEATHER, 4, kind="leather")
    c.poly(boot_f, [(50, 71), (66, 71), (66, 87), (75, 89), (76, 93), (53, 93)])
    fold = c.part(LEATHER, 2, kind="leather", bias=0.12)
    c.poly(fold, [(49, 69), (67, 69), (67, 75), (50, 75)])
    c.poly(fold, [(23, 70), (39, 70), (39, 75), (23, 75)])
    # The greatcoat: long tails blown back, high collar.
    tails = c.part(GREATCOAT, 6, folds=1.3, fold_len=8, fold_dir=(1, 0.12))
    c.poly(tails, [(29, 50), (56, 50), (63, 70), (61, 82), (55, 78), (51, 64), (45, 60), (38, 74), (27, 84),
                   (15, 86), (20, 70)])
    waist = c.part(WOOL, 5, folds=0.4)
    c.poly(waist, [(42, 30), (55, 30), (56, 54), (42, 54)])
    coat = c.part(GREATCOAT, 7, folds=0.5, fold_len=10, fold_dir=(1, -0.2))
    c.poly(coat, [(27, 28), (46, 27), (44, 42), (46, 56), (28, 56), (25, 40)])
    lapel = c.part(GREATCOAT, 3, bias=0.12)
    c.poly(lapel, [(52, 28), (58, 30), (60, 42), (57, 55), (53, 55), (54, 42)])
    sash = c.part(RED, 2.5, folds=0.8, fold_len=4, fold_dir=(0.2, 1), bias=0.05)
    c.poly(sash, [(27, 50), (58, 49), (58, 57), (27, 58)])
    c.stroke(sash, [(34, 56, 3), (31, 66, 2.6), (32, 75, 1.4)])
    collar = c.part(FUR, 4, kind="fur")
    c.ellipse(collar, (24, 21, 37, 13))
    c.tufts(collar, 26, 59, 32, 4, 3, lean=-0.2)
    # Head: gaunt, one eye, an iron-grey beard, a broad black hat.
    face = c.part(SKIN, 4, kind="skin", bias=-0.04)
    c.poly(face, [(38, 11), (52, 11), (54, 16), (58, 20), (55, 23), (54, 28), (47, 31), (38, 30), (36, 20)])
    beard = c.part(WOOL, 3, kind="fur", folds=0.5, fold_len=3, fold_dir=(1, 0.1), bias=0.16)
    c.poly(beard, [(38, 20), (42, 23), (47, 25), (55, 24), (57, 29), (54, 38), (49, 42), (43, 36), (38, 30)])
    crown = c.part(EBONY, 5, kind="leather", bias=0.05)
    c.poly(crown, [(35, 11), (36, 3), (42, 0), (50, 1), (55, 5), (55, 11)])
    brim = c.part(EBONY, 2.5, kind="leather", bias=0.12)
    c.poly(brim, [(25, 6), (30, 9), (44, 10), (58, 9), (65, 11), (60, 15), (44, 16), (31, 14)])
    # The heavy cutlass, raised.
    with c.swing((55, 33)):
        blade = c.part(STEEL, 1.8, kind="metal", line=False)
        c.poly(blade, [(68, 41), (70, 32), (73, 22), (77, 12), (82, 3), (89, 1), (90, 8), (87, 17), (82, 27),
                       (77, 36), (74, 43)])
        arm_n = c.part(GREATCOAT, 5.5, folds=0.5)
        c.stroke(arm_n, [(55, 33, 7), (62, 42, 6), (66, 46, 5)])
        cuff = c.part(BRASS, 2, kind="cloth", bias=-0.1)
        c.stroke(cuff, [(64, 42, 5.4), (66, 46, 5.4)])
        guard = c.part(BRASS, 1.5, kind="metal")
        c.poly(guard, [(63, 40), (78, 43), (77, 47), (63, 44)])
        c.ellipse(guard, (64, 45, 12, 9), 2)
        glove = c.part(LEATHER, 2.5, kind="leather")
        c.ellipse(glove, (65, 41, 9, 9))

    c.shade([(36, 15), (60, 15), (59, 19), (36, 19)], -1)       # under the brim
    c.shade([(27, 29), (58, 29), (58, 34), (27, 34)], -1)       # under the collar
    c.shade([(27, 57), (59, 56), (60, 61), (27, 62)], -1)       # under the sash
    c.line((46, 17), (55, 20), (14, 10, 16))                    # the eyepatch and its cord
    c.line((38, 14), (46, 17), (14, 10, 16))
    for y in (18, 19, 20):
        c.line((49, y), (52, y), (14, 10, 16))
    c.line((55, 18), (56, 18), (150, 144, 136))                 # the one good eye
    c.px(56, 18, (24, 14, 24))
    c.line((41, 20), (43, 26), SKIN[1])
    c.px(38, 24, BRASS[4])
    for y in (33, 39, 45):                                      # brass buttons down the coat
        c.px(56, y, BRASS[4])
        c.px(56, y + 1, BRASS[1])
    c.line((33, 8), (56, 9), BRASS[2])                          # a tarnished hatband
    with c.swing((55, 33)):
        c.line((71, 38), (83, 5), STEEL[4])
        c.line((80, 24), (83, 23), STEEL[0])                        # notches in the edge
        c.line((84, 16), (86, 15), STEEL[0])
    return _finish(c)


# ---------------------------------------------------------------- Daniel Danska
def _daniel(pose):
    """The blacksmith, sparring: tall and heavy in the shoulder, a blunt practice blade up between you."""
    c = Canvas(SIZE, SIZE, "daniel", pose)
    # Far arm hanging ready, the sleeve rolled to the elbow.
    fore_f = c.part(FAIR, 4.5, kind="skin", bias=-0.12)
    c.stroke(fore_f, [(23, 42, 5), (20, 52, 4.4), (20, 57, 3.6)])
    c.poly(fore_f, [(16, 56), (23, 56), (25, 61), (23, 67), (18, 67), (15, 62)])
    leg_b = c.part(WOOL, 5, folds=0.5, bias=-0.1)
    c.stroke(leg_b, [(40, 58, 7.5), (37, 72, 6.2), (34, 84, 5.2)])
    boot_b = c.part(LEATHER, 4, kind="leather", bias=-0.1)
    c.poly(boot_b, [(29, 79), (40, 79), (39, 87), (40, 93), (23, 93), (24, 89), (29, 87)])
    leg_f = c.part(WOOL, 5, folds=0.5)
    c.stroke(leg_f, [(54, 58, 7.5), (58, 72, 6.4), (60, 84, 5.4)])
    boot_f = c.part(LEATHER, 4, kind="leather")
    c.poly(boot_f, [(54, 79), (66, 79), (66, 87), (73, 89), (74, 93), (54, 93)])
    neck = c.part(FAIR, 4, kind="skin", bias=-0.2)
    c.poly(neck, [(41, 10), (56, 10), (58, 27), (39, 27)])
    # One broad mass from shoulder to shoulder, so neither arm looks stuck on.
    body = c.part(SMOCK, 8, folds=0.5, fold_len=11, fold_dir=(1, -0.2))
    c.poly(body, [(39, 21), (48, 27), (57, 21), (63, 24), (66, 29), (66, 38), (63, 46), (62, 60), (34, 60), (32, 46),
                  (27, 47), (18, 43), (21, 32), (26, 26)])
    apron = c.part(APRON, 7, kind="leather", folds=0.3, fold_len=14, fold_dir=(1, 0.1))
    c.poly(apron, [(39, 32), (58, 32), (60, 44), (62, 54), (64, 68), (51, 71), (36, 69), (34, 54), (37, 44)])
    strap = c.part(LEATHER, 1.6, kind="leather")
    c.stroke(strap, [(40, 33, 1.5), (36, 23, 1.5)])
    c.stroke(strap, [(57, 33, 1.5), (60, 23, 1.5)])
    belt = c.part(LEATHER, 2, kind="leather", bias=0.06)
    c.poly(belt, [(34, 51), (62, 51), (63, 55), (34, 56)])
    # Head: turned a little to the right, both eyes well inside the face. Cropped hair, full beard.
    face = c.part(FAIR, 7, kind="skin", bias=0.04)
    c.poly(face, [(39, -5), (57, -5), (59, 1), (59, 8), (57, 15), (41, 15), (39, 8)])
    beard = c.part(FLAX, 5, folds=0.35, fold_len=3.5, fold_dir=(1, 0.08), bias=0.02)
    c.poly(beard, [(39, 4), (41, 5), (43, 10), (47, 11), (55, 11), (57, 9), (59, 5), (60, 12), (58, 19), (54, 24),
                   (49, 25), (44, 22), (40, 16)])
    hair = c.part(FLAX, 5, folds=0.4, fold_len=4.5, fold_dir=(0.8, 0.5), bias=0.06)
    c.poly(hair, [(37, 6), (36, -3), (39, -9), (45, -12), (53, -12), (58, -9), (60, -3), (59, 3), (57, -2), (53, -4),
                  (47, -3), (42, -2), (41, 3), (40, 6)])
    ear = c.part(FAIR, 2, kind="skin")
    c.ellipse(ear, (36, 2, 5, 8))

    with c.swing((63, 31)):
        blade = c.part(IRON, 1.8, kind="metal", line=False, bias=0.16)
        c.poly(blade, [(80, 28), (84, 30), (100, -3), (101, -10), (97, -6)])
        hilt = c.part(LEATHER, 1.6, kind="leather")
        c.stroke(hilt, [(75, 43, 1.8), (81, 31, 1.8)])
        fore_n = c.part(FAIR, 4.5, kind="skin")
        c.stroke(fore_n, [(67, 47, 5), (73, 43, 4.6), (77, 38, 4)])
        arm_n = c.part(SMOCK, 9, folds=0.4, fold_len=9, bias=-0.04)
        c.stroke(arm_n, [(63, 31, 6.6), (65, 38, 6.4), (67, 45, 6)])
        guard = c.part(IRON, 1.5, kind="metal", bias=0.15)
        c.stroke(guard, [(76, 26, 1.7), (88, 32, 1.7)])
        fist = c.part(FAIR, 3, kind="skin", bias=0.04)
        c.poly(fist, [(74, 32), (80, 30), (84, 34), (83, 39), (77, 42), (72, 38)])
        c.line((81, 27), (97, -4), IRON[4])
        for y in (33, 36, 39):                                  # fingers round the grip
            c.line((79, y), (82, y + 1), FAIR[1])

    c.shade([(40, 21), (58, 21), (57, 27), (42, 27)], -1)       # his beard's shadow on his collar
    c.shade([(34, 57), (63, 56), (63, 59), (34, 60)], -1)       # and the belt's on the apron
    # The face, pixel by pixel: nothing brighter than the whites of his eyes.
    dark, iris, white = (34, 26, 32), (62, 84, 104), (204, 198, 186)
    c.line((44, 1), (49, 2), FLAX[1])                           # brows, a little drawn together
    c.line((44, 2), (49, 3), FLAX[0])
    c.line((53, 2), (57, 1), FLAX[1])
    c.line((53, 3), (57, 2), FLAX[0])
    for x, colors in ((45, (white, iris, dark, white)), (53, (white, iris, dark))):
        for i, color in enumerate(colors):
            c.px(x + i, 4, color)
            c.px(x + i, 5, color)
        c.line((x, 6), (x + len(colors) - 1, 6), FAIR[2])
    for y, x0, x1, tone in ((7, 43, 51, 3), (8, 43, 50, 3), (9, 44, 50, 3), (10, 45, 56, 2),
                            (7, 53, 57, 2), (8, 53, 57, 2), (9, 53, 56, 2)):
        c.line((x0, y), (x1, y), FAIR[tone])                    # cheeks
    c.line((51, 4), (51, 8), FAIR[3])                           # the nose, its shaded side and tip
    c.line((52, 4), (52, 7), FAIR[2])
    c.line((50, 8), (51, 8), FAIR[4])
    c.line((49, 9), (53, 9), FAIR[1])
    c.line((46, 11), (57, 11), FLAX[4])                         # moustache, mouth, lower lip
    c.line((45, 12), (58, 12), FLAX[3])
    c.line((49, 14), (55, 14), (62, 36, 38))
    c.line((50, 15), (54, 15), FAIR[2])
    c.line((38, 5), (38, 7), FAIR[1])
    for x, y in ((46, 42), (53, 46), (45, 60), (56, 63), (42, 65)):
        c.line((x, y), (x + 2, y + 1), APRON[1])                # scorch marks
    c.line((50, 57), (51, 68), APRON[1])
    for x in (18, 21):
        c.line((x, 62), (x, 65), FAIR[1])
    return _finish(c, rim=(150, 84, 48), rim_mix=0.35)


GREY_HAIR = [(38, 38, 48), (74, 74, 84), (112, 112, 122), (150, 150, 158), (190, 188, 188)]
MANTLE = [(16, 14, 20), (34, 30, 34), (54, 49, 50), (78, 71, 68), (104, 96, 88)]
JERKIN = [(14, 18, 24), (26, 32, 36), (42, 50, 50), (60, 70, 66), (84, 94, 86)]


def _vithia(pose):
    """The Guide at practice: tall, gaunt and still, with nothing in his hand but a stick."""
    c = Canvas(SIZE, SIZE, "vithia", pose)
    cloak = c.part(MANTLE, 8, folds=1.2, fold_len=8, fold_dir=(1, -0.15), bias=-0.12)
    c.poly(cloak, [(34, 20), (56, 20), (60, 40), (56, 62), (50, 84), (40, 78), (30, 88), (22, 78), (12, 82), (20, 56),
                   (26, 34)])
    arm_f = c.part(JERKIN, 4, folds=0.4, bias=-0.15)
    c.stroke(arm_f, [(32, 28, 5), (25, 40, 4.4), (28, 51, 3.8)])
    hand_f = c.part(FAIR, 2.5, kind="skin", bias=-0.1)
    c.ellipse(hand_f, (26, 49, 7, 8))
    leg_b = c.part(WOOL, 4, folds=0.4, bias=-0.15)
    c.stroke(leg_b, [(40, 56, 5.6), (36, 70, 4.8), (32, 82, 4.2)])
    boot_b = c.part(LEATHER, 4, kind="leather", bias=-0.1)
    c.poly(boot_b, [(27, 73), (38, 73), (37, 88), (39, 93), (22, 93), (24, 88)])
    leg_f = c.part(WOOL, 4, folds=0.4)
    c.stroke(leg_f, [(50, 56, 5.6), (56, 70, 4.8), (58, 82, 4.2)])
    boot_f = c.part(LEATHER, 4, kind="leather")
    c.poly(boot_f, [(52, 73), (63, 73), (63, 87), (70, 90), (71, 93), (52, 93)])
    body = c.part(JERKIN, 7, folds=0.5, fold_len=10, fold_dir=(1, -0.2))
    c.poly(body, [(34, 22), (45, 26), (56, 22), (61, 27), (60, 42), (57, 52), (60, 66), (47, 69), (34, 66), (36, 50),
                  (32, 38), (31, 27)])
    belt = c.part(LEATHER, 2, kind="leather", bias=0.08)
    c.poly(belt, [(35, 49), (58, 49), (58, 53), (35, 54)])
    buckle = c.part(BRASS, 1.2, kind="metal")
    c.ellipse(buckle, (46, 48, 6, 6))
    neck = c.part(FAIR, 3, kind="skin", bias=-0.25)
    c.poly(neck, [(42, 13), (52, 13), (53, 26), (41, 26)])
    mane = c.part(GREY_HAIR, 6, folds=1.0, fold_len=4, fold_dir=(1, 0.1), bias=-0.12)
    c.poly(mane, [(36, -6), (42, -13), (52, -14), (58, -8), (58, 0), (46, 4), (44, 16), (42, 32), (36, 38), (30, 30),
                  (28, 14), (31, 2)])
    face = c.part(FAIR, 6, kind="skin", bias=0.02)
    c.poly(face, [(42, -6), (56, -6), (58, 2), (57, 9), (52, 17), (47, 16), (42, 8)])
    ear = c.part(FAIR, 1.6, kind="skin", bias=0.08)
    c.poly(ear, [(42, 7), (38, 5), (29, -5), (40, 0)])
    fringe = c.part(GREY_HAIR, 4, folds=0.9, fold_len=4, fold_dir=(0.8, 0.5), bias=0.06)
    c.poly(fringe, [(38, 4), (37, -6), (43, -13), (52, -14), (58, -9), (59, -2), (54, -5), (47, -4), (43, 0), (42, 5)])

    with c.swing((60, 30)):
        stick = c.part(WOOD, 1.8)
        c.stroke(stick, [(74, 44, 1.8), (82, 26, 1.7), (88, 8, 1.6), (97, -14, 1.2)])
        c.stroke(stick, [(88, 8, 1.1), (94, 4, 0.8)])  # the stub of a twig
        arm_n = c.part(JERKIN, 5, folds=0.4, bias=0.03)
        c.stroke(arm_n, [(58, 29, 5.4), (64, 40, 4.8), (72, 41, 4)])
        cuff = c.part(LEATHER, 2, kind="leather")
        c.stroke(cuff, [(69, 41, 4.2), (72, 40, 4.2)])
        fist = c.part(FAIR, 2.6, kind="skin", bias=0.05)
        c.poly(fist, [(72, 36), (77, 34), (81, 37), (80, 42), (75, 45), (71, 42)])
        for y in (37, 39, 41):
            c.line((77, y), (80, y + 1), FAIR[1])

    dark, gold = (30, 24, 30), (214, 164, 58)
    for x0, x1 in ((45, 49), (52, 56)):  # drawn brows, golden eyes
        c.line((x0, 0), (x1, 1 if x0 == 45 else 0), GREY_HAIR[1])
        c.line((x0, 3), (x1 - 1, 3), dark)
        c.px(x0 + 1, 4, (206, 198, 186))
        c.px(x0 + 2, 4, gold)
        c.px(x0 + 3, 4, dark)
    c.line((51, 3), (52, 8), FAIR[2])
    c.line((51, 9), (53, 9), FAIR[1])
    c.line((44, 8), (46, 12), FAIR[2])  # hollow cheeks
    c.line((48, 12), (54, 12), (86, 50, 48))
    return _finish(c)


# ---------------------------------------------------------------- Wild animals
def _claws(c, x, y, reach=4):
    for i in range(4):
        c.line((x + i * 3, y), (x + i * 3 + reach, y + 3), BONE[4])


# The wolf's bones in each pose. Spine: rump, hips, loin, ribs, withers, neck, skull. Legs: two joints, then the paw.
WOLF = {
    "idle": dict(spine=[(11, 50), (20, 49), (35, 49), (49, 49), (62, 46), (73, 42), (83, 39)], tilt=0.1, gape=4,
                 hind=[(29, 66), (17, 77), (20, 88)], hind_far=[(39, 66), (29, 77), (32, 88)],
                 fore=[(59, 67), (62, 79), (63, 88)], fore_far=[(68, 66), (73, 78), (75, 88)],
                 tail=[(9, 47), (1, 54), (-4, 64), (-7, 76)]),
    "breathe": dict(spine=[(11, 51), (20, 50), (35, 50), (49, 50), (62, 47), (73, 44), (83, 41)], tilt=0.12, gape=4,
                    hind=[(29, 67), (17, 77), (20, 88)], hind_far=[(39, 67), (29, 77), (32, 88)],
                    fore=[(59, 68), (62, 79), (63, 88)], fore_far=[(68, 67), (73, 78), (75, 88)],
                    tail=[(9, 48), (1, 55), (-5, 65), (-9, 76)]),
    "windup": dict(spine=[(6, 53), (14, 51), (29, 55), (43, 60), (55, 61), (66, 61), (77, 61)], tilt=0.05, gape=5,
                   hind=[(25, 69), (12, 78), (16, 88)], hind_far=[(35, 69), (24, 78), (28, 88)],
                   fore=[(50, 76), (58, 84), (65, 88)], fore_far=[(61, 76), (70, 83), (77, 88)],
                   tail=[(4, 51), (-6, 50), (-15, 54), (-24, 62)]),
    "strike": dict(spine=[(9, 61), (17, 56), (32, 49), (46, 43), (59, 38), (71, 34), (82, 31)], tilt=0.12, gape=10,
                   hind=[(16, 71), (3, 77), (-6, 87)], hind_far=[(25, 69), (13, 77), (6, 87)],
                   fore=[(67, 53), (79, 55), (90, 57)], fore_far=[(74, 46), (87, 45), (98, 45)],
                   tail=[(7, 58), (-4, 58), (-14, 62), (-24, 70)]),
    "hurt": dict(spine=[(5, 58), (13, 54), (27, 51), (41, 49), (53, 45), (61, 37), (67, 28)], tilt=-0.35, gape=8,
                 hind=[(23, 69), (10, 78), (14, 88)], hind_far=[(33, 69), (23, 78), (27, 88)],
                 fore=[(53, 65), (60, 77), (62, 88)], fore_far=[(62, 60), (72, 68), (79, 77)],
                 tail=[(3, 56), (-3, 65), (-2, 76), (5, 84)]),
}
# How far the fur reaches above and below each point of the spine: a deep chest and a narrow waist.
WOLF_GIRTH = [(4, 5), (9, 10), (8, 8), (10, 13), (13, 15), (12, 12), (8, 8)]


def _curve(pts, steps=6):
    """A smooth line through the points (Catmull-Rom)."""
    ends = [pts[0], *pts, pts[-1]]
    out = []
    for a, b, d, e in zip(ends, ends[1:], ends[2:], ends[3:], strict=False):
        for i in range(steps):
            t = i / steps
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t ** 2
                                    + (3 * q - p - 3 * r + s) * t ** 3)
                             for p, q, r, s in zip(a, b, d, e, strict=True)))
    return [*out, tuple(pts[-1])]


def _wolf(pose):
    """A grey wolf of the snowfields, lean and winter-coated: dark along the back, pale beneath."""
    c = Canvas(SIZE, SIZE, "wolf")
    bones = WOLF[pose]
    rng = rnd("wolf", "coat")

    def fringe(pid, line, length, lean, every=4):
        """Locks of fur along a line, all lying the way `lean` points."""
        for i in range(0, len(line) - 1):
            (x0, y0), (x1, y1) = line[i], line[i + 1]
            n = max(1, round(math.hypot(x1 - x0, y1 - y0) / every))
            for k in range(n):
                x, y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
                reach = length * (0.6 + 0.6 * rng.random())
                ux, uy = (x1 - x0) / 2 / n + 1, (y1 - y0) / 2 / n
                c.poly(pid, [(x - ux, y - uy), (x + ux, y + uy), (x + lean[0] * reach, y + lean[1] * reach)])

    def leg(pid, top, joints, r):
        (kx, ky), (hx, hy), (px, py) = joints
        c.stroke(pid, [(*top, r), (kx, ky, r * 0.62), (hx, hy, 2.9), (px, py - 1, 2.6)])
        c.poly(pid, [(px - 3, py - 3), (px + 2, py - 3), (px + 6, py - 2), (px + 8, py), (px + 8, py + 2),
                     (px + 7, py + 3), (px - 2, py + 3), (px - 3, py + 1)])

    spine = _curve([(*p, *g) for p, g in zip(bones["spine"], WOLF_GIRTH, strict=True)])
    back, under = [], []
    for i, (x, y, up, down) in enumerate(spine):
        (ax, ay, *_), (bx, by, *_) = spine[max(0, i - 1)], spine[min(len(spine) - 1, i + 1)]
        n = math.hypot(bx - ax, by - ay) or 1
        nx, ny = (by - ay) / n, -(bx - ax) / n                   # away from the belly
        back.append((x + nx * up, y + ny * up))
        under.append((x - nx * down, y - ny * down))
    _, hips, _, _, chest, _, (ex, ey) = bones["spine"]

    far = c.part(WOLFSKIN, 4, bias=-0.3)
    leg(far, (hips[0] + 9, hips[1] + 6), bones["hind_far"], 8)
    leg(far, (chest[0] + 7, chest[1] + 9), bones["fore_far"], 7)

    tail = c.part(WOLFSKIN, 5, bias=-0.06, line=False)
    brush = _curve(bones["tail"])
    girth = [2.5 + 4 * math.sin(math.pi * min(1, i / (len(brush) - 1) * 0.94) ** 1.2) for i in range(len(brush))]
    c.stroke(tail, [(*p, r) for p, r in zip(brush, girth, strict=True)])
    dx, dy = brush[-1][0] - brush[-5][0], brush[-1][1] - brush[-5][1]
    n = math.hypot(dx, dy)
    fringe(tail, brush[6:], 8, (dx / n * 0.9 + 0.35, dy / n * 0.9 + 0.2), 3)
    fringe(tail, brush[8:], 8, (dx / n * 0.9 - 0.3, dy / n * 0.9), 3)
    for i in range(2, len(brush) - 1):                           # long hairs, and a dark tip
        (x, y), (x1, y1) = brush[i], brush[i + 1]
        side = (i % 3 - 1) * girth[i] * 0.55
        ux, uy = x1 - x, y1 - y
        n1 = math.hypot(ux, uy) or 1
        x, y, ux, uy = x - uy / n1 * side, y + ux / n1 * side, ux / n1, uy / n1
        c.shade([(x - uy, y + ux), (x + ux * 6, y + uy * 6), (x + uy, y - ux)], -1 if i % 2 else 1)
    tx, ty = brush[-6]
    c.shade([(tx - 9, ty - 9), (tx + 9, ty - 9), (tx + 9, ty + 22), (tx - 16, ty + 22)] if dy > abs(dx)
            else [(tx + 1, ty - 10), (tx + 1, ty + 14), (tx - 24, ty + 20), (tx - 24, ty - 8)], -2)

    # The body is one form, neck, shoulder and haunch together, so nothing looks bolted on.
    body = c.part(WOLFSKIN, 11, line=False)
    c.poly(body, back + under[::-1])
    c.stroke(body, [(hips[0] - 3, hips[1] + 2, 9.5), (hips[0], hips[1] + 1, 10)])   # a round rump
    leg(body, (hips[0] + 1, hips[1] + 5), bones["hind"], 10)
    leg(body, (chest[0] + 1, chest[1] + 8), bones["fore"], 9)
    fringe(body, back[16:-3], 5, (-0.9, -0.55), 4)              # hackles, lying back
    fringe(body, back[2:16], 2.5, (-1, -0.2), 5)
    fringe(body, under[12:26], 4, (-0.7, 0.75), 4)
    fringe(body, under[24:-2], 5, (-0.35, 0.95), 4)              # the thick ruff at its throat
    (kx, ky), (hx, hy), _ = bones["hind"]
    fringe(body, [(hips[0] - 7, hips[1] + 8), ((hx + hips[0] - 4) / 2, (hy + hips[1] + 8) / 2), (hx, hy - 3)], 2.5,
           (-0.8, 0.7), 4)

    # Markings: a dark saddle ending in points, a pale belly, throat and lower leg.
    def saddle(depth, steps):
        edge = [(b[0] + (u[0] - b[0]) * (depth + (0.13 if i % 3 == 0 else 0)),
                 b[1] + (u[1] - b[1]) * (depth + (0.13 if i % 3 == 0 else 0)))
                for i, (b, u) in enumerate(zip(back, under, strict=True))]
        lifted = [(x - 1, y - 7) for x, y in back]
        c.shade(lifted[:-9] + edge[:-9][::-1], steps)            # short of the bend in its neck

    saddle(0.2, -1)
    saddle(0.4, -1)
    pale = []
    for i, (b, u) in enumerate(zip(back, under, strict=True)):
        t = 0.84 if i % 2 else 0.74
        pale.append((b[0] + (u[0] - b[0]) * t, b[1] + (u[1] - b[1]) * t))
    c.shade(pale[10:-2] + [(x, y + 8) for x, y in under[10:-2]][::-1], 1)
    for joints in (bones["hind"], bones["fore"]):
        (ax, ay), (bx, by) = joints[1:]
        c.shade([(ax - 5, ay - 2), (ax + 5, ay - 4), (bx + 11, by - 3), (bx + 11, by + 4), (bx - 5, by + 4)], 1)
    # Where the haunch and the shoulder turn away from the light.
    c.shade([(hips[0] + 11, hips[1] + 3), (kx + 7, ky - 6), (kx + 4, ky + 3), (kx + 9, ky - 1),
             (hips[0] + 15, hips[1] + 6)], -2)
    (wx, wy) = bones["fore"][0]
    c.shade([(chest[0] - 9, chest[1] + 5), (wx - 6, wy - 3), (wx - 3, wy + 1), (wx - 9, wy - 2),
             (chest[0] - 13, chest[1] + 7)], -2)
    for tone in (-1, 1):                                         # single hairs catching the light, or not
        for _ in range(70):
            i = rng.randrange(3, len(back) - 3)
            t = rng.random()
            x, y = back[i][0] + (under[i][0] - back[i][0]) * t, back[i][1] + (under[i][1] - back[i][1]) * t
            c.shade([(x, y), (x - 3, y + 1), (x - 4, y + 2), (x - 1, y + 1)], tone)

    # The head, drawn level and then turned to the pose.
    cos, sin, gape = math.cos(bones["tilt"]), math.sin(bones["tilt"]), bones["gape"]

    def at(x, y):
        return ex + x * cos - y * sin, ey + x * sin + y * cos

    def shape(pid, pts):
        c.poly(pid, [at(*p) for p in pts])

    def dot(x, y, color):
        c.px(*at(x, y), color)

    ear_far = c.part(WOLFSKIN, 2, bias=-0.3)
    shape(ear_far, [(-1, -6), (0, -18), (2, -15), (6, -7)])
    jaw = c.part(WOLFSKIN, 2.5, bias=0.02)
    shape(jaw, [(0, 5), (8, 6), (18, 6 + gape), (17, 9 + gape), (13, 10 + gape), (3, 12)])
    mouth = c.part(MAW, 2, line=False)
    shape(mouth, [(6, 4), (20, 3), (17, 6 + gape), (9, 7)])
    head = c.part(WOLFSKIN, 5, bias=0.05)
    shape(head, [(-9, -4), (-5, -8), (2, -9), (7, -6), (10, -3), (20, -2), (23, 0), (23, 3), (20, 5), (11, 5), (6, 7),
                 (3, 12), (0, 8), (-2, 14), (-5, 9), (-8, 13), (-9, 7), (-13, 9), (-11, 2)])
    ear = c.part(WOLFSKIN, 2.5, bias=0.02)
    shape(ear, [(-9, -4), (-8, -12), (-6, -19), (-3, -14), (1, -7), (-3, -4)])
    c.shade([at(*p) for p in [(-10, -10), (3, -10), (8, -6), (21, -3), (21, -1), (9, -2), (2, -5), (-10, -3)]], -1)
    c.shade([at(*p) for p in [(8, 1), (21, 1), (21, 6), (6, 8), (3, 13), (-4, 14), (-3, 5), (3, 3)]], 1)
    for x, y in ((-6, -14), (-6, -13), (-6, -12), (-5, -12), (-5, -11), (-5, -10), (-4, -10), (-4, -9), (-4, -8),
                 (-5, -9)):
        dot(x, y, WOLFSKIN[1])                                   # inside its ear
    for x in (21, 22, 23):
        for y in (-1, 0, 1):
            dot(x, y, (14, 12, 18))
    dot(21, -1, (70, 72, 86))
    for x, y in ((3, -5), (4, -5), (5, -4), (6, -4), (7, -3), (4, -3), (5, -2), (6, -2)):
        dot(x, y, (14, 12, 18))                                  # a slanted, dark-rimmed eye
    for x, y, color in ((4, -4, (196, 134, 44)), (5, -3, (240, 192, 84)), (6, -3, (240, 192, 84))):
        dot(x, y, color)
    for x, y in ((12, 0), (13, 1), (15, 0), (16, 1)):            # its muzzle wrinkled in a snarl
        dot(x, y, WOLFSKIN[2])
    for x, n in ((10, 1), (12, 1), (14, 2), (18, 4), (20, 2)):
        for y in range(n):
            dot(x, 5 + y, BONE[4])
    for x, n in ((11, 1), (13, 1), (16, 3)):
        for y in range(n):
            dot(x, 6 + gape * (x - 8) / 10 - y, BONE[4])
    for paw in (bones["hind_far"][2], bones["fore_far"][2], bones["hind"][2], bones["fore"][2]):
        for x in (2, 5):                                         # toes, each with a short claw
            c.line((paw[0] + x, paw[1]), (paw[0] + x, paw[1] + 2), WOLFSKIN[1])
            c.px(paw[0] + x + 2, paw[1] + 2, BONE[3])
        c.px(paw[0] + 8, paw[1] + 2, BONE[3])
    for x, y in ((27, 6), (29, 4), (30, 7), (32, 5)):
        c.mist(*at(x, y), (124, 134, 156))
    return _finish(c)


def _bear(pose):
    """An Arctian Bear: ten feet of white fur. It rears up to strike."""
    c = Canvas(SIZE, SIZE, "bear")
    up = pose == "windup"
    legs = {"windup": (((30, 91), (50, 91)), ((80, 12), (74, 34))),
            "strike": (((22, 91), (40, 91)), ((100, 66), (78, 91))),
            "hurt": (((18, 91), (34, 91)), ((66, 91), (80, 91)))}
    legs = legs.get(pose, (((18, 91), (34, 91)), ((68, 91), (82, 91))))
    spine = {"windup": ((36, 66, 21), (42, 44, 20), (50, 22, 15)),
             "strike": ((28, 60, 21), (50, 50, 21), (70, 44, 17)),
             "hurt": ((24, 56, 21), (46, 52, 21), (62, 48, 18)),
             "breathe": ((25, 57, 21), (50, 53, 21), (68, 53, 18))}
    spine = spine.get(pose, ((25, 56, 21), (50, 52, 21), (68, 52, 18)))
    ex, ey = {"windup": (60, 0), "strike": (88, 42), "hurt": (74, 26), "breathe": (86, 48)}.get(pose, (86, 47))
    (hind_n, hind_f), (fore_n, fore_f) = legs
    (hx, hy, _), _, (sx, sy, _) = spine

    def leg(top, paw, r, bias):
        p = c.part(WHITE, 6, kind="fur", bias=bias)
        mid = ((top[0] + paw[0]) / 2 + 2, (top[1] + paw[1]) / 2)
        c.stroke(p, [(*top, r), (*mid, r * 0.8), (paw[0], paw[1] - 6, r * 0.66)])
        c.ellipse(p, (paw[0] - 9, paw[1] - 9, 21, 11))
        return paw

    def claws(paw):
        for i in range(4):
            x, y = paw[0] + 1 + i * 3, paw[1] - 2
            c.line((x, y), (x + 2, y + 4), (24, 20, 28))
            c.px(x + 1, y + 1, BONE[3])

    leg((hx + 6, hy + 8), hind_f, 12, -0.25)
    leg((sx + 4, sy + 6), fore_f, 10, -0.25)
    body = c.part(WHITE, 16, kind="fur")
    c.stroke(body, spine)
    if pose not in ("windup", "strike"):
        c.tufts(body, int(hx) - 12, int(sx) + 4, max(hy, sy) + 18, 6, 4)
    neck = c.part(WHITE, 9, kind="fur", bias=0.02)
    c.stroke(neck, [(sx, sy - 2, 16), ((sx + ex) / 2, (sy + ey) / 2, 14), (ex, ey, 11)])
    leg((hx, hy + 8), hind_n, 15, 0)
    leg((sx + (6 if up else 1), sy + 6), fore_n, 11.5, 0.03)
    roar = pose in ("windup", "strike", "hurt")
    if roar:
        jaw = c.part(WHITE, 3, kind="fur", bias=-0.12)
        c.poly(jaw, [(ex, ey + 6), (ex + 8, ey + 8), (ex + 20, ey + 17), (ex + 16, ey + 21), (ex + 2, ey + 14)])
        mouth = c.part(MAW, 2, line=False)
        c.poly(mouth, [(ex + 5, ey + 5), (ex + 23, ey + 5), (ex + 19, ey + 17), (ex + 8, ey + 10)])
    ears = c.part(WHITE, 2.5, kind="fur", bias=-0.08)
    c.ellipse(ears, (ex - 10, ey - 16, 9, 9))
    c.ellipse(ears, (ex, ey - 16, 9, 9))
    head = c.part(WHITE, 7, kind="fur", bias=0.06)
    c.poly(head, [(ex - 11, ey - 7), (ex - 3, ey - 13), (ex + 7, ey - 11), (ex + 13, ey - 5), (ex + 25, ey - 3),
                  (ex + 28, ey + 1), (ex + 26, ey + 7), (ex + 8, ey + 9), (ex - 6, ey + 10)])
    if roar:
        for x, n in ((11, 4), (15, 2), (19, 3), (23, 5)):
            c.line((ex + x, ey + 7), (ex + x, ey + 7 + n), BONE[4])
        for x, y in ((12, 11), (16, 14), (19, 15)):
            c.line((ex + x, ey + y), (ex + x, ey + y - 3), BONE[4])
    else:
        c.line((ex + 12, ey + 6), (ex + 25, ey + 5), WHITE[0])
    c.shade([(ex - 8, ey + 9), (ex + 12, ey + 9), (ex + 4, ey + 18), (ex - 10, ey + 18)], -1)
    for dx in (0, 1, 2):
        c.line((ex + 25 + dx, ey - 3), (ex + 25 + dx, ey), (16, 14, 20))
    c.line((ex + 6, ey - 6), (ex + 11, ey - 4), WHITE[0])
    for x in (8, 9):
        c.px(ex + x, ey - 3, (14, 10, 16))
        c.px(ex + x, ey - 2, (14, 10, 16))
    c.px(ex + 8, ey - 3, (210, 200, 180))
    c.line((ex + 2, ey - 8), (ex + 5, ey + 5), (150, 104, 104))  # an old scar
    for paw in (hind_n, hind_f, fore_f, fore_n):
        claws(paw)
    for x, y in ((31, 8), (33, 6), (34, 9), (36, 7), (35, 10)):
        c.mist(ex + x, ey + y, (150, 158, 176))
    return _finish(c)


# ------------------------------------------------------- the Leviathan
HIDE = [(12, 20, 24), (20, 36, 36), (32, 54, 48), (48, 76, 60), (70, 100, 74), (98, 128, 90), (134, 158, 112),
        (176, 192, 144)]
BELLY = [(40, 38, 38), (74, 68, 54), (110, 102, 74), (148, 138, 96), (182, 172, 124), (212, 204, 160)]
WEB = [(14, 22, 32), (24, 40, 50), (38, 60, 64), (56, 84, 78), (82, 110, 94)]
TONGUE = [(58, 20, 32), (102, 40, 54), (148, 68, 80), (190, 104, 112), (222, 146, 146)]
FOAM = [(198, 212, 220), (132, 160, 178), (84, 112, 134), (56, 82, 104)]
ICHOR = [(120, 84, 30), (200, 156, 60), (248, 220, 130)]


def _scaled(c, pid, spine, long=7.0, wide=8.0, deep=1.7):
    """Overlapping scales all down a part, their tips pointing away from the end of `spine`."""
    pts = [(*c.to(x, y), r) for x, y, r in spine][::-1]
    walked = [0.0]
    for (ax, ay, _), (bx, by, _) in zip(pts, pts[1:], strict=False):
        walked.append(walked[-1] + math.hypot(bx - ax, by - ay))

    def bump(x, y):
        i = min(range(len(pts)), key=lambda k: (pts[k][0] - x) ** 2 + (pts[k][1] - y) ** 2)
        (ax, ay, _), (bx, by, _) = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        n = math.hypot(bx - ax, by - ay) or 1
        ux, uy = (bx - ax) / n, (by - ay) / n
        dx, dy = x - pts[i][0], y - pts[i][1]
        along, across = (walked[i] + dx * ux + dy * uy) / long, (dy * ux - dx * uy) / wide
        for row in (math.floor(along) - 1, math.floor(along)):   # the row above lies over this one
            side = (across + (row % 2) / 2) % 1 - 0.5
            down = along - row
            if down < 1.5 - 3.4 * side * side:
                return deep * (0.35 + 0.65 * down) * (1 - 1.6 * side * side)
        return 0.0
    c.parts[pid]["bump"] = bump


def _plated(c, pid, spine):
    """The broad plates of a belly, one below the other."""
    pts = [c.to(x, y) for x, y, _ in spine][::-1]
    walked = [0.0]
    for (ax, ay), (bx, by) in zip(pts, pts[1:], strict=False):
        walked.append(walked[-1] + math.hypot(bx - ax, by - ay))

    def bump(x, y):
        i = min(range(len(pts)), key=lambda k: (pts[k][0] - x) ** 2 + (pts[k][1] - y) ** 2)
        (ax, ay), (bx, by) = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        n = math.hypot(bx - ax, by - ay) or 1
        return 1.5 * ((walked[i] + ((x - pts[i][0]) * (bx - ax) + (y - pts[i][1]) * (by - ay)) / n) / 6 % 1)
    c.parts[pid]["bump"] = bump


def _sail(c, web, rays, roots, tips):
    """A fin: skin stretched between bony rays, sagging between their tips and torn here and there."""
    for i in range(len(tips) - 1):
        (ax, ay), (bx, by) = tips[i], tips[i + 1]
        (px, py), (qx, qy) = roots[i], roots[i + 1]
        sag = 0.62 if i % 3 == 1 else 0.36
        mx, my = (ax + bx) / 2, (ay + by) / 2
        c.poly(web, [(px, py), (ax, ay), (mx + ((px + qx) / 2 - mx) * sag, my + ((py + qy) / 2 - my) * sag),
                     (bx, by), (qx, qy)])
    for (px, py), (ax, ay) in zip(roots, tips, strict=True):
        c.stroke(rays, [(px, py, 2.2), ((px + ax) / 2, (py + ay) / 2, 1.6), (ax, ay, 1.1)])
        c.poly(rays, [(ax - 1, ay - 1), (ax + 1, ay + 1), (ax + (ax - px) * 0.2, ay + (ay - py) * 0.2)])


def _leviathan(pose):
    """The Queen of the Seas, as much of her as will fit: her head and neck, out of the water."""
    c = Canvas(150, 96, "leviathan", pose)
    rng = rnd("leviathan", "hide")
    gape = {"strike": 9, "windup": 5}.get(pose, 2)

    def sides(spine, belly):
        """The two edges of a body along its spine, and a line `belly` of the way across to the underside."""
        back, under, seam = [], [], []
        for i, (x, y, r) in enumerate(spine):
            (ax, ay, _), (bx, by, _) = spine[max(0, i - 1)], spine[min(len(spine) - 1, i + 1)]
            n = math.hypot(bx - ax, by - ay) or 1
            nx, ny = -(by - ay) / n, (bx - ax) / n
            back.append((x - nx * r, y - ny * r))
            under.append((x + nx * r, y + ny * r))
            seam.append((x + nx * r * belly, y + ny * r * belly))
        return back, under, seam

    # A loop of her further off, where the sea has not yet closed over it.
    loop = _curve([(70, 114, 13), (80, 94, 14), (98, 84, 14), (116, 92, 12), (126, 114, 10)], 8)
    back, _, _ = sides(loop, 0)
    web, rays = c.part(WEB, 3, bias=-0.3), c.part(HIDE, 1.5, bias=-0.35)
    _sail(c, web, rays, back[8:26:4], [(x - 7 + i, y - 13 + abs(i - 2) * 2) for i, (x, y) in enumerate(back[8:26:4])])
    far = c.part(HIDE, 11, bias=-0.26)
    c.stroke(far, loop)
    _scaled(c, far, loop, 5.5, 6.5, 1.3)

    # Her neck, and the torn sail down the back of it.
    spine = _curve([(36, 116, 31), (20, 88, 29), (10, 58, 25), (16, 30, 21), (36, 10, 18), (60, 2, 16)], 8)
    back, under, seam = sides(spine, 0.3)
    web, rays = c.part(WEB, 4, bias=-0.04), c.part(HIDE, 1.8, bias=0.05)
    roots, tips = [], []
    for i in range(6, 37, 5):
        (x, y), (sx, sy, r) = back[i], spine[i]
        reach = 14 + 15 * math.sin(math.pi * (i - 2) / 38)
        roots.append((x + (sx - x) * 0.2, y + (sy - y) * 0.2))
        tips.append((max(-30, x + (x - sx) / r * reach - 3), y + (y - sy) / r * reach + 7))
    _sail(c, web, rays, roots, tips)
    neck = c.part(HIDE, 17)
    c.stroke(neck, spine)
    _scaled(c, neck, spine)
    belly = c.part(BELLY, 9, bias=-0.03)
    c.poly(belly, seam + under[::-1])
    _plated(c, belly, spine)
    c.shade(back + [(b[0] + (u[0] - b[0]) * 0.2, b[1] + (u[1] - b[1]) * 0.2)
                    for b, u in zip(back, under, strict=True)][::-1], -1)          # darker down her back
    c.shade([(30, 24), (52, 12), (84, 22), (64, 40), (42, 56), (34, 48)], -1)      # and under her jaw
    c.shade([(36, 22), (54, 14), (78, 22), (58, 34), (42, 42)], -1)
    for _ in range(26):  # a scale here and there catches the light
        i = rng.randrange(4, len(spine) - 8)
        (x, y), (sx, sy) = back[i], seam[i]
        t = 0.25 + 0.6 * rng.random()
        x, y = x + (sx - x) * t, y + (sy - y) * t
        c.shade([(x, y), (x + 4, y + 1), (x + 2, y + 5)], rng.choice((-1, 1)))

    # Her head, drawn about the place where it meets the neck.
    ox, oy = 60, 0

    def at(*pts):
        return [(ox + x, oy + y) for x, y in pts]

    horn_f = c.part(BONE, 4, bias=-0.22)
    c.stroke(horn_f, _curve([(ox + 12, oy - 14, 5), (ox, oy - 28, 4.4), (ox - 16, oy - 35, 3), (ox - 32, oy - 33, 1)]))
    web, rays = c.part(WEB, 3, bias=0.02), c.part(HIDE, 1.6, bias=0.1)            # the frill behind her cheek
    _sail(c, web, rays, at((-4, -4), (-6, 2), (-6, 8), (-3, 14), (2, 18)),
          at((-26, -10), (-32, 3), (-29, 17), (-20, 28), (-7, 34)))
    jaw = c.part(HIDE, 6, bias=-0.08)
    c.poly(jaw, at((-4, 12), (12, 12), (26, 17 + gape), (42, 20 + gape), (58, 17 + gape), (66, 12 + gape),
                   (70, 16 + gape), (66, 24 + gape), (54, 30 + gape), (34, 31 + gape), (14, 27 + gape / 2), (0, 22)))
    for x, y, long in ((22, 28, 8), (34, 31, 10), (46, 31, 8), (57, 28, 6)):       # barbs along it
        c.poly(jaw, at((x - 3, y + gape - 2), (x + 3, y + gape - 2), (x - 5, y + gape + long)))
    _scaled(c, jaw, [(ox - 8, oy + 16, 5), (ox + 28, oy + 24 + gape, 5), (ox + 74, oy + 20 + gape, 5)], 4.5, 5, 1.0)
    lip = c.part(BELLY, 3, bias=-0.1)
    c.poly(lip, at((2, 21), (16, 25 + gape / 2), (36, 28 + gape), (54, 27 + gape), (62, 24 + gape), (54, 30 + gape),
                   (34, 32 + gape), (14, 28 + gape / 2)))
    maw = c.part(MAW, 5, bias=-0.1)
    c.poly(maw, at((8, 13), (24, 4), (64, 2), (67, 13 + gape), (58, 18 + gape), (42, 21 + gape), (26, 18 + gape)))
    tongue = c.part(TONGUE, 3, bias=-0.05)
    ty = oy + 13 + gape
    c.stroke(tongue, _curve([(ox + 22, ty, 4), (ox + 42, ty + 1, 3.4), (ox + 60, ty - 4, 2.2), (ox + 74, ty - 1, 1.3)]))
    c.stroke(tongue, [(ox + 74, ty - 1, 1.3), (ox + 82, ty - 6, 0.8)])
    c.stroke(tongue, [(ox + 74, ty - 1, 1.3), (ox + 83, ty + 3, 0.8)])

    def fang(x, y, long, wide=2.6):
        tooth = c.part(BONE, 1.8, bias=0.22, line=False)
        c.poly(tooth, at((x - wide, y), (x + wide, y), (x - wide * 0.6, y + long)))

    for x, long in ((32, 6), (40, 8), (47, 6), (54, 9)):
        fang(x, 19 + gape - (x - 44) * 0.04, -long, 2.2)
    fang(63, 14 + gape, -11, 2.4)
    for x, long in ((27, 6), (33, 8), (39, 6), (45, 8), (51, 7)):
        fang(x, 4, long, 2.2)
    fang(60, 3, 17, 3.2)                                                          # the one that carries the poison
    skull = c.part(HIDE, 9, bias=0.03)
    c.poly(skull, at((-16, 10), (-14, -8), (-4, -17), (10, -21), (22, -18), (30, -11), (42, -8), (54, -9), (62, -13),
                     (69, -10), (73, -3), (71, 4), (63, 7), (52, 4), (38, 5), (26, 7), (16, 13), (6, 20), (-6, 20)))
    _scaled(c, skull, [(ox - 20, oy + 2, 5), (ox + 20, oy - 6, 5), (ox + 76, oy - 2, 5)], 5, 5.5, 1.1)
    c.shade(at((-14, 8), (20, 8), (40, 1), (70, 0), (70, 8), (40, 8), (20, 14), (4, 22), (-10, 22)), -1)
    c.shade(at((4, -4), (16, -10), (30, -8), (40, -2), (28, 1), (12, 2)), -2)       # the hollow of her eye
    c.shade(at((-4, 18), (6, 20), (16, 13), (12, 8), (0, 12)), -1)                 # the hinge of her jaw
    brow = c.part(HIDE, 4, bias=0.14)
    c.poly(brow, at((-6, -14), (6, -19), (20, -17), (33, -9), (35, -4), (24, -9), (12, -12), (0, -9)))
    for x, y, long in ((2, -18, 8), (12, -20, 7), (22, -17, 5)):                   # spines over it
        c.poly(brow, at((x - 3, y + 3), (x + 4, y + 3), (x - 5, y - long)))
    nose = c.part(HIDE, 3, bias=0.1)
    c.poly(nose, at((54, -8), (61, -14), (69, -11), (72, -5), (66, -6), (60, -5)))
    horn = c.part(BONE, 5.5)
    curl = _curve([(ox - 2, oy - 11, 8), (ox - 12, oy - 27, 7), (ox - 30, oy - 36, 5), (ox - 50, oy - 35, 3),
                   (ox - 64, oy - 26, 0.8)], 8)
    c.stroke(horn, curl)
    for i in range(2, 30, 3):                                                     # rings grown into the horn
        (x, y, r), (x1, y1, _) = curl[i], curl[i + 1]
        n = math.hypot(x1 - x, y1 - y) or 1
        ux, uy = (x1 - x) / n, (y1 - y) / n
        c.shade([(x - uy * r, y + ux * r), (x + uy * r, y - ux * r), (x + uy * r + ux * 1.6, y - ux * r + uy * 1.6),
                 (x - uy * r + ux * 1.6, y + ux * r + uy * 1.6)], -1)
    for i in range(10, 22, 2):                                                    # Dona A Praetia
        x, y, _ = curl[i]
        c.line((round(x), round(y) - 2), (round(x) + 1, round(y) + 1), ICHOR[1])

    def dot(x, y, color):
        c.px(ox + x, oy + y, color)

    for x, y in ((18, -6), (19, -7), (20, -7), (21, -7), (22, -7), (23, -6), (24, -5), (25, -4), (24, -3), (18, -5),
                 (19, -4), (20, -3), (21, -3), (22, -3), (23, -3)):
        dot(x, y, (12, 14, 18))
    for x, y, color in ((19, -6, 0), (20, -6, 1), (21, -6, 2), (23, -5, 1), (19, -5, 1), (20, -5, 2), (20, -4, 0),
                        (21, -4, 1), (24, -4, 0), (23, -4, 0)):
        dot(x, y, ICHOR[color])
    for y in (-6, -5, -4):
        dot(22, y, (12, 8, 12))                                                   # a slit pupil
    for x, y in ((64, -9), (65, -9), (66, -8), (65, -8), (67, -8)):
        dot(x, y, (12, 14, 18))
    for (x0, y0), (x1, y1) in (((40, -6), (47, 1)), ((43, -7), (50, 0)), ((-6, 0), (0, 9))):   # old scars
        c.line((ox + x0, oy + y0), (ox + x1, oy + y1), HIDE[-2])
    for x, y in ((57, 21), (57, 23), (58, 25)):
        dot(x, y, (150, 190, 90))
    # The sea runs off her...
    for x, y, long in ((14, 38, 4), (30, 42, 5), (43, 41, 3), (55, 36, 4), (24, 47, 2), (47, 48, 2)):
        for k in range(long):
            c.mist(ox + x, oy + y + gape + k, (150, 178, 192) if k else (206, 222, 226))
    for x in range(-14, 134):  # ...and breaks around her
        for k in range(round(3 + 2.5 * math.sin(x * 0.5) + 2 * rng.random())):
            if c.at(*(round(v) for v in c.to(x, 94 - k))) >= 0:
                c.px(x, 94 - k, rng.choice(FOAM[k // 3:k // 3 + 3]))
    return _finish(c)


def _throat(pose):
    """The same battle from inside: her forked tongue, as thick as a street is wide."""
    c = Canvas(140, 96, "throat", pose)
    rng = rnd("throat", "wet")
    with c.swing((30, 84), 0.3):
        spine = _curve([(0, 112, 30), (22, 92, 25), (30, 64, 21), (46, 40, 18), (72, 32, 15), (94, 42, 11),
                        (108, 44, 8)], 8)
        # The two points: the further first.
        far = c.part(TONGUE, 4, bias=-0.24)
        c.stroke(far, _curve([(102, 42, 7), (118, 28, 4.6), (126, 14, 3), (138, 8, 0.8)]))
        body = c.part(TONGUE, 15)
        c.stroke(body, spine)
        _scaled(c, body, spine, 4.5, 4.5, 1.1)                                    # rough, like a cat's
        near = c.part(TONGUE, 4, bias=0.05, line=False)
        c.stroke(near, _curve([(102, 44, 7.4), (118, 50, 5), (130, 46, 3), (142, 50, 0.8)]))
        under, furrow = [], []
        for (x, y, r), (x1, y1, _) in pairwise(spine):
            n = math.hypot(x1 - x, y1 - y) or 1
            nx, ny = -(y1 - y) / n, (x1 - x) / n
            under.append(((x + nx * r * 0.45, y + ny * r * 0.45), (x + nx * r * 1.1, y + ny * r * 1.1)))
            furrow.append((x - nx * r * 0.22, y - ny * r * 0.22))
        c.shade([u for u, _ in under] + [v for _, v in under][::-1], -1)
        for (x, y), (x1, y1) in pairwise(furrow[4:-3]):                           # the furrow down the middle
            c.shade([(x, y), (x1, y1), (x1 + 2, y1 + 2.4), (x + 2, y + 2.4)], -2)
            c.shade([(x - 1, y - 2), (x1 - 1, y1 - 2), (x1, y1), (x, y)], 1)
        for i in range(8, 44, 5):                                                 # wet where the light falls
            x, y, r = spine[i]
            c.line((x - r * 0.5, y - r * 0.55), (x - r * 0.5 + 3, y - r * 0.55 - 2), (244, 206, 200))
        for x, y, n in ((24, 62, 13), (48, 34, 12), (76, 28, 9)):                 # where the sword has been
            c.poly(c.part(MAW, 3, bias=-0.3), [(x - 5, y), (x + 1, y - 2), (x + 8, y + n - 2), (x + 3, y + n)])
            for k in range(n + 6):                                                # her blood is gold
                gold = ICHOR[2 if k % 5 == 1 else 1 if k < n else 0]
                c.line((x + k * 0.4, y + k), (x + 1 + k * 0.4, y + k), gold)
    for x, y in ((62, 58), (88, 60), (112, 62), (40, 74)):                        # it drips
        for k in range(rng.randrange(4, 9)):
            c.mist(x, y + k, (214, 150, 150) if k % 3 else (244, 206, 200))
    return _finish(c)


# ------------------------------------------------------------------ Ziz
EMBER = [(44, 14, 24), (84, 24, 28), (130, 38, 32), (176, 62, 34), (214, 98, 40), (236, 142, 58), (246, 188, 92),
         (254, 228, 156)]
GILT = [(96, 40, 24), (146, 72, 30), (192, 112, 42), (226, 156, 62), (246, 200, 100), (254, 234, 168)]


def _ziz(pose):
    """The King of the Sky, wings lifted, looking down to the left."""
    c = Canvas(170, 142, "ziz", pose)

    def feather(ramp, x, y, angle, long, wide, bias=0.0, droop=0.0):
        """One feather from its root, `angle` in degrees from straight up, bending as it goes."""
        pts = []
        for i in range(6):
            t = i / 5
            pts.append((x, y, max(0.7, wide * (0.6 + 1.3 * t) * (1 - t ** 4))))
            a = math.radians(angle + droop * t)
            x, y = x + math.sin(a) * long / 5, y - math.cos(a) * long / 5
        vane = c.part(ramp, wide, bias=bias)
        c.stroke(vane, pts)
        for (x0, y0, _), (x1, y1, _) in pairwise(pts[:-1]):                       # the quill
            c.shade([(x0, y0), (x1, y1), (x1 + 1, y1 + 0.6), (x0 + 1, y0 + 0.6)], 1)

    def wing(side, bias):
        """Long flight feathers behind, two shorter rows laid over them, and the arm along the front."""
        arm = _curve([(85 + side * 9, 62, 6), (85 + side * 26, 40, 6), (85 + side * 47, 32, 4.5),
                      (85 + side * 62, 18, 2.5)], 8)
        for ramp, count, long, wide, lift in ((EMBER, 13, 46, 3.4, 0), (EMBER, 11, 30, 3.2, 0.12),
                                              (GILT, 10, 17, 2.8, 0.1)):
            for i in range(count):
                t = i / (count - 1)
                x, y, _ = arm[round((len(arm) - 1) * t)]
                reach = long * (0.72 + 0.5 * math.sin(math.pi * (0.12 + 0.62 * t)))
                angle = side * (164 - 122 * t ** 1.15)
                feather(ramp, x, y, angle, reach, wide, bias + lift - 0.2 * (1 - t), side * -14)
        limb = c.part(GILT, 5, bias=bias + 0.06)
        c.stroke(limb, arm)
        _scaled(c, limb, arm, 5, 5, 1.2)

    for i, (angle, long) in enumerate(((158, 58), (190, 60), (166, 72), (182, 74), (174, 84))):   # his train
        feather(EMBER, 88 + i % 3 * 2, 84, angle, long * 0.62, 3.2, -0.12 + 0.04 * i, 16 * (-1) ** i)
    wing(1, -0.1)
    wing(-1, 0.02)
    for x in (78, 92):                                                            # talons, drawn up
        leg = c.part(GILT, 2, bias=-0.2)
        c.stroke(leg, [(x, 84, 3), (x - 2, 93, 1.8)])
        for dx in (-5, -1, 3):
            c.stroke(leg, [(x - 2, 93, 1.6), (x - 2 + dx, 98, 1.2), (x - 3 + dx, 101, 0.6)])
    trunk = _curve([(88, 90, 5), (87, 76, 12), (84, 62, 13), (77, 47, 9), (68, 36, 7), (62, 30, 7)], 8)
    body = c.part(GILT, 11, bias=0.02)
    c.stroke(body, trunk)
    _scaled(c, body, trunk, 6, 6, 1.6)
    c.shade([(94, 52), (102, 66), (98, 82), (88, 92), (90, 74)], -1)
    for angle, long in ((62, 26), (44, 25), (24, 21), (6, 15)):                   # his crest
        feather(EMBER, 64, 26, angle, long, 1.8, 0.12, 26)
    head = c.part(GILT, 6, bias=0.1)
    c.poly(head, [(70, 22), (62, 20), (54, 23), (50, 28), (52, 34), (60, 38), (70, 37), (74, 30)])
    beak = c.part(BONE, 2.4, bias=0.1)
    c.poly(beak, [(54, 25), (47, 26), (41, 30), (39, 37), (43, 34), (49, 34), (54, 33)])
    c.line((44, 32), (54, 30), BONE[1])
    c.shade([(52, 23), (64, 23), (62, 27), (53, 27)], -2)                         # the ridge of his brow
    for x, y, color in ((56, 28, (28, 10, 16)), (57, 28, (28, 10, 16)), (58, 28, (28, 10, 16)), (56, 29, (28, 10, 16)),
                        (57, 29, (255, 250, 220)), (58, 29, (28, 10, 16)), (57, 30, (28, 10, 16))):
        c.px(x, y, color)
    rng = rnd("ziz", "sparks")
    for _ in range(46):                                                           # sparks fall from him
        c.mist(rng.randrange(6, 164), rng.randrange(60, 118), rng.choice(EMBER[4:]))
    return _finish(c, rim=(255, 206, 120))


# ------------------------------------------------------- the Pirate King
VERDANT = [(24, 48, 40), (52, 96, 70), (92, 146, 100), (146, 194, 134), (212, 234, 190)]


def _pirate_king(pose):
    """Soraeen: a long coat, a red sash, and a light green sword that was never his."""
    c = Canvas(SIZE, SIZE, "pirate_king", pose)
    cape = c.part(EBONY, 6, folds=1.2, fold_len=8, fold_dir=(1, 0.15))
    c.poly(cape, [(30, 24), (52, 24), (48, 52), (44, 78), (34, 90), (12, 88), (20, 62), (24, 40)])
    arm_f = c.part(CLOAK, 4.5, folds=0.5, bias=-0.1)
    c.stroke(arm_f, [(33, 31, 6), (26, 42, 5), (31, 51, 4)])
    hand_f = c.part(SKIN, 3, kind="skin")
    c.ellipse(hand_f, (28, 48, 8, 8))
    leg_b = c.part(WOOL, 5, folds=0.4, bias=-0.15)
    c.stroke(leg_b, [(38, 56, 6), (32, 70, 5), (29, 80, 4.6)])
    leg_f = c.part(WOOL, 5, folds=0.4)
    c.stroke(leg_f, [(49, 56, 6.4), (56, 70, 5.4), (57, 80, 4.8)])
    for pts in ([(23, 70), (37, 70), (35, 88), (38, 93), (17, 93), (18, 89), (24, 86)],
                [(49, 70), (64, 70), (63, 87), (72, 90), (73, 93), (51, 93)]):
        boot = c.part(LEATHER, 4, kind="leather")
        c.poly(boot, pts)
    coat = c.part(CLOAK, 7, folds=0.7, fold_len=9, fold_dir=(1, -0.1))
    c.poly(coat, [(29, 25), (55, 25), (58, 42), (57, 56), (66, 74), (54, 70), (47, 58), (40, 72), (24, 76), (28, 52)])
    shirt = c.part(QUILT, 4)
    c.poly(shirt, [(44, 25), (53, 25), (54, 46), (46, 46)])
    sash = c.part(RED, 2.5, folds=0.8, fold_len=4, fold_dir=(0.2, 1), bias=0.12)
    c.poly(sash, [(28, 46), (58, 45), (58, 53), (28, 54)])
    c.stroke(sash, [(36, 53, 3), (33, 64, 2.4), (35, 73, 1.2)])
    collar = c.part(FUR, 4, kind="fur", bias=-0.12)
    c.ellipse(collar, (25, 18, 33, 12))
    face = c.part(SKIN, 4, kind="skin", bias=0.02)
    c.poly(face, [(37, 5), (51, 5), (54, 12), (56, 16), (53, 18), (51, 25), (45, 27), (38, 23)])
    hair = c.part(STUBBLE, 4, kind="fur", folds=0.5, fold_len=4, fold_dir=(1, 0.2), bias=0.04)
    c.poly(hair, [(36, 2), (44, -3), (53, 0), (54, 6), (45, 6), (42, 13), (39, 26), (30, 34), (27, 22), (31, 8)])
    beard = c.part(STUBBLE, 2, kind="fur", bias=0.04)
    c.poly(beard, [(43, 20), (53, 19), (51, 27), (47, 31), (42, 25)])
    with c.swing((53, 31)):
        blade = c.part(VERDANT, 1.8, kind="metal", line=False)
        c.poly(blade, [(67, 40), (70, 28), (74, 14), (79, 2), (84, -8), (87, -4), (84, 10), (79, 25), (73, 42)])
        arm_n = c.part(CLOAK, 5, folds=0.5)
        c.stroke(arm_n, [(53, 31, 6.4), (60, 41, 5.6), (65, 46, 4.6)])
        guard = c.part(BRASS, 1.5, kind="metal")
        c.poly(guard, [(61, 40), (78, 43), (77, 46), (61, 43)])
        hand = c.part(SKIN, 2.5, kind="skin")
        c.ellipse(hand, (63, 43, 8, 8))
    c.shade([(29, 28), (57, 28), (57, 33), (29, 33)], -1)
    c.shade([(28, 53), (59, 52), (60, 57), (28, 58)], -1)
    c.line((48, 11), (53, 11), (20, 14, 20))
    c.px(51, 12, (196, 190, 170))
    c.px(52, 12, (20, 14, 20))
    c.line((44, 9), (47, 19), SKIN[1])
    c.line((38, 34), (53, 40), BRASS[3])
    with c.swing((53, 31)):
        c.line((70, 36), (84, -4), VERDANT[4])
    return _finish(c)


MAKERS = {"leviathan": _leviathan, "throat": _throat, "ziz": _ziz, "pirate_king": _pirate_king, "pirate": _pirate,
          "brute": _brute, "aicra": _aicra, "captain": _captain, "daniel": _daniel, "vithia": _vithia, "wolf": _wolf,
          "bear": _bear}


def enemy(name, pose="idle"):
    return MAKERS[name](pose)
