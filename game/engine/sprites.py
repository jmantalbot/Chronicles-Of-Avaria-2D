"""Overworld characters: 32 wide, 48 tall, feet on the bottom row.

`person(look, facing, frame)`: facing is down/left/right/up, frame is 0 (standing),
1 or 2 (the two walking steps). `look` comes from data/party.json or a map's NPC.

Each sprite is built from body parts (head, hair, torso, arms, legs, garments)
placed by a per-direction, per-frame pose. Every part is shaded from a
five-step, hue-shifted ramp made from the look's colours (shadows lean
blue-violet, highlights lean warm). Where parts overlap, the part behind gets
a coloured inner outline (a darker shade of its own colour); only the outer
edge gets a near-black outline, tinted by the colour it touches.

Look keys (all optional): skin, hair, eyes, body, legs, boots, boot_h, belt,
buckle, hair_style (untidy, neat, bun, long, cropped, bald_fringe), beard
(full, long), brows, lashes, blush, mouth (smile, flat), eyes_style (kind), scar (chin),
build (broad), tall (-1..1), garment (tunic, dress, robe), sleeves (rolled,
wide), coat + lining (open hooded coat), cloak, apron + apron_style (cloth,
leather), stole, hat (mitre) + hat_color + trim, ribbon, sword (white, steel),
scabbard, bow, strap. Older looks using long_hair still work.
"""
import colorsys
import itertools
import math

import pygame

from game.engine import enemies
from game.engine.pixel import ellipse_pixels, fill, outline
W, H = 32, 48
SWORDS = {"white": (236, 236, 242), "black": (56, 54, 74), "steel": (176, 184, 200),
          "green": (150, 196, 140)}
RUMMAGE = 3  # frames 3 to 5, facing down: digging through a satchel, then the coat

DEFAULT = {
    "skin": [244, 204, 172], "hair": [120, 80, 50], "eyes": [50, 36, 30],
    "body": [70, 90, 140], "legs": [62, 54, 50], "boots": [70, 44, 34],
    "belt": [84, 56, 38], "buckle": [222, 184, 86], "lining": [236, 224, 196],
    "scabbard": [116, 74, 50], "strap": [112, 72, 46], "bow": [150, 98, 56],
    "trim": [222, 178, 70], "hat_color": [242, 240, 232],
}
_ramps = {}
_NIGHT = (14, 12, 22)
_RIM = (128, 142, 172)


def _hue_toward(h, target, amt):
    d = (target - h + 0.5) % 1.0 - 0.5
    if abs(d) <= amt:
        return target % 1.0
    return (h + (amt if d > 0 else -amt)) % 1.0


def _ramp(rgb):
    """Five shades: deep (inner lines), shadow, base, light, highlight."""
    rgb = tuple(int(c) for c in rgb)
    if rgb in _ramps:
        return _ramps[rgb]
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
    grey = s < 0.1

    def mk(hh, ss, vv):
        r, g, b = colorsys.hsv_to_rgb(hh % 1.0, max(0.0, min(1.0, ss)), max(0.0, min(1.0, vv)))
        return (round(r * 255), round(g * 255), round(b * 255))

    cool, warm = 0.70, 0.12
    deep = mk(cool if grey else _hue_toward(h, cool, 0.11),
              0.32 if grey else min(0.7, s * 1.05 + 0.16), v * 0.34)
    shadow = mk(cool if grey else _hue_toward(h, cool, 0.06),
                0.16 if grey else min(0.75, s * 1.02 + 0.08), v * 0.6)
    light = mk(warm if grey else _hue_toward(h, warm, 0.02),
               0.05 if grey else s * 0.85, v + min((1 - v) * 0.3, v * 0.2 + 0.03))
    hi = mk(warm if grey else _hue_toward(h, warm, 0.035),
            0.03 if grey else s * 0.6, v + min((1 - v) * 0.55, v * 0.38 + 0.05))
    _ramps[rgb] = r = [deep, shadow, rgb, light, hi]
    return r


def _mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- canvas

class _Canvas:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.px = {}  # (x, y) -> [ramp, shade index, part]

    def draw(self, pts, rp, part, shade=None, idx=2, sep=None, dim=0):
        pts = {(x, y) for x, y in pts if 0 < x < self.w - 1 and 0 < y < self.h - 1}
        if not pts:
            return
        if sep is not None:
            for x, y in pts:
                for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    q = self.px.get(n)
                    if n not in pts and q and q[2] != part:
                        q[1] = min(q[1], sep)
        shades = _shade(pts, *shade) if shade else None
        for p in pts:
            i = shades[p] if shades else idx
            self.px[p] = [rp, max(0, i - dim), part]

    def set(self, x, y, rp, i, part=None):
        if 0 < x < self.w - 1 and 0 < y < self.h - 1:
            q = self.px.get((x, y))
            self.px[(x, y)] = [rp, i, part or (q[2] if q else "detail")]

    def tone(self, x, y, i):
        """Change the shade of whatever is already at (x, y)."""
        q = self.px.get((x, y))
        if q:
            q[1] = i

    def has(self, x, y, part=None):
        q = self.px.get((x, y))
        return q is not None and (part is None or q[2] == part)

    def fray(self, parts):
        """Worn hems: notch the bottom edge of these parts and dirty the row above."""
        edge = [(x, y) for (x, y), q in self.px.items()
                if q[2] in parts and not self.has(x, y + 1, q[2])]
        for x, y in edge:
            if (x * 3 + y) % 5 == 0 and self.has(x, y - 1):
                del self.px[(x, y)]
            elif (x + y) % 2 == 0:
                q = self.px.get((x, y - 1))
                if q and q[2] in parts and q[1] >= 2:
                    q[1] = 1

    def render(self):
        s = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        for (x, y), (rp, i, _) in self.px.items():
            col = rp[i]
            if x >= self.w // 2 and (x + 1, y) not in self.px and (x - 1, y) in self.px and i <= 2:
                col = _mix(col, _RIM, 0.32)  # cold light catching the shadowed edge
            s.set_at((x, y), col)
        for y in range(self.h):
            for x in range(self.w):
                if (x, y) in self.px:
                    continue
                below, right = self.px.get((x, y + 1)), self.px.get((x + 1, y))
                above, left = self.px.get((x, y - 1)), self.px.get((x - 1, y))
                q = below or right or above or left
                if not q:
                    continue
                touching = sum(n is not None for n in (below, right, above, left))
                lit = (below is not None or right is not None) and above is None and left is None
                t = 0.12
                if lit:
                    t = 0.5
                if touching >= 2 and lit:
                    t = 0.62
                elif touching >= 2:
                    t = 0.3
                s.set_at((x, y), _mix(_NIGHT, q[0][0], t))
        return s


def _shade(pts, a=0.72, b=0.28, cuts=(0.18, 0.64)):
    """Shade a part lit from the upper left: 3 light, 2 base, 1 shadow."""
    rows, cols = {}, {}
    for x, y in pts:
        r = rows.setdefault(y, [x, x])
        r[0], r[1] = min(r[0], x), max(r[1], x)
        c = cols.setdefault(x, [y, y])
        c[0], c[1] = min(c[0], y), max(c[1], y)
    out = {}
    for x, y in pts:
        xl, xr = rows[y]
        yt, yb = cols[x]
        t = (x - xl) / (xr - xl) if xr > xl else 0.4
        v = (y - yt) / (yb - yt) if yb > yt else 0.4
        sc = a * t + b * v
        if xr - xl >= 6 and (x + y) % 2 == 0:
            for cut in cuts:
                if abs(sc - cut) < 0.04:
                    sc = cut - 0.05 if sc >= cut else cut + 0.05
        out[(x, y)] = 3 if sc < cuts[0] else 2 if sc < cuts[1] else 1
    return out


def _round_hem(pts):
    """Lift the two outer pixels of the bottom row, so hems curve instead of ending square."""
    bot = max(y for _, y in pts)
    xs = [x for x, y in pts if y == bot]
    return [p for p in pts if not (p[1] == bot and p[0] in (min(xs), max(xs)))]


def _rect(x, y, w, h):
    return [(i, j) for j in range(y, y + h) for i in range(x, x + w)]


def _rows(spec):
    return [(x, y) for y, x0, x1 in spec for x in range(x0, x1 + 1)]


def _limb(y0, y1, cx0, cx1, w0, w1):
    pts = []
    for y in range(y0, y1 + 1):
        f = (y - y0) / max(1, y1 - y0)
        cx = cx0 + (cx1 - cx0) * f
        w = round(w0 + (w1 - w0) * f)
        x0 = math.floor(cx - w / 2 + 0.5)
        pts += [(x, y) for x in range(x0, x0 + w)]
    return pts


def _trapezoid(y0, y1, a0, a1, b0, b1, sway=0):
    """Rows from y0 to y1, x from a0..a1 at the top to b0..b1 at the bottom."""
    pts = []
    for y in range(y0, y1 + 1):
        f = (y - y0) / max(1, y1 - y0)
        off = round(sway * max(0.0, (f - 0.55) / 0.45))
        xa, xb = round(a0 + (b0 - a0) * f), round(a1 + (b1 - a1) * f)
        pts += [(x + off, y) for x in range(xa, xb + 1)]
    return pts


def _line(x0, y0, x1, y1):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    return [(round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n)) for k in range(n + 1)]


def _mirror(pts):
    return [(W - 1 - x, y) for x, y in pts]


# ---------------------------------------------------------------- the look

def _prep(look):
    def col(k):
        v = look.get(k, DEFAULT.get(k))
        if not isinstance(v, (list, tuple)):
            v = DEFAULT.get(k)
        return tuple(v) if v is not None else None

    style = look.get("hair_style", "long" if look.get("long_hair") else "short")
    beard = look.get("beard", "full" if style == "beard" else None)
    style = {"short": "untidy", "bald": "cropped", "beard": "cropped"}.get(style, style)
    L = {
        "style": style,
        "beard": beard,
        "garment": look.get("garment", "tunic"),
        "build": look.get("build", "normal"),
        "tall": int(look.get("tall", 0)),
        "boot_h": int(look.get("boot_h", 5)),
        "sleeves": look.get("sleeves", "long"),
        "apron_style": look.get("apron_style", "cloth"),
        "hat": look.get("hat"),
        "sword": look.get("sword"),
        "bow": look.get("bow", False),
        "brows": look.get("brows", False),
        "lashes": look.get("lashes", False),
        "blush": look.get("blush", False),
        "mouth": look.get("mouth", "flat"),
        "eyes_style": look.get("eyes_style"),
        "ears": look.get("ears"),
        "gaunt": look.get("gaunt", False),
        "scar": look.get("scar", False),
        "belt": look.get("belt", True) is not False,
    }
    R = {k: _ramp(col(k)) for k in ("skin", "hair", "body", "legs", "boots", "belt", "buckle",
                                    "lining", "scabbard", "strap", "bow", "trim", "hat_color", "eyes")}
    for k in ("coat", "cloak", "apron", "stole", "ribbon", "sword_color"):
        R[k] = _ramp(col(k)) if look.get(k) else None
    if L["sword"] and not R["sword_color"]:
        R["sword_color"] = _ramp(SWORDS.get(L["sword"], SWORDS["steel"]))
    R["white"] = _ramp((246, 244, 250))
    R["blush"] = _ramp(_mix(col("skin"), (232, 96, 104), 0.38))
    R["feather"] = _ramp((206, 70, 56))
    R["string"] = _ramp((226, 220, 200))
    R["clasp"] = _ramp((206, 212, 224))
    return L, R


# ---------------------------------------------------------------- hair

