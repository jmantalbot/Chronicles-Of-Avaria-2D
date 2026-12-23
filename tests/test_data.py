"""Content in data/ must be internally consistent: every id it mentions exists."""
import pytest

from game import data, settings
from game.engine.paintings import PAINTINGS
from game.scenes.battle import ENEMY_SLOTS
from game.world.tilemap import TILE_RULES

MAPS = sorted(p.stem for p in (settings.DATA / "maps").glob("*.json"))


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
    return d.get("flying") or not TILE_RULES[tile].get("solid")


@pytest.mark.parametrize("map_id", MAPS)
def test_npcs_warps_and_encounters_point_at_real_things(map_id):
    d = data.map_data(map_id)
    for npc in d.get("npcs", []):
        sprite = npc["look"].get("sprite")
        afloat = sprite in ("longboat", "boulder", "leviathan")
        behind_bars = npc["name"] in ("Mark", "Prisoner")
        assert _walkable(map_id, npc["pos"]) != afloat or sprite in ("dove", "ziz") or behind_bars, npc["name"]
    for warp in d.get("warps", []):
        assert warp["to"] in MAPS
        assert _walkable(warp["to"], warp["dest"])
    for group in d.get("encounters", {}).get("groups", []):
        assert len(group["enemies"]) in ENEMY_SLOTS
        for enemy_id in group["enemies"]:
            assert enemy_id in data.enemies()


def test_party_spells_and_start_exist():
    start = data.load("start")
    assert _walkable(start["map"], start["pos"])
    assert set(start["party"]) <= set(data.party())
    for member in data.party().values():
        assert set(member.get("spells", [])) <= set(data.eldera())
        assert set(member.get("skills", [])) <= set(data.skills())
        assert set(sum(member.get("learns", {}).values(), [])) <= set(data.eldera()) | set(data.skills())
    for item_id in start["items"]:
        assert item_id in data.items()


STEPS = {"say", "card", "warp", "set", "party", "goal", "italos", "give", "heal", "losing_battle", "sparring",
         "walk", "turn", "pause", "act", "carry", "weapon",
         "glide", "place", "toss", "mount", "music", "companions", "flash", "battle", "learn", "armour", "shake",
         "trial", "hear", "plain", "picture"}


def _choices(value):
    """A map's tunes, or when its lamps are lit, where the story decides."""
    if isinstance(value, dict):
        return value.get("when", [])
    return value if isinstance(value, list) else []


def _all_flags():
    scenes = data.story()
    return {s["id"] for s in scenes} | {step["set"] for s in scenes for step in s["do"] if "set" in step}


def test_story_scenes_point_at_real_things():
    names = {n["name"] for m in MAPS for n in data.map_data(m).get("npcs", [])}
    ids = [s["id"] for s in data.story()]
    assert len(ids) == len(set(ids))
    for scene in data.story():
        on = scene["on"]
        assert set(on) in ({"enter"}, {"talk"}, {"step", "at"}, {"look", "at"}), scene["id"]
        assert on.get("enter", MAPS[0]) in MAPS
        assert on.get("talk") in names | {None}
        for pos in on.get("at", []):
            assert _walkable(on["step"], pos) if "step" in on else not _walkable(on["look"], pos), scene["id"]
        for step in scene["do"]:
            assert len(STEPS & set(step)) == 1, step
            if step.get("picture"):
                png = settings.ASSETS / "pictures" / f"{step['picture']}.png"
                assert step["picture"] in PAINTINGS or png.exists()
            if step.get("music"):
                assert step["music"] in data.load("music")
            if "warp" in step:
                assert _walkable(step["warp"], step["at"]), step
            for enemy_id in (step.get("losing_battle", []) + step.get("then", []) + step.get("sparring", [])
                             + step.get("battle", [])):
                assert enemy_id in data.enemies()
            assert set(step.get("who", [])) <= set(data.party()) or step["who"] in data.party()
            assert step.get("learn", "ampta") in {**data.eldera(), **data.skills()}
            assert step.get("armour", "fenitas_armour") in data.load("armour")
            for member_id in step.get("party", []):
                assert member_id in data.party()
            for companion_id in step.get("companions", []):
                assert companion_id in data.load("companions")
            for item_id in step.get("give", {}):
                assert item_id in data.items()


def test_every_flag_asked_for_is_set_somewhere():
    entries = data.story() + data.load("defeat") + [data.load("horses")]
    for m in MAPS:
        d = data.map_data(m)
        entries = entries + d.get("npcs", []) + d.get("warps", []) + d.get("changes", [])
        entries += [d.get("horses", {}), d.get("night", {})]
        entries += [e for key in ("music", "light") for e in _choices(d.get(key))]
    asked = {f for e in entries for key in ("if", "unless") for f in e.get(key, [])}
    assert asked <= _all_flags()


def test_every_chapter_can_be_started_from_the_menu():
    stories = [c["story"] for c in data.load("chapters")]
    assert sorted(stories) == sorted(p.stem for p in (settings.DATA / "story").glob("*.json"))


def test_every_tune_is_recorded_and_its_bars_add_up():
    scores = data.load("music")
    for name, score in scores.items():
        assert (settings.ASSETS / "music" / f"{name}.wav").exists(), f"run tools/compose.py {name}"
        for part in score["form"]:
            for _, tune in score[part]:
                assert sum(int(n.split(":")[1]) for n in tune.split()) == score["steps"], (name, tune)
    for m in MAPS:
        tunes = data.map_data(m)["music"]
        for t in [{"play": tunes}] if isinstance(tunes, str) else tunes:
            assert t["play"] in scores


@pytest.mark.parametrize("map_id", MAPS)
def test_whoever_the_guards_see_has_somewhere_to_go(map_id):
    d = data.map_data(map_id)
    if any("watch" in n for n in d.get("npcs", [])):
        assert "if" not in d["caught"][0] and all(_walkable(map_id, c["pos"]) for c in d["caught"])
