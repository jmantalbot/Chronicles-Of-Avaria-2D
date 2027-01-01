"""Every image the game draws, with a PNG taking over from the drawn-in-code art.

  assets/tiles/<tile>.png     32x32, replaces a tile (see tiles.py for names)
  assets/sprites/<name>.png   a character sheet: 4 rows (down, left, right, up)
                              of 3 frames (stand, step, step), each 32x48, and 3
                              more for anyone who searches a bag (see Actor). A
                              look's "sheet" names another one: armour, a wedding
  assets/sprites/hip_<sword>.png  a sword worn at the hip, a sheet laid over his
  assets/enemies/<name>.png   a battle enemy facing right: the ENEMY_POSES side by
                              side, each any size (see tools/draw_enemies.py)
  assets/battlers/<name>.png  a party member seen from behind: the BATTLER_POSES side
                              by side (see tools/draw_party.py), and over it
                              <name>_<sword>.png and shield.png for what they hold
  assets/backdrops/<name>.png a battle backdrop, any size (scaled to fit)
"""
import pygame

from game import settings
from game.engine import beasts, backdrops, sprites, tiles

DIRS = ("down", "left", "right", "up")
BATTLER_POSES = ("idle", "breathe", "ready", "windup", "strike", "follow", "guard", "cast", "hurt", "fall")
ENEMY_POSES = ("idle", "breathe", "windup", "strike", "hurt")
# Whoever walks the map as they look in battle: how large, and which way the sheet faces.
FROM_BATTLE = {"leviathan": (1, "right"), "ziz": (1, "left"), "aicra": (0.5, "right"),
               "bristleback": (0.5, "right"), "forest_cat": (0.5, "right"), "hound": (0.5, "right"),
               **dict.fromkeys(("bat", "salamander", "stoneback", "crawler", "furnaceback", "ember_queen", "frost_bat",
                                "ram", "snow_owl", "pale_mother", "evangelion_ram", "cinder_hound", "lava_crab",
                                "lava_eel", "magma_hulk"), (0.5, "right"))}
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
        if look.get("sprite") in FROM_BATTLE:
            size, drawn = FROM_BATTLE[look["sprite"]]
            img = pygame.transform.scale_by(enemy(look["sprite"]), size)
            img = pygame.transform.flip(img, facing in ("left", "right") and facing != drawn, False)
        elif sheet is not None:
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


def battler(look, pose="idle"):
    key = ("battler", _key(look), pose)
    if key not in _cache:
        name = look["sprite"]
        sheet = _load("battlers", f"{look.get('sheet', name)}.png") or _load("battlers", f"{name}.png")
        w, h = sheet.get_width() // len(BATTLER_POSES), sheet.get_height()
        cell = (BATTLER_POSES.index(pose) * w, 0, w, h)
        img = sheet.subsurface(cell).copy()
        # what they hold is a sheet laid over theirs; Collin's bow and Vithia's sword are drawn in
        for held in (f"{name}_{look.get('sword', 'steel')}", "shield" if "shield" in look else ""):
            over = _load("battlers", f"{held}.png")
            if over is not None:
                img.blit(over, (0, 0), cell)
        _cache[key] = img
    return _cache[key]


def enemy(name, pose="idle"):
    key = ("enemy", name, pose)
    if key not in _cache:
        sheet = _load("enemies", f"{name}.png")
        w = sheet.get_width() // len(ENEMY_POSES)
        _cache[key] = sheet.subsurface((ENEMY_POSES.index(pose) * w, 0, w, sheet.get_height())).copy()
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