# Hair is a fan of locks growing from the crown. Each style gives, per view,
# the base line of the hair's lower edge (x, rows below the head top), where
# the locks fan from, how wide a lock is, and how far each lock's tip hangs.
_HAIR = {
    "untidy": {
        "front": ([(5, 11), (7, 12), (8, 9), (10, 6), (15.5, 5), (21, 6), (23, 9), (24, 12), (26, 11)],
                  (15.5, -4), 0.27, 3),
        "back": ([(6, 11), (8, 14), (15.5, 14), (23, 14), (25, 11)], (15.5, 1), 0.43, 2),
        "side": ([(6, 6), (8, 5), (11, 5), (12, 6), (13, 9), (15, 9), (16, 9), (17, 12), (19, 14), (24, 14), (25, 12)],
                 (17, -3), 0.31, 3),
    },
    "neat": {
        "front": ([(6, 9), (8, 9), (10, 6), (13, 4), (16, 5), (21, 6), (23, 8), (25, 9)], (12.5, -4), 0.31, 1),
        "back": ([(6, 10), (8, 12), (23, 12), (25, 10)], (14.5, 1), 0.43, 1),
        "side": ([(7, 6), (12, 5), (13, 8), (16, 9), (17, 11), (19, 13), (24, 13), (25, 11)], (18, -3), 0.33, 1),
    },
    "bun": {
        "front": ([(6, 13), (8, 12), (9, 7), (12, 4), (15.5, 3), (19, 4), (22, 7), (23, 12), (25, 13)],
                  (15.5, -4), 0.31, 1),
        "back": ([(6, 12), (8, 14), (23, 14), (25, 12)], (15.5, 6), 0.47, 1),
        "side": ([(7, 7), (9, 5), (12, 4), (14, 8), (16, 11), (18, 13), (24, 13), (25, 12)], (22, 5), 0.37, 1),
    },
    "long": {
        "front": ([(5, 19), (6, 23), (7, 24), (8, 14), (9, 8), (11, 6), (15.5, 4), (20, 6), (22, 8), (23, 14), (24, 24),
                   (25, 23), (26, 19)], (15.5, -4), 0.31, 2),
        "back": ([(5, 15), (6, 20), (8, 23), (15.5, 25), (23, 23), (25, 20), (26, 15)], (15.5, 1), 0.33, 3),
        "side": ([(7, 7), (9, 6), (12, 5), (13, 8), (14, 20), (16, 24), (20, 26), (23, 24), (25, 19)],
                 (17, -3), 0.33, 2),
    },
    "mane": {
        "front": ([(5, 19), (6, 23), (7, 24), (8, 13), (9, 7), (12, 3), (15.5, 2), (19, 3), (22, 7), (23, 13),
                   (24, 24), (25, 23), (26, 19)], (15.5, -4), 0.31, 2),
        "back": ([(5, 14), (7, 19), (10, 23), (15.5, 24), (21, 23), (24, 19), (26, 14)], (15.5, 1), 0.27, 3),
        "side": ([(7, 6), (9, 4), (12, 3), (13, 7), (14, 20), (16, 24), (20, 26), (23, 24), (25, 19)],
                 (17, -3), 0.33, 2),
    },
    "cropped": {
        "front": ([(6, 8), (8, 7), (10, 5), (21, 5), (23, 7), (25, 8)], (15.5, -4), 0.31, 1),
        "back": ([(6, 8), (9, 10), (22, 10), (25, 8)], (15.5, 1), 0.47, 1),
        "side": ([(7, 6), (12, 5), (14, 8), (16, 8), (17, 10), (24, 11), (25, 10)], (18, -3), 0.35, 1),
    },
}


def _interp(ctrl, x):
    if x < ctrl[0][0] or x > ctrl[-1][0]:
        return None
    for (xa, ya), (xb, yb) in itertools.pairwise(ctrl):
        if xa <= x <= xb:
            return ya + (yb - ya) * ((x - xa) / (xb - xa) if xb > xa else 0)
    return None


def _head_rows(hy, side=False):
    if side:
        spec = [(0, 12, 18), (1, 10, 20), (2, 9, 22), (3, 8, 22)] + [(i, 8, 23) for i in range(4, 13)]
        spec += [(13, 8, 23), (14, 8, 22), (15, 9, 21), (16, 10, 20), (17, 12, 18)]
    else:
        spec = [(0, 12, 19), (1, 10, 21), (2, 9, 22), (3, 8, 23)] + [(i, 7, 24) for i in range(4, 13)]
        spec += [(13, 8, 23), (14, 8, 23), (15, 9, 22), (16, 10, 21), (17, 12, 19)]
    return [(y + hy, a, b) for y, a, b in spec]


def _hair_top(x, hy, side=False):
    """The top of the hair mass at column x (one pixel proud of the skull)."""
    ext = ([(-1, 12, 19), (0, 10, 21), (1, 8, 23), (2, 7, 24), (4, 6, 25)] if side else
           [(-1, 12, 19), (0, 9, 22), (1, 7, 24), (3, 6, 25), (5, 5, 26)])
    for dy, a, b in ext:
        if a <= x <= b:
            return hy + dy
    return None


def _lock(x, y, ox, oy, w):
    """Which lock (x, y) is in, and where across it (0 lit edge .. 1 shadowed edge)."""
    a = (x + 0.5 - ox) / (y - oy + 7) / w
    return math.floor(a), a - math.floor(a)


def _hair_mass(c, L, R, hy, view):
    style = L["style"]
    spec = _HAIR.get(style, _HAIR["untidy"])[view]
    ctrl, (ox, oy), w, depth = spec
    oy += hy
    pts = {}
    for x in range(4, 28):
        base = _interp(ctrl, x)
        top = _hair_top(x, hy, view == "side")
        if base is None or top is None:
            continue
        _, t = _lock(x, hy + base, ox, oy, w)
        bot = hy + round(base + depth * (1 - abs(2 * t - 1)))
        for y in range(top, bot + 1):
            pts[(x, y)] = None
    if style == "untidy":  # cowlicks
        extra = ([(12, hy - 2), (13, hy - 2), (19, hy - 2), (8, hy - 1), (23, hy)] if view != "side" else
                 [(13, hy - 2), (14, hy - 2), (19, hy - 2), (22, hy - 1), (25, hy + 2), (25, hy + 3)])
        for p in extra:
            pts[p] = None
    rows = {}
    for x, y in pts:
        r = rows.setdefault(y, [x, x])
        r[0], r[1] = min(r[0], x), max(r[1], x)
    c.draw(pts, R["hair"], "hair", idx=2, sep=1)
    for x, y in pts:
        _, t = _lock(x, max(y, oy + 1), ox, oy, w)
        i = 3 if t < 0.3 else 2 if t < 0.74 else 1
        xl, xr = rows[y]
        g = (x - xl) / max(1, xr - xl)
        if g > 0.68 and i > 1:
            i -= 1
        elif g < 0.3 and y < hy + 6 and i == 2:
            i = 3
        if hy <= y <= hy + 2 and t < 0.32 and g < 0.5 and view != "back":
            i = 4
        if view == "back" and hy + 1 <= y <= hy + 2 and t < 0.3 and g < 0.45:
            i = 4
        if t > 0.88 and y > oy + 4:
            i = 0 if y > hy + 8 and g > 0.4 else 1
        c.tone(x, y, i)
    return set(pts)
