"""Every image the game draws, with a PNG taking over from the drawn-in-code art.

  assets/tiles/<tile>.png     32x32, replaces a tile (see tiles.py for names)
  assets/sprites/<name>.png   a character sheet: 4 rows (down, left, right, up)
                              of 3 frames (stand, step, step), each 32x48, and 3
                              more for anyone who searches a bag (see Actor). A
                              look's "sheet" names another one: armour, a wedding
  assets/sprites/hip_<sword>.png  a sword worn at the hip, a sheet laid over his
  assets/enemies/<name>.png   a battle enemy facing right, any size
  assets/battlers/<name>.png  a party member's battle sprite seen from behind,
                              frames side by side, any size
  assets/backdrops/<name>.png a battle backdrop, any size (scaled to fit)
"""
import pygame

from game import settings
from game.engine import beasts, backdrops, battlers, enemies, sprites, tiles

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
        sheet = _load("sprites", f"{look.get('sheet', look.get('sprite', ''))}.png")
        if sheet is not None:
            col = frame if frame < sheet.get_width() // sprites.W else 0
            cell = (col * sprites.W, DIRS.index(facing) * sprites.H, sprites.W, sprites.H)
            img = sheet.subsurface(cell).copy()
            sword = _load("sprites", f"hip_{look.get('sword')}.png")
            if sword is not None:
                img.blit(sword, (0, 0), cell)
            img = sprites.laden(img, look, facing)
        else:
            img = sprites.person(look, facing, frame)
        _cache[key] = img
    return _cache[key]


def beast(kind, facing, frame, rider=None):
    """An animal on the map, with someone (their look) on its back if given."""
    key = ("beast", kind, facing, frame, rider and _key(rider))
    if key not in _cache:
        seat = rider and person(rider, "right" if facing == "left" else facing)
        _cache[key] = beasts.beast(kind, facing, frame, seat, rider)
    return _cache[key]


def dove(flap):
    if ("dove", flap) not in _cache:
        _cache["dove", flap] = beasts.dove(flap)
    return _cache["dove", flap]


def gear_icon(kind="white", flat=False):
    key = ("gear_icon", kind, flat)
    if key not in _cache:
        name = f"{kind}_sword.png" if kind in sprites.SWORDS else f"{kind}.png"
        img = _load("sprites", name) or sprites.gear_icon(kind)
        _cache[key] = pygame.transform.rotate(img, 90) if flat else img
    return _cache[key]


def battler(look, pose="idle", beat=0, sway=0):
    key = ("battler", _key(look), pose, beat, sway)
    if key not in _cache:
        sheet = _load("battlers", f"{look.get('sprite', '')}.png")
        if sheet is not None:
            w = sheet.get_width() // battlers.FRAMES
            img = sheet.subsurface((beat % battlers.FRAMES * w, 0, w, sheet.get_height())).copy()
        else:
            img = battlers.pose(look, pose, beat, sway)
        _cache[key] = img
    return _cache[key]


def enemy(name, pose="idle"):
    key = ("enemy", name, pose)
    if key not in _cache:
        _cache[key] = _load("enemies", f"{name}.png") or enemies.enemy(name, pose)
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
