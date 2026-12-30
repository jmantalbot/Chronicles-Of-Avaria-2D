import pygame

from game import data, settings
from game.engine import art, sprites
from game.world.actor import RUMMAGE

CAST = ("jason", "amelia", "collin", "eric", "vithia", "daniel", "katelyn", "alakhine")
JASON = data.party()["jason"]["look"]


def pixels(look, facing="down", frame=0):
    return pygame.image.tobytes(art.person(look, facing, frame), "RGBA")


def sheet_names(node):
    """Every "sheet" named anywhere in a piece of data."""
    if isinstance(node, dict):
        yield from [node["sheet"]] if "sheet" in node else []
    for child in node.values() if isinstance(node, dict) else node if isinstance(node, list) else ():
        yield from sheet_names(child)


def test_every_sheet_is_there_and_has_four_rows_of_three_or_six_frames(app):
    named = set(CAST)
    for name in ("party", "companions", "armour"):
        named |= set(sheet_names(data.load(name)))
    for path in (settings.DATA / "maps").glob("*.json"):
        named |= set(sheet_names(data.map_data(path.stem)))
    assert {"jason_armour", "collin_unarmed", "katelyn_bride"} <= named
    for name in named:
        sheet = pygame.image.load(str(settings.ASSETS / "sprites" / f"{name}.png"))
        assert sheet.get_size() in ((3 * sprites.W, 4 * sprites.H), (6 * sprites.W, 4 * sprites.H)), name


def test_the_cast_moves_when_it_walks(app):
    for name in CAST:
        for facing in art.DIRS:
            assert len({pixels({"sprite": name}, facing, f) for f in range(3)}) == 3, (name, facing)


def test_what_jason_wears_and_carries_shows_on_his_sheet(app):
    looks = [JASON, {**JASON, "serpent": True}, {**JASON, "in_arms": True}, {**JASON, "sword": "trident"}]
    looks += [{**JASON, **data.load("weapons")[w]["look"]} for w in ("white_sword", "black_sword", "green_sword")]
    looks.append({**JASON, **data.load("armour")["fenitas_armour"]["look"]})
    for facing in art.DIRS:
        assert len({pixels(look, facing) for look in looks}) == len(looks), facing


def test_searching_a_bag_has_frames_of_its_own_or_stands_still(app):
    walk = {pixels(JASON, "down", f) for f in range(3)}
    assert not walk & {pixels(JASON, "down", f) for f in RUMMAGE}
    daniel = {"sprite": "daniel"}  # he never does, so his sheet has no frames for it
    assert {pixels(daniel, "down", f) for f in RUMMAGE} == {pixels(daniel)}