def _hair(c, L, R, hy, view):
    style = L["style"]
    hr = R["hair"]
    if style == "bald_fringe":
        if view == "side":
            c.draw(_rows([(hy + y, 16, 23) for y in range(6, 13)]), hr, "hair", shade=(0.5, 0.5), sep=1)
        elif view == "front":
            c.draw(_rows([(hy + y, 6, 8) for y in range(5, 13)]), hr, "hair", shade=(0.6, 0.4), sep=1)
            c.draw(_rows([(hy + y, 23, 25) for y in range(5, 13)]), hr, "hair",
                   shade=(0.3, 0.4, (0.05, 0.4)), sep=1)
        else:
            pts = _rows([(hy + y, 6, 25) for y in range(5, 12)]
                        + [(hy + 12, 7, 24), (hy + 13, 8, 23), (hy + 14, 9, 22), (hy + 15, 11, 20)])
            c.draw(pts, hr, "hair", shade=(0.7, 0.3, (0.2, 0.6)), sep=1)
            for x, y in pts:  # combed locks
                if x % 3 == 0 and y > hy + 6:
                    c.tone(x, y, 1)
        return
    _hair_mass(c, L, R, hy, view)

    if style == "bun":
        if view == "front":
            c.draw(_rows([(hy - 3, 13, 18), (hy - 2, 12, 19)]), hr, "hair", shade=(0.6, 0.4))
            c.tone(13, hy - 3, 4)
            c.tone(14, hy - 3, 3)
        elif view == "back":
            pts = _rows([(hy + 4, 13, 18), (hy + 5, 12, 19), (hy + 6, 12, 19), (hy + 7, 12, 19),
                         (hy + 8, 12, 19), (hy + 9, 13, 18)])
            c.draw(pts, hr, "bun", shade=(0.6, 0.4, (0.25, 0.7)), sep=0)
            for x, y in ((14, 6), (15, 7), (16, 7), (17, 6)):
                c.tone(x, hy + y, 1)
            c.tone(13, hy + 5, 4)
        else:
            pts = _rows([(hy + 3, 22, 24), (hy + 4, 21, 25), (hy + 5, 21, 25), (hy + 6, 21, 25),
                         (hy + 7, 22, 24)])
            c.draw(pts, hr, "bun", shade=(0.6, 0.4, (0.25, 0.7)), sep=0)
            c.tone(22, hy + 4, 4)
    if style == "long":
        rb = R["ribbon"]
        if view == "front":  # the temple braids
            for x in (8, 23):
                for k, y in enumerate(range(hy + 4, hy + 11)):
                    c.tone(x + (k % 2 if x == 8 else -(k % 2)), y, 3 if k % 2 == 0 else 1)
        elif view == "back":
            for k in range(6):
                for x in (8 + k, 23 - k):
                    y = hy + 6 + k // 2
                    c.tone(x, y, 3 if k % 2 == 0 else 0)
                    c.tone(x, y + 1, 1)
            if rb:  # the ribbon where the braids meet
                c.draw(_rows([(hy + 8, 12, 14), (hy + 8, 17, 19), (hy + 9, 13, 18), (hy + 10, 12, 14),
                              (hy + 10, 17, 19)]), rb, "ribbon", shade=(0.6, 0.4), sep=0)
                c.set(15, hy + 9, rb, 0)
                c.set(16, hy + 9, rb, 1)
                c.draw([(14, hy + 11), (14, hy + 12), (17, hy + 11), (17, hy + 12), (13, hy + 13),
                        (18, hy + 13)], rb, "ribbon", idx=2)
        else:
            for k, x in enumerate(range(11, 20)):
                c.tone(x, hy + 6 + k // 3, 3 if k % 2 == 0 else 0)
            if rb:
                c.draw(_rows([(hy + 5, 20, 21), (hy + 6, 19, 22), (hy + 7, 20, 21), (hy + 8, 20, 20),
                              (hy + 9, 21, 21)]), rb, "ribbon", shade=(0.6, 0.4), sep=0)
                c.set(20, hy + 6, rb, 0)


# ---------------------------------------------------------------- ears

_EAR_FRONT = [(7, 12), (6, 12), (6, 11), (5, 11), (5, 10), (4, 10), (4, 9), (3, 9), (3, 8), (2, 7)]
_EAR_SIDE = [(15, 12), (16, 12), (15, 11), (16, 11), (17, 11), (17, 10), (18, 10), (18, 9), (19, 9),
             (19, 8), (20, 8), (21, 7)]


def _elf_ears(c, R, hy, view):
    sk = R["skin"]
    if view == "side":
        pts = [(x, hy + y) for x, y in _EAR_SIDE]
        c.draw(pts, sk, "ear", idx=2, sep=1)
        for x, y in ((16, 11), (17, 10), (18, 9)):
            c.set(x, hy + y, sk, 1)
        for x, y in ((15, 11), (19, 8), (21, 7)):
            c.set(x, hy + y, sk, 3)
        return
    for side in (0, 1):
        pts = [(x if side == 0 else W - 1 - x, hy + y) for x, y in _EAR_FRONT]
        c.draw(pts, sk, "ear", idx=2 if side == 0 else 1, sep=1)
        upper = [(x, y) for x, y in pts if not c.has(x, y - 1, "ear")]
        for x, y in upper:
            c.tone(x, y, 3 if side == 0 else 2)
        if view == "front":  # the inner fold
            for x, y in ((5, 10), (4, 9)):
                c.tone(x if side == 0 else W - 1 - x, hy + y, 1 if side == 0 else 0)


# ---------------------------------------------------------------- face

def _face_front(c, L, R, hy):
    sk, ey = R["skin"], R["eyes"]
    kind = L["eyes_style"] == "kind"
    for ex in (11, 19):
        y = hy + 11
        outer = ex - 1 if ex == 11 else ex + 2
        if kind:
            c.set(ex, y + 1, ey, 0)
            c.set(ex + 1, y + 1, ey, 0)
            c.set(outer, y + 2, ey, 0)
        elif L["eyes_style"] == "stern":  # a heavy lid over a level gaze
            c.set(ex, y, sk, 1)
            c.set(ex + 1, y, sk, 1)
            c.set(ex, y + 1, ey, 0)
            c.set(ex + 1, y + 1, ey, 0)
            c.set(outer, y + 1, ey, 0)
            c.set(ex, y + 2, ey, 2)
            c.set(ex + 1, y + 2, ey, 1)
        else:
            c.set(ex, y, ey, 0)
            c.set(ex + 1, y, ey, 0)
            c.set(ex, y + 1, R["white"], 3)
            c.set(ex + 1, y + 1, ey, 2)
            c.set(ex, y + 2, ey, 1)
            c.set(ex + 1, y + 2, ey, 0)
            if L["lashes"]:
                c.set(outer, y, ey, 0)
        if L["brows"]:
            by = hy + 9 if kind else hy + 10
            bi = 3 if kind else 0
            c.set(ex, by, R["hair"], bi)
            c.set(ex + 1, by, R["hair"], bi)
            if L["eyes_style"] == "stern":
                c.set(outer, by, R["hair"], bi)
            if kind:
                c.set(outer, by + 1, R["hair"], 2)
    c.set(16, hy + 13, sk, 1)
    if L["blush"]:
        for x in (10, 11, 20, 21):
            c.set(x, hy + 14, R["blush"], 2)
    if L["mouth"] == "smile":
        c.set(14, hy + 15, sk, 1)
        c.set(15, hy + 16, sk, 0)
        c.set(16, hy + 16, sk, 0)
        c.set(17, hy + 15, sk, 1)
    else:
        c.set(15, hy + 15, sk, 1)
        c.set(16, hy + 15, sk, 1)
    if L["scar"]:
        c.set(17, hy + 16, R["blush"], 1)
        c.set(18, hy + 15, R["blush"], 1)


def _face_side(c, L, R, hy):
    sk, ey = R["skin"], R["eyes"]
    c.set(7, hy + 13, sk, 2)  # nose
    c.set(8, hy + 14, sk, 1)
    kind = L["eyes_style"] == "kind"
    if kind:
        c.set(10, hy + 12, ey, 0)
        c.set(11, hy + 12, ey, 0)
        c.set(12, hy + 13, ey, 0)
    elif L["eyes_style"] == "stern":
        c.set(9, hy + 11, R["hair"], 0)
        c.set(10, hy + 11, R["hair"], 0)
        c.set(11, hy + 11, R["hair"], 1)
        c.set(10, hy + 12, ey, 0)
        c.set(10, hy + 13, ey, 2)
    else:
        c.set(10, hy + 11, ey, 0)
        c.set(11, hy + 11, ey, 0)
        c.set(10, hy + 12, ey, 2)
        c.set(10, hy + 13, ey, 0)
        if L["lashes"]:
            c.set(9, hy + 11, ey, 0)
    if L["brows"]:
        for x in (9, 10, 11):
            c.set(x, hy + (9 if kind else 10), R["hair"], 3 if kind else 1)
    if L["blush"]:
        c.set(11, hy + 14, R["blush"], 2)
        c.set(12, hy + 14, R["blush"], 2)
    c.set(9, hy + 15, sk, 0)
    if L["style"] not in ("long", "bun"):  # an ear
        c.draw([(15, hy + 11), (16, hy + 11), (15, hy + 12), (16, hy + 12), (16, hy + 13)],
               sk, "ear", idx=2, sep=1)
        c.set(15, hy + 11, sk, 3)
        c.set(16, hy + 12, sk, 1)


def _beard(c, L, R, hy, view):
    hr = R["hair"]
    kind = L["beard"]
    if not kind or view == "back":
        return
    if view == "front":
        spec = [(hy + 12, 7, 8), (hy + 12, 23, 24), (hy + 13, 7, 9), (hy + 13, 22, 24),
                (hy + 14, 8, 13), (hy + 14, 18, 23), (hy + 15, 8, 13), (hy + 15, 18, 23),
                (hy + 16, 9, 22), (hy + 17, 10, 21), (hy + 18, 11, 20)]
        if kind == "long":
            spec += [(hy + 19, 11, 20), (hy + 20, 12, 19), (hy + 21, 12, 19), (hy + 22, 13, 18),
                     (hy + 23, 14, 17)]
        c.draw(_rows(spec), hr, "beard", shade=(0.6, 0.4, (0.15, 0.6)), sep=1)
        c.draw(_rows([(hy + 14, 13, 18)]), hr, "beard", shade=(0.6, 0.4))  # moustache
        c.set(15, hy + 15, R["skin"], 0)
        c.set(16, hy + 15, R["skin"], 0)
        for x in (12, 15, 18):
            c.tone(x, hy + 17, 1)
            c.tone(x + 1, hy + 18, 1)
    else:
        spec = [(hy + 12, 13, 14), (hy + 13, 12, 14), (hy + 14, 9, 14), (hy + 15, 8, 14),
                (hy + 16, 8, 13), (hy + 17, 9, 13), (hy + 18, 10, 12)]
        if kind == "long":
            spec += [(hy + 19, 10, 13), (hy + 20, 10, 13), (hy + 21, 11, 13), (hy + 22, 11, 12)]
        c.draw(_rows(spec), hr, "beard", shade=(0.6, 0.4, (0.15, 0.6)), sep=1)
        c.set(9, hy + 15, R["skin"], 0)


def _mitre(c, R, hy, view):
    m, t = R["hat_color"], R["trim"]
    if view == "side":
        spec = [(-2, 14, 15), (-1, 13, 17), (0, 12, 18), (1, 11, 19), (2, 10, 20), (3, 9, 21), (4, 9, 21),
                (5, 8, 22), (6, 8, 22)]
    else:
        spec = [(-2, 15, 16), (-1, 13, 18), (0, 12, 19), (1, 11, 20), (2, 10, 21), (3, 9, 22), (4, 9, 22),
                (5, 8, 23), (6, 8, 23)]
    c.draw(_rows([(hy + y, a, b) for y, a, b in spec]), m, "hat", shade=(0.7, 0.3, (0.3, 0.75)), sep=0)
    c.draw(_rows([(hy + y, a, b) for y, a, b in spec[-2:]]), t, "hat", shade=(0.7, 0.3, (0.2, 0.75)))
    if view in ("front", "back"):
        c.draw(_rows([(hy + y, 15, 16) for y in range(-1, 5)]), t, "hat", shade=(0.6, 0.4, (0.5, 0.9)))
        if view == "front":
            c.draw(_rows([(hy + 1, 13, 18)]), t, "hat", shade=(0.7, 0.3, (0.3, 0.8)))
            c.set(15, hy + 1, t, 4)
        else:  # the lappets
            for x in (14, 19):
                c.draw(_rect(x - 1, hy + 7, 2, 11), t, "lappet", shade=(0.6, 0.4, (0.4, 0.8)), sep=1)
                c.draw([(x - 1, hy + 17), (x, hy + 17)], R["feather"], "lappet", idx=1)
    else:
        c.draw(_rows([(hy + y, 10, 11) for y in range(1, 5)] + [(hy, 11, 12)]), t, "hat",
               shade=(0.6, 0.4, (0.5, 0.9)))
        c.draw(_rect(20, hy + 7, 2, 10), m, "lappet", shade=(0.6, 0.4), sep=0)
        c.draw(_rect(20, hy + 16, 2, 2), t, "lappet", idx=2)


# ---------------------------------------------------------------- front and back

def _sword_front(c, R, ty, back):
    """Hanging at the character's left hip: screen right from the front."""
    sw, sc = R["sword_color"], R["scabbard"]
    scab = []
    for k in range(13):
        x = 22 + k * 2 // 12 if not back else 21 - k * 4 // 12
        scab += [(x, ty + 10 + k), (x + 1, ty + 10 + k)]
    hilt = [(21, ty + 6), (21, ty + 7), (20, ty + 7), (21, ty + 8), (20, ty + 8)]
    guard = [(19, ty + 9), (20, ty + 9), (21, ty + 9), (22, ty + 9), (23, ty + 9)]
    if back:
        scab, hilt, guard = _mirror(scab), _mirror(hilt), _mirror(guard)
    c.draw(scab, sc, "scabbard", shade=(0.6, 0.4, (0.3, 0.7)), sep=0)
    c.set(*scab[-1], sw, 2)
    c.set(*scab[-2], sw, 2)
    c.draw(hilt, R["strap"], "hilt", shade=(0.7, 0.3), sep=0)
    c.draw(guard, sw, "guard", shade=(0.8, 0.2, (0.3, 0.7)), sep=0)
    c.set(*hilt[0], sw, 4)


def _rummage_arms(c, L, R, ty, pose):
    """An open satchel at the belt: one hand holds it, the other digs in it (0, 1) or in the coat (2)."""
    sleeve = R["coat"] or R["body"]
    c.draw(_rows([(ty + 8, 11, 20)] + [(y, 10, 21) for y in range(ty + 9, ty + 15)] + [(ty + 15, 11, 20)]),
           R["strap"], "bag", shade=(0.6, 0.4, (0.2, 0.7)), sep=0)
    for x in range(12, 20):
        c.set(x, ty + 9, R["strap"], 0, "bag")  # its dark mouth
    c.set(15, ty + 13, R["buckle"], 3)
    c.set(16, ty + 13, R["buckle"], 2)
    hand = ((18, ty + 5), (17, ty + 8), (17, ty + 4))[pose]
    for shoulder, elbow, wrist, cuts in (((7, ty + 2), (6, ty + 8), (9, ty + 11), (0.3, 0.75)),
                                         ((24, ty + 2), (25, ty + 7), (hand[0] + 3, hand[1] + 1), (0.0, 0.45))):
        pts = {(x + dx, y + dy) for a, b in ((shoulder, elbow), (elbow, wrist))
               for x, y in _line(*a, *b) for dx in (-1, 0, 1) for dy in (0, 1)}
        c.draw(pts, sleeve, "arm", shade=(0.8, 0.2, cuts), sep=0)
    c.draw(_rect(9, ty + 11, 3, 3), R["skin"], "hand", shade=(0.8, 0.2, (0.3, 0.75)), sep=0)
    if pose == 0:  # out of the bag again, with nothing in it
        c.draw(_rect(hand[0] - 1, hand[1], 3, 3), R["skin"], "hand", shade=(0.8, 0.2, (0.0, 0.45)), sep=0)


def _front(c, L, R, frame, back):
    pose = frame - RUMMAGE if frame >= RUMMAGE else None
    frame = 0 if pose is not None else frame
    bob = 1 if frame else 0
    st = (0, 1, -1)[frame]
    T = L["tall"]
    b = 1 if L["build"] == "broad" else 0
    hy, ty, hip = 3 - min(T, 1) + bob, 21 - T + bob, 35 + bob
    gar = L["garment"]
    long_skirt = gar in ("dress", "robe")
    fwd = (st == 1, st == -1)
    body = R["body"]
    coat, cloak = R["coat"], R["cloak"]

    # Behind everything: arrows and bow tip over the shoulders.
    if L["bow"] and not back:
        c.draw([(9, ty - 5), (10, ty - 5), (9, ty - 4), (10, ty - 4), (9, ty - 3), (10, ty - 3)],
               R["feather"], "fletch", shade=(0.6, 0.4))
        c.draw(_rows([(ty - 2, 8, 11), (ty - 1, 8, 11)]), R["strap"], "quiver", shade=(0.6, 0.4))
        top = [(24, ty - 9), (25, ty - 9), (25, ty - 8), (26, ty - 8), (26, ty - 7), (27, ty - 7), (27, ty - 6),
               (27, ty - 5), (28, ty - 5), (28, ty - 4), (28, ty - 3), (28, ty - 2), (27, ty - 1), (27, ty)]
        c.draw(top, R["bow"], "bow", shade=(0.5, 0.5, (0.3, 0.7)))
        c.set(24, ty - 9, R["bow"], 4)
        c.draw(_line(25, ty - 8, 25, ty), R["string"], "string", idx=1)
        low = [(5, ty + 13), (5, ty + 14), (4, ty + 14), (4, ty + 15), (4, ty + 16), (5, ty + 16), (5, ty + 17),
               (6, ty + 17), (6, ty + 18)]
        c.draw(low, R["bow"], "bow", shade=(0.5, 0.5, (0.3, 0.7)))
    if cloak and not back:
        c.draw(_trapezoid(ty + 2, 42, 8, 23, 7, 24, st), cloak, "cloakback", shade=(0.6, 0.4, (0.1, 0.5)), dim=1)

    # Legs and boots.
    if long_skirt:
        for i, x0 in enumerate((11, 17)):
            bot = 45 if (st and not fwd[i]) else 46
            c.draw(_rect(x0, 43, 4, bot - 42), R["boots"], "boot", shade=(0.7, 0.3))
    else:
        for i, x0 in enumerate((11, 17)):
            bot = 44 if (st and not fwd[i]) else 46
            leg = _limb(hip - 1, bot, x0 + 2 + (0.5 if i == 0 else -0.5), x0 + 2, 5, 3)
            c.draw(leg, R["legs"], "leg", shade=(0.8, 0.2, (0.3, 0.7) if i == 0 else (0.05, 0.5)))
            bh = L["boot_h"]
            bx = x0 - 1 if i == 0 else x0
            boot = [p for p in _rect(bx, bot - bh + 1, 5, bh)
                    if p not in ((bx if i == 0 else bx + 4, bot), (bx if i == 0 else bx + 4, bot - bh + 2))]
            if bh >= 7:  # the boot narrows at the ankle under its cuff
                boot = [p for p in boot if not (p[1] in (bot - 3, bot - 4) and p[0] == (bx if i == 0 else bx + 4))]
            c.draw(boot, R["boots"], "boot",
                   shade=(0.7, 0.3, (0.3, 0.7) if i == 0 else (0.1, 0.55)), sep=0)
            c.tone(bx + 1 if i == 0 else bx + 2, bot - 1, 3)
            for x in range(bx, bx + 5):
                c.tone(x, bot - bh + 1, 3 if x < bx + 3 else 2)
                c.tone(x, bot, 1)
            if bh >= 7:  # a turned-down cuff
                for x in range(bx, bx + 5):
                    c.tone(x, bot - bh + 2, 0 if x == bx + 2 else 1)

    # Body: tunic, dress or robe.
    if gar == "dress":
        bod = _rows([(ty, 11, 20)] + [(y, 10, 21) for y in range(ty + 1, ty + 9)])
        skirt = _round_hem(_trapezoid(ty + 9, 44, 10, 21, 7, 24, st))
    elif gar == "robe":
        bod = _rows([(ty, 10, 21)])
        skirt = _round_hem(_trapezoid(ty + 1, 44, 9, 22, 6, 25, st))
    else:
        bod = _rows([(ty, 11 - b, 20 + b), (ty + 1, 10 - b, 21 + b)]
                    + [(y, 9 - b, 22 + b) for y in range(ty + 2, hip - 2)])
        skirt = _round_hem(_trapezoid(hip - 2, hip, 9 - b, 22 + b, 8 - b, 23 + b, st))
    c.draw(bod + skirt, body, "body", shade=(0.74, 0.26, (0.16, 0.66)), sep=0)
    sk_rows = {}
    for x, y in skirt:
        sk_rows.setdefault(y, []).append(x)
    yb = max(sk_rows)
    for x in sk_rows[yb]:
        c.tone(x, yb, 1)
    if long_skirt:  # pleats
        y0 = min(sk_rows) + 3
        for fx in (12, 15, 19):
            for y in range(y0, yb):
                f = (y - y0) / max(1, yb - y0)
                x = round(fx + (fx - 15.5) * f * 0.3) + round(st * max(0.0, (f - 0.55) / 0.45))
                c.tone(x, y, 1)
                if c.has(x - 1, y, "body"):
                    c.tone(x - 1, y, 3 if fx < 16 else 2)
    else:
        for fx in (13, 18):
            for y in range(ty + 11, hip + 1):
                c.tone(fx + (st if y >= hip - 1 else 0), y, 1)
    if not back:  # a laced neckline
        for x, y, i in ((14, 0, 1), (15, 0, 0), (16, 0, 0), (17, 0, 1), (15, 1, 0), (16, 1, 0), (15, 2, 1),
                        (16, 2, 1), (15, 3, 1)):
            c.tone(x, ty + y, i)
        if gar == "tunic":
            c.tone(16, ty + 1, 3)
            c.tone(15, ty + 2, 3)
            c.tone(16, ty + 3, 3)

    if L["belt"] and gar != "robe" and not (R["apron"] and L["apron_style"] == "leather"):
        x0, x1 = (10, 21) if gar == "dress" else (9 - b, 22 + b)
        c.draw(_rect(x0, ty + 8, x1 - x0 + 1, 2), R["belt"], "belt", shade=(0.8, 0.2, (0.15, 0.7)))
        if not back:
            c.draw(_rect(15, ty + 8, 2, 2), R["buckle"], "buckle", shade=(0.6, 0.4, (0.3, 0.8)))
            c.set(15, ty + 8, R["buckle"], 4)

    # Stole and chasuble cross.
    if R["stole"]:
        sto = R["stole"]
        if back:
            c.draw(_rect(15, ty, 2, 43 - ty), sto, "stole", shade=(0.6, 0.4, (0.5, 0.9)))
            c.draw(_rect(11, ty + 4, 10, 2), sto, "stole", shade=(0.3, 0.7, (0.2, 0.7)))
        else:
            for x in (11, 19):
                c.draw(_rect(x, ty + 1, 2, 42 - ty), sto, "stole", shade=(0.6, 0.4, (0.5, 0.9)), sep=1)
                for dx, dy in ((0, -4), (1, -4), (0, -3), (1, -3), (-1, -3), (2, -3), (0, -2), (1, -2)):
                    c.set(x + dx, 42 + dy, R["feather"], 1 if dy == -3 else 2)

    # Aprons.
    if R["apron"]:
        ap = R["apron"]
        if L["apron_style"] == "leather":
            if not back:
                pts = _rows([(y, 11, 20) for y in range(ty + 2, ty + 9)]) + _trapezoid(ty + 9, 41, 10, 21, 10, 21, st)
                c.draw(pts, ap, "apron", shade=(0.7, 0.3, (0.18, 0.68)), sep=0)
                for y in range(ty + 2, ty + 9):
                    c.tone(11, y, 3)
                for x in range(12, 20):
                    c.tone(x, ty + 13, 0)
                c.tone(15, ty + 14, 0)
                c.tone(15, ty + 15, 0)
                for y in range(ty + 16, 39):
                    c.tone(12, y, 3 if y % 3 else 2)
                for x in range(10, 22):
                    if (x * 5) % 3 == 0:
                        c.tone(x, 39 + (x % 2), 0)
                c.draw([(11, ty), (11, ty + 1), (20, ty), (20, ty + 1)], R["strap"], "strap", idx=1)
                for x in (12, 19):
                    c.set(x, ty + 2, R["buckle"], 3)
            else:
                c.draw(_line(10, ty, 21, ty + 8) + _line(21, ty, 10, ty + 8), R["strap"], "strap", idx=1, sep=1)
                c.draw(_rect(10, ty + 8, 12, 2), R["strap"], "strap", shade=(0.8, 0.2))
        else:
            if not back:
                pts = _rows([(y, 12, 19) for y in range(ty + 2, ty + 8)]) + _trapezoid(ty + 8, 41, 10, 21, 9, 22, st)
                c.draw(pts, ap, "apron", shade=(0.7, 0.3, (0.22, 0.72)), sep=1)
                for x in range(10, 22):
                    c.tone(x, ty + 8, 3)
                for y in range(ty + 11, 41):
                    c.tone(13 + (st if y > 37 else 0), y, 1)
                    c.tone(18 + (st if y > 37 else 0), y, 1)
                c.draw([(12, ty), (12, ty + 1), (19, ty), (19, ty + 1)], ap, "apron", idx=1)
            else:
                c.draw(_rect(10, ty + 8, 12, 1), ap, "apron", idx=3)
                c.draw(_rows([(ty + 7, 12, 14), (ty + 7, 17, 19), (ty + 8, 13, 18), (ty + 9, 12, 14),
                              (ty + 9, 17, 19), (ty + 10, 14, 14), (ty + 11, 14, 14), (ty + 10, 17, 17),
                              (ty + 11, 17, 18), (ty + 12, 13, 13)]),
                       ap, "bow", shade=(0.6, 0.4, (0.3, 0.75)), sep=0)
                c.draw(_line(12, ty, 15, ty + 7) + _line(19, ty, 16, ty + 7), ap, "apron", idx=2, sep=1)

    if L["sword"] and not coat:
        _sword_front(c, R, ty, back)

    # Coat panels (front) or the whole back of the coat with its hood.
    if coat:
        lin = R["lining"]
        hemc = 39 + bob
        if back:
            pts = _trapezoid(ty, hemc, 8 - b, 23 + b, 7 - b, 24 + b, st)
            c.draw(pts, coat, "coat", shade=(0.7, 0.3, (0.16, 0.66)), sep=0)
            for y in range(hemc - 5, hemc + 1):
                c.tone(15 + (st if y > hemc - 2 else 0), y, 0)
            for x in range(7, 25):
                c.tone(x + st, hemc, 1)
            hood = _rows([(ty - 1, 11, 20), (ty, 10, 21), (ty + 1, 10, 21), (ty + 2, 10, 21), (ty + 3, 11, 20),
                          (ty + 4, 11, 20), (ty + 5, 12, 19), (ty + 6, 14, 17)])
            for fx in (11, 20):  # folds falling from the shoulder blades
                for y in range(ty + 9, hemc):
                    c.tone(fx + (1 if fx > 15 else -1) * ((y - ty - 9) // 5) + (st if y > hemc - 2 else 0), y, 1)
                    c.tone(fx + 1 + (1 if fx > 15 else -1) * ((y - ty - 9) // 5) + (st if y > hemc - 2 else 0), y, 3)
            c.draw(hood, coat, "hood", shade=(0.6, 0.4, (0.15, 0.55)), sep=0)
            for x, y in hood:
                if y == ty + 6 or (x, y + 1) not in hood:
                    c.tone(x, y, 0)
            for x, y in _rows([(ty - 1, 11, 20), (ty, 10, 10), (ty, 21, 21), (ty + 1, 10, 10), (ty + 1, 21, 21)]):
                c.set(x, y, lin, 3 if x < 17 else 2, "hood")
            for x, y in _rows([(ty, 11, 20)]):
                c.set(x, y, lin, 1 if x % 2 else 2, "hood")
            for x, y in ((15, ty + 2), (16, ty + 3), (15, ty + 4), (16, ty + 5)):
                c.tone(x, y, 1)
        else:
            for side in (0, 1):
                xs = (8 - b, 12) if side == 0 else (19, 23 + b)
                pts = _trapezoid(ty, hemc, xs[0], xs[1], xs[0] - (1 if side == 0 else 0),
                                 xs[1] + (1 if side == 1 else 0), st)
                c.draw(pts, coat, "coat", shade=(0.7, 0.3, (0.2, 0.62) if side == 0 else (0.0, 0.42)), sep=0)
                edge = 12 if side == 0 else 19
                fold = 10 - b if side == 0 else 21 + b
                for y in range(ty + 11, hemc):
                    c.tone(fold + (st if y >= hemc - 1 else 0), y, 1)
                    if side == 0 and y < hemc - 1:
                        c.tone(fold - 1 + (y - ty - 11) // 4, y, 3 if (y - ty) % 2 else 2)
                if side == 0:
                    for y in range(ty + 2, ty + 8):
                        c.tone(9 - b, y, 3)
                for y in range(ty + 1, hemc + 1):
                    c.set(edge + (st if y >= hemc - 1 else 0), y, lin, 3 if side == 0 else 2, "lining")
                    # stitched pockets / toggles down the front edge
                    if y in (ty + 4, ty + 7) and side == 1:
                        c.set(edge + 1, y, R["buckle"], 2)
                if side == 0:
                    for x in range(xs[0] + 1, xs[1]):
                        c.tone(x, ty + 12, 0 if x in (xs[0] + 1, xs[1] - 1) else 1)
            for x in range(7 - b, 25 + b):
                c.tone(x + st, hemc, 1)
            fur = _rows([(ty - 1, 9, 22), (ty, 8, 23), (ty + 1, 9, 12), (ty + 1, 19, 22), (ty + 2, 11, 12),
                         (ty + 2, 19, 20)])
            c.draw(fur, lin, "fur", shade=(0.6, 0.4, (0.35, 0.8)), sep=0)
            for x, y in fur:
                if (x + y) % 2 == 0:
                    c.tone(x, y, 4 if x < 16 else 3)
        if L["sword"]:
            _sword_front(c, R, ty, back)

    # Arms.
    if pose is not None:
        _rummage_arms(c, L, R, ty, pose)
    elif not cloak:
        sleeve = coat or body
        for i in (0, 1):
            aw = 3 + b
            ax = 6 - 2 * b if i == 0 else 23 + b
            sw = (1 if fwd[1 - i] else -1) if st else 0
            a1 = ty + 10 + sw
            cx = ax + (aw - 1) / 2
            out = -0.6 if i == 0 else 0.6
            pts = _limb(ty + 1, a1, cx - out * 0.6, cx + out, aw + 1, aw)
            pts = [p for p in pts if not (p[1] == ty + 1 and p[0] in (min(q[0] for q in pts if q[1] == ty + 1),
                                                                      max(q[0] for q in pts if q[1] == ty + 1)))]
            ax = round(cx + out - (aw - 1) / 2)
            cuts = (0.3, 0.75) if i == 0 else (0.0, 0.45)
            if L["sleeves"] == "rolled":
                mid = ty + 5
                c.draw([p for p in pts if p[1] <= mid], sleeve, "arm", shade=(0.8, 0.2, cuts), sep=0)
                c.draw([p for p in pts if p[1] > mid], R["skin"], "arm", shade=(0.8, 0.2, cuts), sep=0)
                for x in range(ax, ax + aw):
                    c.tone(x, mid, 3)
            else:
                if L["sleeves"] == "wide":
                    pts += [(ax - 1 if i == 0 else ax + aw, y) for y in range(a1 - 3, a1 + 1)]
                    pts += [(ax + aw if i == 0 else ax - 1, y) for y in range(a1 - 1, a1 + 1)]
                c.draw(pts, sleeve, "arm", shade=(0.8, 0.2, cuts), sep=0)
                for x, y in pts:
                    if y == a1:
                        if coat:
                            c.set(x, y, R["lining"], 3 if i == 0 else 2)
                        else:
                            c.tone(x, y, 1)
            hand = _rect(ax, a1 + 1, aw, 3)
            hand.remove((ax, a1 + 3))
            hand.remove((ax + aw - 1, a1 + 3))
            hand.append((ax + (aw - 1) // 2, a1 + 3))
            c.draw(hand, R["skin"], "hand", shade=(0.8, 0.2, cuts), sep=0)

    # Cloak over the shoulders.
    if cloak:
        if back:
            pts = _rows([(ty - 1, 11, 20), (ty, 9, 22)]) + _trapezoid(ty + 1, 42, 7, 24, 6, 25, st)
            c.draw(pts, cloak, "cloak", shade=(0.7, 0.3, (0.14, 0.62)), sep=0)
            for fx in (10, 15, 20):
                for y in range(ty + 6, 42):
                    f = (y - ty - 6) / (42 - ty - 6)
                    c.tone(round(fx + (fx - 15.5) * 0.2 * f) + round(st * max(0, (f - .55) / .45)), y, 1)
            for x in range(6, 26):
                c.tone(x + st, 42, 1)
        else:
            for side in (0, 1):
                if side == 0:
                    pts = _rows([(ty, 9, 12), (ty + 1, 7, 11)]) + _trapezoid(ty + 2, 41, 6, 10, 5, 10, st)
                else:
                    pts = _rows([(ty, 19, 22), (ty + 1, 20, 24)]) + _trapezoid(ty + 2, 41, 21, 25, 21, 26, st)
                c.draw(pts, cloak, "cloak", shade=(0.7, 0.3, (0.25, 0.7) if side == 0 else (0.0, 0.45)), sep=0)
                edge = 10 if side == 0 else 21
                for y in range(ty + 3, 42):
                    c.tone(edge + (st if y > 37 else 0), y, 0 if side == 0 else 1)
                for x in range(5, 27):
                    c.tone(x, 41, 1)
            c.draw(_rows([(ty + 9, 10, 11), (ty + 10, 10, 11), (ty + 9, 20, 21), (ty + 10, 20, 21)]),
                   R["skin"], "hand", shade=(0.6, 0.4), sep=0)
            c.draw([(15, ty), (16, ty), (15, ty + 1), (16, ty + 1)], R["clasp"], "clasp",
                   shade=(0.6, 0.4, (0.3, 0.8)), sep=0)

    # The bow: a strap across the chest, or bow and quiver on the back.
    if L["bow"]:
        if not back:
            ln = _line(10, ty + 1, 21, ty + 9)
            c.draw(ln + [(x + 1, y) for x, y in ln], R["strap"], "strap", shade=(0.6, 0.4, (0.3, 0.8)), sep=0)
        else:
            arc = []
            for k in range(22):
                f = k / 21
                x = round(8 + 15 * f - 3 * math.sin(math.pi * f))
                y = round(ty - 4 + 19 * f + 2 * math.sin(math.pi * f))
                arc += [(x, y), (x + 1, y)]
            c.draw(_line(10, ty - 4, 24, ty + 14), R["string"], "string", idx=1)
            c.draw(arc, R["bow"], "bow", shade=(0.5, 0.5, (0.3, 0.75)), sep=0)
            qv = _rows([(y, 19, 22) for y in range(ty - 2, ty + 11)])
            c.draw(qv, R["strap"], "quiver", shade=(0.8, 0.2, (0.25, 0.7)), sep=0)
            for x in range(19, 23):
                c.tone(x, ty - 2, 4 if x < 21 else 3)
                c.tone(x, ty + 5, 0)
            c.draw(_rows([(ty - 5, 19, 22), (ty - 4, 19, 22), (ty - 3, 20, 21)]), R["feather"], "fletch",
                   shade=(0.6, 0.4), sep=0)
            c.set(20, ty - 5, R["white"], 3)

    # Head, hair and face.
    head = _head_rows(hy)
    if back:
        head = head[:14] + [(hy + 14, 10, 21), (hy + 15, 12, 19), (hy + 16, 13, 18), (hy + 17, 13, 18)]
    c.draw(_rows(head), R["skin"], "head", shade=(0.76, 0.3, (0.1, 0.84)), sep=0)
    if back:
        for x, y in _rows([(hy + 14, 10, 21), (hy + 15, 12, 19), (hy + 16, 13, 18), (hy + 17, 13, 18)]):
            c.tone(x, y, 1 if y < hy + 17 else 0)
        _hair(c, L, R, hy, "back")
    else:
        _hair(c, L, R, hy, "front")
        for (x, y), q in list(c.px.items()):
            if q[2] == "head" and c.has(x, y - 1, "hair") and c.has(x, y + 1, "head") and c.px[(x, y + 1)][1] > 2:
                c.tone(x, y + 1, 2)
        for x in (11, 12, 19, 20):
            if c.has(x, hy + 10, "head"):
                c.tone(x, hy + 10, 1)
        _face_front(c, L, R, hy)
        if L["gaunt"]:  # hollow cheeks and a hard jaw
            for x, y in ((10, 14), (21, 14), (11, 15), (20, 15)):
                c.set(x, hy + y, R["skin"], 1)
        _beard(c, L, R, hy, "front")
    if L["hat"] == "mitre":
        _mitre(c, R, hy, "back" if back else "front")
    if L["ears"] == "elf":
        _elf_ears(c, R, hy, "back" if back else "front")
    c.fray(("coat", "cloak", "cloakback", "apron", "body"))


# ---------------------------------------------------------------- side

def _side(c, L, R, frame, far):
    """Facing left. `far`: the character's left side (and sword) is away from us."""
    bob = 1 if frame else 0
    st = (0, 1, -1)[frame]
    T = L["tall"]
    b = 1 if L["build"] == "broad" else 0
    hy, ty, hip = 3 - min(T, 1) + bob, 21 - T + bob, 35 + bob
    gar = L["garment"]
    long_skirt = gar in ("dress", "robe")
    body, coat, cloak = R["body"], R["coat"], R["cloak"]
    near_foot, far_foot = {0: (16, 15), 1: (12, 19), -1: (19, 12)}[st]
    near_hand, far_hand = {0: (16, 15), 1: (19, 12), -1: (12, 19)}[st]
    sway = 1 if st else 0

    def arm(hx, dim, part):
        a1 = ty + 10
        pts = _limb(ty + 1, a1, 16, hx, 4 + b, 3 + b)
        sleeve = coat or body
        if L["sleeves"] == "rolled":
            c.draw([p for p in pts if p[1] <= ty + 5], sleeve, part, shade=(0.8, 0.2, (0.3, 0.75)), sep=0, dim=dim)
            c.draw([p for p in pts if p[1] > ty + 5], R["skin"], part, shade=(0.8, 0.2, (0.3, 0.75)), sep=0, dim=dim)
        else:
            if L["sleeves"] == "wide":
                pts += [(x + d, y) for x, y in pts if y >= a1 - 2 for d in (-1, 1)]
            c.draw(pts, sleeve, part, shade=(0.8, 0.2, (0.3, 0.75)), sep=0, dim=dim)
            if coat:
                for x, y in pts:
                    if y == a1:
                        c.set(x, y, R["lining"], 3 - dim)
        hand = _rect(round(hx) - 1, a1 + 1, 3, 3)
        hand.remove((round(hx) + 1, a1 + 3))
        c.draw(hand, R["skin"], part + "hand", shade=(0.7, 0.3, (0.3, 0.75)), sep=0, dim=dim)

    def scabbard(behind):
        sw, sc = R["sword_color"], R["scabbard"]
        pts = []
        for x, y in _line(13, ty + 10, 23, ty + 19):
            pts += [(x, y), (x, y + 1)]
        if behind:
            c.draw([p for p in pts if p[0] >= 19], sc, "scabbard", shade=(0.5, 0.5), dim=1)
            c.draw([(9, ty + 7), (10, ty + 8), (10, ty + 9)], sw, "hilt", idx=2)
            return
        c.draw(pts, sc, "scabbard", shade=(0.5, 0.5, (0.3, 0.75)), sep=0)
        c.set(23, ty + 19, sw, 2)
        c.set(23, ty + 20, sw, 1)
        c.draw([(10, ty + 6), (10, ty + 7), (11, ty + 7), (11, ty + 8)], R["strap"], "hilt", idx=1, sep=0)
        c.draw([(12, ty + 7), (12, ty + 8), (13, ty + 8), (13, ty + 9), (12, ty + 10), (14, ty + 8)], sw,
               "guard", shade=(0.6, 0.4, (0.4, 0.8)), sep=0)
        c.set(9, ty + 5, sw, 4)
        c.set(10, ty + 5, sw, 3)

    # Behind: far arm, far leg, a sword on the far hip, the bow on the back.
    if st:
        arm(far_hand, 1, "farm")
    if L["sword"] and far:
        scabbard(True)
    if long_skirt:
        for fx, near in ((far_foot, False), (near_foot, True)):
            bot = 45 if (st and fx > 16) else 46
            c.draw(_rect(fx - 3, bot - 1, 5, 2), R["boots"], "foot", shade=(0.7, 0.3), dim=0 if near else 1)
    else:
        for fx, near in ((far_foot, False), (near_foot, True)):
            bot = 45 if (st and fx > 16) else 46
            dim = 0 if near else 1
            pts = _limb(hip - 1, bot, 16 if near else 15, fx, 4, 4)
            c.draw(pts, R["legs"], "leg" if near else "fleg", shade=(0.75, 0.25, (0.3, 0.7)), dim=dim,
                   sep=0 if near else None)
            bh = L["boot_h"]
            bpts = [p for p in pts if p[1] > bot - bh] + [(fx - 3, bot), (fx - 3, bot - 1), (fx - 4, bot)]
            c.draw(bpts, R["boots"], "boot" if near else "fboot", shade=(0.7, 0.3, (0.3, 0.7)), dim=dim, sep=0)
            for x in range(fx - 4, fx + 3):
                c.tone(x, bot, max(0, 1 - dim))
            top = bot - bh + 1
            for x, y in bpts:
                if y == top:
                    c.tone(x, y, 3 - dim)
                if bh >= 7 and y == top + 1:
                    c.tone(x, y, 1 - dim)
    if L["bow"]:
        arc = [(round(20 + 4 * math.sin(math.pi * k / 23)), ty - 5 + k) for k in range(24)]
        c.draw(_line(20, ty - 5, 20, ty + 18), R["string"], "string", idx=1)
        c.draw(arc + [(x - 1, y) for x, y in arc[3:-3]], R["bow"], "bow", shade=(0.5, 0.5, (0.3, 0.75)))

    # Body.
    if gar == "dress":
        bod = _rows([(ty, 12, 19)] + [(y, 11, 20) for y in range(ty + 1, ty + 9)])
        skirt = _round_hem(_trapezoid(ty + 9, 44, 11, 20, 9, 22, sway * 2))
    elif gar == "robe":
        bod = _rows([(ty, 12, 19)])
        skirt = _round_hem(_trapezoid(ty + 1, 44, 11, 20, 9, 22, sway * 2))
    else:
        bod = _rows([(ty, 12, 19 + b)] + [(y, 11 - b, 20 + b) for y in range(ty + 1, hip - 2)])
        skirt = _trapezoid(hip - 2, hip, 11 - b, 20 + b, 10 - b, 21 + b, sway)
    c.draw(bod + skirt, body, "body", shade=(0.72, 0.28, (0.2, 0.68)), sep=0)
    rows = {}
    for x, y in skirt:
        rows.setdefault(y, []).append(x)
    yb, yt = max(rows), min(rows)
    for x in rows[yb]:
        c.tone(x, yb, 1)
    if long_skirt:
        for fx in (14, 18):
            for y in range(yt + 4, yb):
                f = (y - yt) / (yb - yt)
                c.tone(fx + round(f * (fx - 15)) // 2 + round(2 * sway * max(0, (f - .55) / .45)), y, 1)
    else:
        for y in range(ty + 11, hip + 1):
            c.tone(17 + (sway if y >= hip - 1 else 0), y, 1)
    if L["belt"] and gar != "robe" and not (R["apron"] and L["apron_style"] == "leather"):
        x0, x1 = (11, 20) if gar == "dress" else (11 - b, 20 + b)
        c.draw(_rect(x0, ty + 8, x1 - x0 + 1, 2), R["belt"], "belt", shade=(0.8, 0.2, (0.15, 0.7)))
        c.draw(_rect(x0, ty + 8, 1, 2), R["buckle"], "buckle", idx=3)
    if R["stole"]:
        c.draw(_rect(11, ty + 1, 2, 42 - ty), R["stole"], "stole", shade=(0.6, 0.4, (0.5, 0.9)), sep=1)
        for dx, dy in ((0, -4), (1, -4), (0, -3), (1, -3), (0, -2), (1, -2)):
            c.set(11 + dx, 42 + dy, R["feather"], 1 if dy == -3 else 2)
    if R["apron"]:
        ap = R["apron"]
        if L["apron_style"] == "leather":
            c.draw(_rows([(y, 10, 12) for y in range(ty + 2, 41)]), ap, "apron", shade=(0.5, 0.5, (0.3, 0.75)), sep=0)
            c.draw(_line(12, ty + 2, 17, ty) + _line(13, ty + 9, 20, ty + 9), R["strap"], "strap", idx=1)
        else:
            c.draw(_rows([(y, 10, 11) for y in range(ty + 2, 42)]), ap, "apron", shade=(0.5, 0.5, (0.3, 0.75)), sep=1)
            c.draw(_rect(12, ty + 8, 9, 1), ap, "apron", idx=3)
            c.draw(_rows([(ty + 7, 20, 22), (ty + 8, 21, 22), (ty + 9, 20, 22), (ty + 10, 21, 21),
                          (ty + 11, 22, 22)]), ap, "bow", shade=(0.6, 0.4), sep=0)

    # Coat.
    if coat:
        lin = R["lining"]
        hemc = 39 + bob
        pts = _rows([(ty, 13, 20)]) + _trapezoid(ty + 1, hemc, 12, 21 + b, 12, 22 + b, sway * 2)
        c.draw(pts, coat, "coat", shade=(0.65, 0.35, (0.2, 0.66)), sep=0)
        for y in range(ty + 1, hemc + 1):
            f = (y - ty - 1) / (hemc - ty - 1)
            c.set(12 + round(2 * sway * max(0, (f - .55) / .45)), y, lin, 3, "lining")
        for x in range(12, 25):
            c.tone(x, hemc, 1)
        for y in range(ty + 10, hemc):
            c.tone(18 + (sway if y > hemc - 4 else 0), y, 1)
        hood = _rows([(ty - 1, 17, 20), (ty, 17, 22), (ty + 1, 18, 23), (ty + 2, 18, 23), (ty + 3, 19, 23),
                      (ty + 4, 19, 22), (ty + 5, 20, 21)])
        c.draw(hood, coat, "hood", shade=(0.5, 0.5, (0.2, 0.65)), sep=0)
        for x, y in ((18, ty - 1), (19, ty - 1), (20, ty - 1), (21, ty), (22, ty), (23, ty + 1)):
            c.set(x, y, lin, 3, "hood")
        fur = _rows([(ty - 1, 12, 17), (ty, 11, 16), (ty + 1, 12, 13), (ty + 2, 12, 13)])
        c.draw(fur, lin, "fur", shade=(0.6, 0.4, (0.35, 0.8)), sep=0)
        for x, y in fur:
            if (x + y) % 2 == 0:
                c.tone(x, y, 4)
    if L["sword"] and not far:
        scabbard(False)

    # Near arm, then a cloak over the back.
    if cloak:
        pts = _rows([(ty - 1, 14, 19), (ty, 13, 21)]) + _trapezoid(ty + 1, 41, 14, 22, 15, 24, sway * 2)
        c.draw(pts, cloak, "cloak", shade=(0.6, 0.4, (0.2, 0.66)), sep=0)
        for fx in (17, 21):
            for y in range(ty + 6, 41):
                f = (y - ty - 6) / (41 - ty - 6)
                c.tone(fx + round(f * 1.5) + round(2 * sway * max(0, (f - .55) / .45)), y, 1)
        for x in range(14, 27):
            c.tone(x, 41, 1)
        c.draw([(12, ty), (12, ty + 1)], R["clasp"], "clasp", shade=(0.5, 0.5), sep=0)
        if st:
            arm(near_hand, 0, "arm")
            c.draw(_rows([(ty - 1, 14, 19), (ty, 13, 21), (ty + 1, 14, 21), (ty + 2, 14, 21), (ty + 3, 15, 21)]),
                   cloak, "cloak", shade=(0.6, 0.4, (0.2, 0.66)), sep=0)
        else:
            c.draw(_rect(round(near_hand) - 2, ty + 9, 3, 3), R["skin"], "hand", shade=(0.6, 0.4), sep=0)
    else:
        arm(near_hand, 0, "arm")
    if L["bow"]:
        c.draw(_line(13, ty, 20, ty + 9) + _line(14, ty, 21, ty + 9), R["strap"], "strap",
               shade=(0.6, 0.4, (0.3, 0.8)))
        c.draw(_rows([(y, 20, 22) for y in range(ty - 2, ty + 9)]), R["strap"], "quiver",
               shade=(0.6, 0.4, (0.3, 0.7)), sep=0)
        c.draw(_rows([(ty - 5, 20, 22), (ty - 4, 20, 22), (ty - 3, 21, 21)]), R["feather"], "fletch",
               shade=(0.6, 0.4), sep=0)
        c.set(21, ty - 5, R["white"], 3)

    # Head.
    c.draw(_rows(_head_rows(hy, side=True)), R["skin"], "head", shade=(0.7, 0.3, (0.12, 0.8)), sep=0)
    _hair(c, L, R, hy, "side")
    _face_side(c, L, R, hy)
    if L["gaunt"]:
        c.set(11, hy + 15, R["skin"], 1)
        c.set(12, hy + 14, R["skin"], 1)
    if L["ears"] == "elf":
        _elf_ears(c, R, hy, "side")
    _beard(c, L, R, hy, "side")
    if L["hat"] == "mitre":
        _mitre(c, R, hy, "side")
    c.fray(("coat", "cloak", "apron", "body"))


def person(look, facing="down", frame=0):
    if look.get("sprite") == "phoenix":
        return _phoenix(look, facing, frame)
    if look.get("sprite") == "longboat":
        return longboat()
    if look.get("sprite") == "boulder":
        return boulder()
    if look.get("sprite") == "owl":
        return _owl(look, facing, frame)
    if look.get("sprite") == "serpent":
        return _serpent(facing, frame)
    if look.get("sprite") == "leviathan":
        img = enemies.enemy("leviathan")
        return pygame.transform.flip(img, True, False) if facing == "left" else img
    if look.get("sprite") == "ziz":
        img = enemies.enemy("ziz")
        return pygame.transform.flip(img, True, False) if facing == "right" else img
    if look.get("sprite") == "aicra":
        img = pygame.transform.scale_by(enemies.enemy("aicra"), 0.5)
        return pygame.transform.flip(img, True, False) if facing == "left" else img
    L, R = _prep(look)
    c = _Canvas()
    if facing in ("left", "right"):
        _side(c, L, R, frame, far=(facing == "right"))
        img = c.render()
        img = pygame.transform.flip(img, True, False) if facing == "right" else img
    else:
        _front(c, L, R, frame, back=(facing == "up"))
        img = c.render()
    return laden(img, look, facing)


def laden(img, look, facing):
    """What they have on them besides their clothes, over a figure drawn here or in a sheet."""
    if look.get("serpent"):
        img = _round_the_shoulders(img, facing)
    if look.get("in_arms"):
        img = _in_his_arms(img, facing)
    return _with_trident(img, facing) if look.get("sword") == "trident" else img


def _with_trident(img, facing):
    """Slung across the back: behind him, unless it is his back we see."""
    out = pygame.Surface(img.get_size(), pygame.SRCALPHA)
    if facing != "up":
        out.blit(trident(), (0, 0))
        out.blit(img, (0, 0))
    else:
        out.blit(img, (0, 0))
        out.blit(trident(), (0, 0))
    return out


SERPENT = [(40, 62, 46), (70, 104, 68), (108, 146, 92), (152, 184, 124), (196, 212, 152)]
BELLY = [(150, 142, 92), (206, 198, 138)]


def _scaly(s, x, y, r):
    """One turn of a thick green body, pale yellow underneath."""
    for px, py in ellipse_pixels(x, y, r, r):
        if 0 <= px < s.get_width() and 0 <= py < s.get_height():
            i = 4 if py < y - r * 0.5 else 3 if py < y else 2
            s.set_at((px, py), BELLY[1 if px < x else 0] if py > y + r * 0.45 else SERPENT[i - ((px + py) % 4 == 0)])


def _serpent_head(s, x, y, way):
    for px, py in ellipse_pixels(x, y, 5, 3.6):
        s.set_at((px, py), SERPENT[4 if py < y - 1 else 3] if py < y + 2 else BELLY[1])
    if way:
        fill(s, SERPENT[2], round(x + 4 * way - 1), round(y - 1), 3, 3)
        fill(s, (232, 196, 92), round(x + way), round(y - 2), 2, 2)
        fill(s, (150, 50, 56), round(x + 7 * way), round(y + 1), 2, 1)
    else:
        for side in (-3, 2):
            fill(s, (232, 196, 92), round(x + side), round(y - 1), 2, 2)
    for side in (-2, 1):  # her horns, no longer the size of towers
        fill(s, (222, 212, 182), round(x + side - 2 * way), round(y - 6), 1, 3)


def _serpent(facing, frame):
    """Serpirca at the smallest she can go: forty feet of snake, in coils."""
    s = pygame.Surface((48, 40), pygame.SRCALPHA)
    way = {"left": -1, "right": 1}.get(facing, 0)
    sway = (0, 2, -2)[frame % 3]
    for n, (y, half) in enumerate(((33, 19), (27, 16), (21, 12))):
        for k in range(-half, half + 1, 2):
            _scaly(s, 24 + k + (sway if n % 2 else -sway) // 2, y + 2 * math.sin(k * 0.35 + n), 5)
    for k in range(9):
        _scaly(s, 24 + way * k * 1.1 + sway * k / 9, 19 - k * 1.3, 4)
    if facing != "up":
        _serpent_head(s, 24 + way * 10 + sway, 8, way)
    return outline(s)


def _round_the_shoulders(img, facing):
    """Serpirca carried: over both shoulders and down the back."""
    s = pygame.Surface(img.get_size(), pygame.SRCALPHA)
    side = facing in ("left", "right")
    for k in range(-9 if not side else -5, 10 if not side else 6):
        _scaly(s, 16 + k, 25 + abs(k) * 0.35, 2.6)
    for k in range(9):
        _scaly(s, (24 if facing != "left" else 11) - (k // 4), 28 + k, 2.4)
    if facing != "up":
        _serpent_head(s, 8 if facing != "right" else 24, 24, -1 if facing != "right" else 1)
    out = img.copy()
    out.blit(outline(s), (0, 0))
    return out


# Amelia, lying across his arms: h hair, H its light, s skin, S its shade, e a closed eye, d dress, D its folds,
# l its light, a his arm, b her shoes. The second is what shows past his back.
IN_HIS_ARMS = (
    "...hhhh.........................",
    "..hHHHhhh..............ddd......",
    ".hHHhhsssS...........dddldd.....",
    ".hHhhsseessddd....dddddlddDd....",
    ".hhhhsssssdllddddddlllddD.Ddd...",
    ".hhhhSssSddddddddddddddD...dd...",
    ".hHhhaaaaaDDddddddDDaaaa...Dd...",
    ".hHh.aaaaaaDDDDDDDaaaaaa...ss...",
    ".hhh..s....DDDDDD..........sS...",
    "..hh..s....................bb...",
    "..h........................bbb..",
)
PAST_HIS_BACK = (
    "...hhh..........................",
    "..hHHhh.........................",
    ".hHHhhs..................ddd....",
    ".hHhhs...................dldd...",
    ".hhhh.....................Ddd...",
    ".hhh.......................dd...",
    ".hHh.......................Dd...",
    ".hh........................ss...",
    "..h........................sS...",
    "...........................bbb..",
)


def _in_his_arms(img, facing):
    """Amelia carried: her head on one side of him, her feet on the other."""
    colors = {"h": (152, 50, 29), "H": (209, 80, 42), "s": (240, 196, 156), "S": (212, 154, 114), "e": (96, 56, 56),
              "d": (63, 122, 85), "D": (43, 88, 63), "l": (96, 154, 114), "a": (138, 149, 168), "b": (141, 90, 52)}
    s = pygame.Surface(img.get_size(), pygame.SRCALPHA)
    for y, row in enumerate(PAST_HIS_BACK if facing == "up" else IN_HIS_ARMS):
        for x, key in enumerate(row):
            if key in colors:
                s.set_at((x, y + 25), colors[key])
    s = outline(s)
    if facing == "right":
        s = pygame.transform.flip(s, True, False)
    out = pygame.Surface(img.get_size(), pygame.SRCALPHA)
    for layer in ((s, img) if facing == "up" else (img, s)):
        out.blit(layer, (0, 0))
    return out


def trident():
    s = pygame.Surface((32, 48), pygame.SRCALPHA)
    gold, light = (190, 150, 74), (240, 210, 130)
    pygame.draw.line(s, gold, (8, 42), (25, 12), 2)
    pygame.draw.line(s, gold, (21, 9), (30, 14), 2)
    for x, y in ((21, 9), (25, 11), (29, 14)):
        pygame.draw.line(s, light, (x, y), (x + 3, y - 6), 1)
    return outline(s)


def longboat():
    """The pirates' rowing boat, broadside. Drawn over the people in it, so the hull hides their legs."""
    w, h = 84, 34
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    wood = _ramp((74, 54, 46))
    for x in range(1, w - 1):
        u = abs(x - w / 2) / (w / 2)
        top = round(13 - 10 * u ** 3)  # the ends sweep up
        bottom = round(29 - 15 * u ** 4)
        for y in range(top, bottom + 1):
            plank = (y - top) % 5
            i = 4 if y == top else 3 if y == top + 1 else 0 if plank == 0 else 2 if plank < 3 else 1
            if y > bottom - 3:
                i = 0
            if (x * 7 + y * 3) % 31 == 0 and i > 0:
                i -= 1
            s.set_at((x, y), wood[i])
    for x0 in (22, 58):  # oars
        pygame.draw.line(s, wood[4], (x0, 11), (x0 - 9, 30), 2)
        pygame.draw.line(s, wood[1], (x0 - 9, 28), (x0 - 11, 32), 3)
    return outline(s)


def boulder():
    """Three feet of loose rock, snow still on it."""
    s = pygame.Surface((38, 36), pygame.SRCALPHA)
    rock, snow = _ramp((92, 94, 108)), _ramp((206, 212, 224))
    for x, y in ellipse_pixels(18.5, 18, 16, 15):
        u, v = (x - 18.5) / 16, (y - 18) / 15
        face = math.sin(x * 0.55 + y * 0.2) + math.sin(y * 0.6 - x * 0.25)  # broken faces
        i = round(2.4 - 1.5 * (u + v) / 1.4 + 0.5 * face)
        s.set_at((x, y), snow[3] if v < -0.62 and face > -0.6 else rock[max(0, min(4, i))])
    return outline(s)


def _shield():
    """The Shield of Faith: long, pointed, and marked with a cross."""
    s = pygame.Surface((24, 34), pygame.SRCALPHA)
    metal = _ramp((206, 176, 104))
    for y in range(1, 33):
        wide = 10 if y < 14 else round(10 * (1 - ((y - 14) / 19) ** 1.8))
        for x in range(12 - wide, 12 + wide):
            edge = min(x - 12 + wide, 11 + wide - x, y - 1) < 2
            s.set_at((x, y), metal[3 if edge and x < 12 else 1 if edge else 2])
    pygame.draw.line(s, metal[4], (11, 5), (11, 27), 2)
    pygame.draw.line(s, metal[4], (5, 12), (18, 12), 2)
    return s


def _owl(look, facing, frame):
    """One of the Altaria. They stand about a foot tall; their king is another matter ("tall" is in pixels)."""
    h = look.get("tall", 15)
    k = h / 15
    w = round(13 * k)
    down, breast = _ramp(look["body"]), _ramp(look["breast"])
    s = pygame.Surface((w + 4, h + 4), pygame.SRCALPHA)
    cx, turned = (w + 4) / 2, facing in ("left", "right")
    for y in range(2, h + 1):
        for x in range(w + 4):
            u, v = (x + 0.5 - cx) / (w / 2), (y - 2) / (h - 2)
            half = 1 - 2.4 * (v - 0.62) ** 2 if v > 0.44 else 0.86 - 7 * (v - 0.24) ** 2  # a round body, a wide head
            if abs(u) > half * (0.86 if turned else 1):
                continue
            wing = abs(u) > 0.94 - 0.5 * v and v > 0.42 or facing == "up"
            scallop = (x + (y // 2) % 2 * 2) % 4 == 0 and y % 2 == 0
            ramp = down if wing or v < 0.42 else breast
            s.set_at((x, y), ramp[max(0, (3 if u < -0.2 else 2 if u < 0.45 else 1) - scallop)])
    if facing != "up":
        eye, r = 2 + 0.24 * (h - 2), max(1, round(2.1 * k))
        way = {"left": -1, "right": 1}.get(facing, 0)
        shift = 0.36 * way * w
        for side in (-1, 1) if not way else (-way,):
            ex = cx + shift / 2 + side * (0.2 if not way else 0.06) * w
            pygame.draw.circle(s, breast[4], (ex, eye), r + 0.5 * k)
            pygame.draw.circle(s, look["eyes"], (ex, eye), max(1, r * 0.7))
            pygame.draw.circle(s, (18, 14, 20), (ex, eye), max(0.6, r * 0.38))
        pygame.draw.polygon(s, (206, 160, 84), [(cx + shift - k, eye + k), (cx + shift + k, eye + k),
                                                (cx + shift, eye + 3.2 * k)])
    for side in (-1, 1):
        lifted = frame == (1 if side < 0 else 2)
        fill(s, (176, 130, 70), round(cx + side * 0.2 * w - k), h + 1 - lifted, max(2, round(2 * k)), 1)
        if k > 1:  # tufts, for a king
            tuft = [(cx + side * a * w, b) for a, b in ((0.2, 4), (0.42, 0), (0.4, 8))]
            pygame.draw.polygon(s, down[2], tuft)
    if "crown" in look:
        gold = _ramp(look["crown"])
        pygame.draw.rect(s, gold[2], (cx - 0.24 * w, 3, 0.48 * w, 3))
        for n in range(5):
            fill(s, gold[4 if n % 2 == 0 else 3], round(cx - 0.24 * w + n * 0.11 * w), 0 if n % 2 == 0 else 1, 2, 4)
    return outline(s)


def gear_icon(kind):
    """The white sword, or its black twin, point down: signs along the blade that no one can read.

    The pack also needs pictures of a trident, a bow and a suit of armour.
    """
    if kind == "trident":
        return pygame.transform.scale_by(trident().subsurface((6, 0, 26, 44)), 0.9)
    if kind == "bow":
        s = pygame.Surface((20, 42), pygame.SRCALPHA)
        pygame.draw.arc(s, (116, 84, 58), (-12, 2, 30, 38), -1.4, 1.4, 3)
        pygame.draw.line(s, (214, 206, 186), (5, 3), (5, 38))
        return outline(s)
    if kind == "armour":
        s = pygame.Surface((24, 34), pygame.SRCALPHA)
        steel = _ramp((132, 138, 150))
        pygame.draw.polygon(s, steel[2], [(3, 4), (8, 2), (15, 2), (20, 4), (22, 11), (18, 12), (18, 31), (5, 31),
                                          (5, 12), (1, 11)])
        pygame.draw.polygon(s, steel[3], [(6, 5), (11, 7), (11, 28), (6, 28)])
        for y in (18, 23, 27):
            pygame.draw.line(s, steel[1], (6, y), (17, y))
        return outline(s)
    if kind == "shield":
        return outline(_shield())
    s = pygame.Surface((11, 42), pygame.SRCALPHA)
    ramp = _ramp(SWORDS[kind])
    for y in range(12, 41):
        half = 1 if y < 38 else 0
        for x in range(5 - half, 6 + half):
            s.set_at((x, y), ramp[4] if x < 5 else ramp[3] if x == 5 else ramp[2])
        if y % 5 == 1 and y < 36:
            s.set_at((5, y), (120, 150, 190))
            s.set_at((5, y + 1), (150, 178, 210))
    pygame.draw.rect(s, ramp[3], (1, 10, 9, 2))
    pygame.draw.line(s, ramp[4], (1, 10), (9, 10))
    pygame.draw.rect(s, (92, 88, 98), (4, 3, 3, 7))
    for y in (4, 6, 8):
        pygame.draw.line(s, (142, 138, 148), (4, y), (6, y))
    pygame.draw.rect(s, ramp[4], (4, 1, 3, 2))
    return outline(s)


# ---------------------------------------------------------------- the Phoenix

# Amptavæen on the overworld: a burning bird about eagle size, hovering with a
# glow beneath him. 48x48; frames 0, 1, 2 are wings level, raised and swept down.
# Wings are an arm (shoulder to wrist) with a fan of primaries from the wrist
# and shorter secondaries along the arm; every feather burns from amber at the
# root to blood red at the tip.
PW, PH = 48, 48
_GLOW = ((150, 60, 30), (226, 128, 52), (250, 190, 100))
_EMBERS = ((255, 214, 130), (214, 96, 44), (150, 40, 32))
_BONE = (206, 184, 146)


def _flame(look):
    def col(k, d):
        v = look.get(k, d)
        return tuple(v) if isinstance(v, (list, tuple)) else d

    # Zones from the white-gold core out to blood-red feather tips.
    return [_ramp(col("core", (232, 194, 104))), _ramp(col("body", (204, 112, 48))),
            _ramp(col("tips", (146, 42, 34))), _ramp(col("blood", (92, 20, 30)))]


def _paint(c, cells, Z, part, sep=0, dim=0):
    """cells: {(x, y): (zone, shade)}. Draw them as one part, then colour each by zone."""
    c.draw(list(cells), Z[1], part, idx=2, sep=sep)
    for (x, y), (z, i) in cells.items():
        if c.has(x, y, part):
            c.set(x, y, Z[min(3, z + dim)], max(0, i - dim), part)


def _feather(x0, y0, angle, length, wide=2, z0=1):
    """One feather from (x0, y0) along `angle` (degrees, y down): wide at the root, a point at the tip."""
    a = math.radians(angle)
    dx, dy = math.cos(a), math.sin(a)
    cells = {}
    n = int(length * 2)
    for k in range(n + 1):
        u = k / n
        x, y = x0 + dx * length * u, y0 + dy * length * u
        z = min(3, z0 + (0 if u < 0.35 else 1 if u < 0.75 else 2))
        w = wide if u < 0.6 else 1
        for j in range(w):
            p = (round(x - dy * j * 0.9), round(y + dx * j * 0.9))
            i = 3 if j == 0 and u < 0.7 else 2 if j == 0 else 1
            if p not in cells or cells[p][0] > z:
                cells[p] = (z, i)
    return cells


def _wing(S, Wr, prim, sec, plen):
    """Shoulder S, wrist Wr, primaries fanning over the angle range `prim`, secondaries along `sec`."""
    cells = {}
    a0, a1 = prim
    for k in range(5):
        cells.update(_feather(Wr[0], Wr[1], a0 + (a1 - a0) * k / 4, plen - abs(k - 1.5) * 0.8, 2, 1))
    for k in range(4):
        f = 0.2 + k * 0.22
        bx, by = S[0] + (Wr[0] - S[0]) * f, S[1] + (Wr[1] - S[1]) * f
        cells.update(_feather(round(bx), round(by), sec, 5 + k * 0.7, 2, 1))
    if abs(S[1] - Wr[1]) < abs(S[0] - Wr[0]):  # a mostly level arm: thicken the line instead
        for x, y in _line(S[0], S[1], Wr[0], Wr[1]):
            for d in (-1, 0, 1):
                cells[(x, y + d)] = (0, 3 if d < 0 else 2 if d == 0 else 1)
    else:
        for x, y in _line(S[0], S[1], Wr[0], Wr[1]):
            for d in (-1, 0, 1):
                cells[(x + d, y)] = (0, 3 if d < 0 else 2 if d == 0 else 1)
    return cells


def _blob(cx, cy, rx, ry):
    cells = {}
    for x, y in ellipse_pixels(cx, cy, rx, ry):
        d = math.hypot((x - cx) / rx, (y - cy) / ry)
        lit = (x - cx) / rx + (y - cy) / ry
        z = 0 if d < 0.62 else 1
        i = 4 if d < 0.3 else 3 if lit < -0.35 else 2 if lit < 0.55 else 1
        cells[(x, y)] = (z, i)
    return cells


def _mirror_cells(cells, cx2):
    return {(cx2 - x, y): v for (x, y), v in cells.items()}


def _glow_and_embers(s, frame, facing, cx):
    glow = pygame.Surface((PW, PH), pygame.SRCALPHA)
    for rx, ry, col, a in ((12, 2.6, _GLOW[0], 50), (8, 1.8, _GLOW[1], 80), (4, 1.0, _GLOW[2], 120)):
        for x, y in ellipse_pixels(cx, 44.5, rx, ry):
            if 0 <= x < PW and 0 <= y < PH:
                glow.set_at((x, y), (*col, a))
    s.blit(glow, (0, 0), special_flags=pygame.BLEND_RGBA_MAX)
    k0 = "dlru".index(facing[0])
    for k in range(6):
        x = (5 + k * 13 + frame * 7 + k0 * 3) % 42 + 3
        y = (38 - k * 9 - frame * 4 + k0 * 2) % 32 + 4
        if s.get_at((x, y)).a == 0 and s.get_at((x, y + 1)).a == 0:
            s.set_at((x, y), (*_EMBERS[k % 3], 255 if k % 3 < 2 else 200))
            if k % 3 == 0 and s.get_at((x, y - 1)).a == 0:
                s.set_at((x, y - 1), (*_EMBERS[1], 150))


# Per frame: shoulder, wrist, primaries' angle range, secondaries' angle, primary length.
_FRONT_WING = (
    ((19, 18), (10, 14), (196, 150), 100, 11),
    ((19, 17), (13, 6), (236, 192), 140, 10),
    ((19, 19), (11, 25), (168, 118), 80, 10),
)
_SIDE_WING = (
    ((22, 19), (31, 12), (-48, 4), 62, 12),
    ((22, 18), (28, 7), (-118, -40), 30, 11),
    ((22, 20), (30, 28), (36, 92), -10, 10),
)


def _phoenix_front(c, Z, frame, back):
    bob = (0, 1, -1)[frame]
    cx = 23.5
    sway = (0, 1, -1)[frame]
    tail = {}
    for k in range(3):
        tail.update(_feather(23 + (k > 1), 26 + bob, 74 + k * 16 - sway * 4, 17 - abs(k - 1) * 2.5, 2, 1))
    if not back:
        _paint(c, tail, Z, "tail")
    S, Wr, prim, sec, plen = _FRONT_WING[frame]
    left = _wing((S[0], S[1] + bob), (Wr[0], Wr[1] + bob), prim, sec, plen)
    _paint(c, left, Z, "wing", dim=1 if back else 0)
    _paint(c, _mirror_cells(left, 47), Z, "wing2", dim=0 if back else 1)
    body = _blob(cx, 20 + bob, 4.6, 7.4)
    if back:
        body = {p: (1, i - (1 if i > 2 else 0)) for p, (z, i) in body.items()}
    _paint(c, body, Z, "body")
    if not back:  # chest feathers in scallops
        for x, y in body:
            if y > 19 + bob and (x + 2 * y) % 4 == 0 and c.px[(x, y)][1] >= 2:
                c.tone(x, y, c.px[(x, y)][1] - 1)
    else:
        _paint(c, tail, Z, "tail")
    head = _blob(cx, 10 + bob, 3.8, 3.6)
    if back:
        head = {p: (1, max(1, i - 1)) for p, (z, i) in head.items()}
    _paint(c, head, Z, "head")
    flick = (0, 1, -1)[frame]
    for x0, ang, ln in ((22, 250 - flick * 6, 6), (24, 272 + flick * 4, 7), (25, 292 - flick * 6, 6)):
        _paint(c, _feather(x0, 7 + bob, ang, ln, 2, 0), Z, "crest", sep=1)
    if not back:
        hy = 10 + bob
        for ex, bx in ((21, 20), (26, 27)):
            c.set(ex, hy, Z[3], 0, "eye")
            c.set(bx, hy - 1, Z[2], 1, "brow")
            c.set(ex, hy - 1, Z[2], 1, "brow")
        bone = _ramp(_BONE)
        c.draw([(23, hy + 1), (24, hy + 1), (23, hy + 2), (24, hy + 2), (24, hy + 3)], bone, "beak", idx=2, sep=0)
        c.set(23, hy + 1, bone, 3)
        c.set(24, hy + 3, bone, 0)


def _phoenix_side(c, Z, frame):
    bob = (0, 1, -1)[frame]
    sway = (0, 1, -1)[frame]
    S, Wr, prim, sec, plen = _SIDE_WING[frame]
    far = _wing((S[0] + 3, S[1] - 2 + bob), (Wr[0] + 3, Wr[1] - 2 + bob), prim, sec, plen - 1)
    _paint(c, far, Z, "farwing", dim=1)
    tail = {}
    for k in range(3):
        tail.update(_feather(29, 24 + bob, -8 + k * 14 + sway * 4, 17 - abs(k - 1) * 2.5, 2, 1))
    _paint(c, tail, Z, "tail")
    _paint(c, _blob(23, 23 + bob, 7.2, 4.4), Z, "body")
    neck = {(x, y): (0, 2) for x, y in _limb(17 + bob, 22 + bob, 14, 18, 4, 5)}
    _paint(c, neck, Z, "body")
    _paint(c, _blob(13, 16 + bob, 3.8, 3.5), Z, "head")
    flick = (0, 1, -1)[frame]
    for x0, ang, ln in ((14, 300 + flick * 6, 6), (15, 325 - flick * 5, 7), (16, 345 + flick * 4, 6)):
        _paint(c, _feather(x0, 13 + bob, ang, ln, 2, 0), Z, "crest", sep=1)
    hy = 16 + bob
    bone = _ramp(_BONE)
    c.draw([(9, hy), (8, hy), (7, hy + 1), (8, hy + 1), (7, hy + 2)], bone, "beak", idx=2, sep=0)
    c.set(9, hy, bone, 3)
    c.set(7, hy + 2, bone, 0)
    c.set(11, hy - 1, Z[3], 0, "eye")
    c.set(12, hy - 2, Z[2], 1, "brow")
    c.set(10, hy - 2, Z[2], 1, "brow")
    _paint(c, _wing((S[0], S[1] + bob), (Wr[0], Wr[1] + bob), prim, sec, plen), Z, "wing")


def _phoenix(look, facing, frame):
    Z = _flame(look)
    c = _Canvas(PW, PH)
    if facing in ("left", "right"):
        _phoenix_side(c, Z, frame)
    else:
        _phoenix_front(c, Z, frame, back=(facing == "up"))
    s = c.render()
    if facing == "right":
        s = pygame.transform.flip(s, True, False)
    _glow_and_embers(s, frame, facing, 23.5)
    return s
