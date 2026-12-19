"""Image loading, with drawn-in-code placeholders for anything not made yet.

To replace a placeholder, save a PNG with the right name and it is used
automatically:
  assets/tiles/<tile>.png          32x32, e.g. snow.png, water.png, pine.png
  assets/sprites/<name>.png        overworld characters, see person() below
  assets/sprites/<enemy>.png       battle enemies, e.g. pirate.png, aicra.png
"""
import math
import random

import pygame

from game import settings

T = settings.TILE
_cache = {}


def _load(path):
    if path.exists():
        return pygame.image.load(str(path)).convert_alpha()
    return None


def _cached(key, make):
    if key not in _cache:
        _cache[key] = make()
    return _cache[key]


# --------------------------------------------------------------------- tiles

def tile(name):
    def make():
        img = _load(settings.ASSETS / "tiles" / f"{name}.png")
        if img is not None:
            return pygame.transform.scale(img, (T, T)) if img.get_size() != (T, T) else img
        return _TILE_MAKERS.get(name, _missing)()
    return _cached(("tile", name), make)


def _surf(color=None):
    s = pygame.Surface((T, T), pygame.SRCALPHA)
    if color:
        s.fill(color)
    return s


def _speckle(s, colors, n, seed):
    rnd = random.Random(seed)
    for _ in range(n):
        s.set_at((rnd.randrange(T), rnd.randrange(T)), rnd.choice(colors))


def _snow():
    s = _surf((232, 244, 250))
    _speckle(s, [(214, 230, 240), (250, 252, 255)], 40, 1)
    return s


def _drift():
    # Deep snow: wild encounters happen here (like tall grass).
    s = tile("snow").copy()
    for x, y in ((4, 10), (18, 6), (10, 22), (24, 20)):
        pygame.draw.ellipse(s, (200, 218, 232), (x, y + 3, 12, 6))
        pygame.draw.ellipse(s, (255, 255, 255), (x, y, 12, 6))
    return s


def _path():
    s = _surf((196, 190, 178))
    _speckle(s, [(176, 168, 156), (214, 208, 198)], 70, 2)
    return s


def _water():
    s = _surf((40, 78, 120))
    for y in (6, 16, 26):
        for x in range(0, T, 12):
            pygame.draw.line(s, (78, 120, 168), (x + (y % 8), y), (x + (y % 8) + 5, y))
    return s


