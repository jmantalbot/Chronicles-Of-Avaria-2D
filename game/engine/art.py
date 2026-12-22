"""Every image the game draws, with a PNG taking over from the drawn-in-code art.

  assets/tiles/<tile>.png     32x32, replaces a tile (see tiles.py for names)
  assets/sprites/<name>.png   a character sheet: 4 rows (down, left, right, up)
                              of 3 frames (stand, step, step), each 32x48
  assets/enemies/<name>.png   a battle enemy facing right, any size
  assets/battlers/<name>.png  a party member's battle sprite seen from behind,
                              frames side by side, any size
  assets/backdrops/<name>.png a battle backdrop, any size (scaled to fit)
"""
import pygame

from game import settings
from game.engine import backdrops, battlers, enemies, sprites, tiles

DIRS = ("down", "left", "right", "up")
_cache = {}


def _load(*parts):
    path = settings.ASSETS.joinpath(*parts)
    return pygame.image.load(str(path)).convert_alpha() if path.exists() else None


def _key(look):
    return tuple((k, tuple(v) if isinstance(v, list) else v) for k, v in sorted(look.items()))


def person(look, facing="down", frame=0):
    key = ("person", _key(look), facing, frame)
    if key not in _cache:
        sheet = _load("sprites", f"{look.get('sprite', '')}.png")
        if sheet is not None:
            frame = min(frame, sheet.get_width() // sprites.W - 1)
            img = sheet.subsurface((frame * sprites.W, DIRS.index(facing) * sprites.H, sprites.W, sprites.H)).copy()
        else:
            img = sprites.person(look, facing, frame)
        _cache[key] = img
    return _cache[key]


def white_sword(flat=False):
    key = ("white_sword", flat)
    if key not in _cache:
        img = _load("sprites", "white_sword.png") or sprites.white_sword()
        _cache[key] = pygame.transform.rotate(img, 90) if flat else img
    return _cache[key]


def battler(look, frame=0):
    key = ("battler", _key(look), frame)
    if key not in _cache:
        sheet = _load("battlers", f"{look.get('sprite', '')}.png")
        if sheet is not None:
            w = sheet.get_width() // battlers.FRAMES
            img = sheet.subsurface((frame * w, 0, w, sheet.get_height())).copy()
        else:
            img = battlers.back(look, frame)
        _cache[key] = img
    return _cache[key]


def enemy(name):
    key = ("enemy", name)
    if key not in _cache:
        _cache[key] = _load("enemies", f"{name}.png") or enemies.enemy(name)
    return _cache[key]


def backdrop(name, w, h):
    key = ("backdrop", name, w, h)
    if key not in _cache:
        img = _load("backdrops", f"{name}.png")
        _cache[key] = pygame.transform.scale(img, (w, h)) if img else backdrops.backdrop(name, w, h)
    return _cache[key]


def tile(name):
    return tiles.single(name)


def clear():
    """Forget every image (they belong to one pygame session)."""
    _cache.clear()
    tiles._cache.clear()
    tiles._png.clear()
