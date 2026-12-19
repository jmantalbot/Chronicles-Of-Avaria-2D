"""Content in data/ must be internally consistent: every id it mentions exists."""
import pytest

from game import data
from game.world.tilemap import TILE_RULES

MAPS = ["sealenski", "snowy_plains"]


@pytest.mark.parametrize("map_id", MAPS)
def test_map_rows_are_rectangular_and_use_known_tiles(map_id):
    d = data.map_data(map_id)
    assert len({len(r) for r in d["rows"]}) == 1
    for row in d["rows"]:
        for ch in row:
            assert ch in d["legend"], f"{ch!r} missing from legend"
    for tile in d["legend"].values():
        assert tile in TILE_RULES


def _walkable(map_id, pos):
    d = data.map_data(map_id)
    x, y = pos
    tile = d["legend"][d["rows"][y][x]]
    return not TILE_RULES[tile].get("solid")


@pytest.mark.parametrize("map_id", MAPS)
def test_npcs_warps_and_encounters_point_at_real_things(map_id):
    d = data.map_data(map_id)
    for npc in d.get("npcs", []):
        assert _walkable(map_id, npc["pos"]), npc["name"]
    for warp in d.get("warps", []):
        assert warp["to"] in MAPS
        assert _walkable(warp["to"], warp["dest"])
    for group in d.get("encounters", {}).get("groups", []):
        for enemy_id in group["enemies"]:
            assert enemy_id in data.enemies()


def test_party_spells_and_start_exist():
    start = data.load("start")
    assert _walkable(start["map"], start["pos"])
    for member_id in start["party"]:
        member = data.party()[member_id]
        for spell in member.get("spells", []) + sum(member.get("learns", {}).values(), []):
            assert spell in data.eldera()
    for item_id in start["items"]:
        assert item_id in data.items()