def _pine():
    s = tile("snow").copy()
    pygame.draw.rect(s, (92, 62, 40), (14, 24, 4, 7))
    for i, (w, y) in enumerate(((26, 16), (20, 10), (12, 4))):
        pygame.draw.polygon(s, (30, 82, 58), [(16 - w // 2, y + 10), (16 + w // 2, y + 10), (16, y - 2)])
        pygame.draw.line(s, (240, 248, 255), (16 - w // 4, y + 4), (16 + w // 4, y + 4), 2)
    return s


def _rock():
    s = tile("snow").copy()
    pygame.draw.ellipse(s, (96, 100, 110), (4, 8, 24, 20))
    pygame.draw.ellipse(s, (130, 134, 146), (7, 9, 16, 12))
    pygame.draw.ellipse(s, (245, 250, 255), (9, 8, 12, 5))
    return s


def _wall(base, line):
    def make():
        s = _surf(base)
        for y in range(0, T, 8):
            pygame.draw.line(s, line, (0, y), (T, y))
        pygame.draw.line(s, (0, 0, 0), (0, T - 1), (T, T - 1))
        return s
    return make


def _roof():
    s = _surf((128, 52, 44))
    for y in range(0, T, 6):
        pygame.draw.line(s, (96, 36, 32), (0, y), (T, y))
    pygame.draw.line(s, (240, 248, 255), (0, 1), (T, 1), 2)  # snow on the ridge
    return s


def _door():
    s = tile("wall").copy()
    pygame.draw.rect(s, (70, 44, 28), (8, 6, 16, 26))
    pygame.draw.rect(s, (50, 30, 18), (8, 6, 16, 26), 2)
    pygame.draw.circle(s, (220, 190, 90), (20, 20), 2)
    return s


def _chapel_door():
    s = tile("chapel").copy()
    pygame.draw.rect(s, (70, 44, 28), (8, 4, 16, 28), border_top_left_radius=8, border_top_right_radius=8)
    pygame.draw.circle(s, (220, 190, 90), (20, 20), 2)
    return s


def _pier():
    s = _surf((140, 104, 70))
    for x in range(0, T, 8):
        pygame.draw.line(s, (100, 72, 46), (x, 0), (x, T))
    return s


def _missing():
    s = _surf((255, 0, 255))
    pygame.draw.rect(s, (0, 0, 0), (0, 0, T // 2, T // 2))
    pygame.draw.rect(s, (0, 0, 0), (T // 2, T // 2, T // 2, T // 2))
    return s


_TILE_MAKERS = {
    "snow": _snow,
    "ice": lambda: _surf((180, 220, 240)),
    "drift": _drift,
    "path": _path,
    "water": _water,
    "pine": _pine,
    "rock": _rock,
    "wall": _wall((150, 110, 72), (118, 84, 54)),
    "chapel": _wall((226, 226, 218), (196, 196, 190)),
    "roof": _roof,
    "door": _door,
    "chapel_door": _chapel_door,
    "pier": _pier,
}


# ------------------------------------------------------------------- people

DIRS = ("down", "left", "right", "up")


def person(look, facing="down", frame=0, scale=1):
    """A 32x32 walking figure. `look` is a dict of colours from party.json/maps.

    A real sprite sheet replaces this: assets/sprites/<look['sprite']>.png laid
    out as 4 rows (down, left, right, up) x 2 columns (walk frames) of 32x32.
    """
    look_key = tuple((k, tuple(v) if isinstance(v, list) else v) for k, v in sorted(look.items()))
    key = ("person", look_key, facing, frame, scale)

    def make():
        sheet = _load(settings.ASSETS / "sprites" / f"{look.get('sprite', '')}.png")
        if sheet is not None:
            img = sheet.subsurface((frame % 2 * T, DIRS.index(facing) * T, T, T)).copy()
        else:
            img = _draw_person(look, facing, frame)
        return pygame.transform.scale_by(img, scale) if scale != 1 else img
    return _cached(key, make)


def _c(look, k, default):
    return tuple(look.get(k, default))


def _draw_person(look, facing, frame):
    s = _surf()
    skin = _c(look, "skin", (240, 205, 175))
    hair = _c(look, "hair", (90, 60, 40))
    body = _c(look, "body", (60, 90, 140))
    legs = _c(look, "legs", (60, 50, 45))
    eyes = _c(look, "eyes", (40, 30, 20))
    step = 2 if frame % 2 else 0

    pygame.draw.ellipse(s, (0, 0, 0, 60), (8, 27, 16, 5))
    # legs
    pygame.draw.rect(s, legs, (11, 21, 4, 8 - step))
    pygame.draw.rect(s, legs, (17, 21, 4, 6 + step))
    # body
    pygame.draw.rect(s, body, (9, 13, 14, 10), border_radius=3)
    # arms
    pygame.draw.rect(s, body, (7, 14, 3, 7))
    pygame.draw.rect(s, body, (22, 14, 3, 7))
    # head
    pygame.draw.rect(s, skin, (10, 3, 12, 11), border_radius=4)
    if facing == "up":
        pygame.draw.rect(s, hair, (10, 2, 12, 11), border_radius=4)
    else:
        pygame.draw.rect(s, hair, (10, 2, 12, 4), border_radius=3)
        if facing == "down":
            s.fill(eyes, (13, 8, 2, 2))
            s.fill(eyes, (17, 8, 2, 2))
        elif facing == "left":
            pygame.draw.rect(s, hair, (17, 2, 5, 9))
            s.fill(eyes, (12, 8, 2, 2))
        else:
            pygame.draw.rect(s, hair, (10, 2, 5, 9))
            s.fill(eyes, (18, 8, 2, 2))
    if look.get("long_hair") and facing != "up":
        side = {"left": (18, 5, 4, 10), "right": (10, 5, 4, 10)}.get(facing)
        if side:
            pygame.draw.rect(s, hair, side)
        else:
            pygame.draw.rect(s, hair, (9, 5, 3, 10))
            pygame.draw.rect(s, hair, (20, 5, 3, 10))
    return s


# ------------------------------------------------------------------ enemies

def enemy(name, size=64):
    def make():
        img = _load(settings.ASSETS / "sprites" / f"{name}.png")
        if img is None:
            img = _ENEMY_MAKERS.get(name, lambda: pygame.transform.scale(_missing(), (32, 32)))()
        return pygame.transform.scale_by(img, size / img.get_height())
    return _cached(("enemy", name, size), make)


def _pirate(bandana=(180, 40, 40), coat=(70, 60, 90), wide=False):
    def make():
        s = pygame.Surface((32, 32), pygame.SRCALPHA)
        w = 18 if wide else 14
        x0 = 16 - w // 2
        pygame.draw.ellipse(s, (0, 0, 0, 60), (6, 27, 20, 5))
        pygame.draw.rect(s, (50, 40, 35), (x0 + 2, 21, 4, 8))
        pygame.draw.rect(s, (50, 40, 35), (x0 + w - 6, 21, 4, 8))
        pygame.draw.rect(s, coat, (x0, 12, w, 11), border_radius=3)
        pygame.draw.rect(s, (200, 160, 130), (11, 3, 10, 10), border_radius=3)
        pygame.draw.rect(s, bandana, (10, 2, 12, 4))
        s.fill((0, 0, 0), (12, 7, 3, 2))  # eyepatch
        s.fill((30, 20, 20), (18, 7, 2, 2))
        # cutlass held to the right (facing the party)
        pygame.draw.line(s, (210, 210, 220), (x0 + w, 18), (x0 + w + 7, 8), 2)
        pygame.draw.line(s, (140, 110, 50), (x0 + w - 2, 19), (x0 + w + 2, 17), 2)
        return s
    return make


def _aicra():
    # Crusada Aicra: a cloaked demon with a scythe and nothing visible inside the hood.
    s = pygame.Surface((32, 32), pygame.SRCALPHA)
    pygame.draw.polygon(s, (24, 10, 30), [(16, 1), (27, 30), (5, 30)])
    pygame.draw.polygon(s, (50, 20, 60), [(16, 1), (22, 16), (10, 16)])
    pygame.draw.ellipse(s, (0, 0, 0), (11, 7, 10, 8))
    s.fill((230, 40, 40), (13, 10, 2, 2))
    s.fill((230, 40, 40), (17, 10, 2, 2))
    pygame.draw.line(s, (120, 100, 80), (27, 4), (25, 30), 2)
    pygame.draw.arc(s, (210, 210, 220), (12, 1, 18, 12), math.radians(20), math.radians(170), 2)
    return s


_ENEMY_MAKERS = {
    "pirate": _pirate(),
    "brute": _pirate(bandana=(40, 40, 40), coat=(110, 60, 40), wide=True),
    "aicra": _aicra,
}
