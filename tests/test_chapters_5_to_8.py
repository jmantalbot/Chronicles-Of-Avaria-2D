"""Play Chapters V to VIII from the send-off to the road to Qantan, on foot: every place can be reached."""
import random

import pytest
from playing import hear, settle

from game import data, jump
from game.world.actor import STEP
from game.world.tilemap import TileMap


@pytest.mark.parametrize("scene_id, start, goal", [
    ("the_send_off", (30, 6), (39, 6)),
    ("narrow_path_scene", (1, 5), (29, 5)),
    ("the_boulder", (1, 5), (29, 5)),
    ("the_whiteout", (4, 15), (19, 3)),
    ("brothers", (3, 11), (23, 6)),
    ("lunch", (1, 23), (21, 5)),
    ("another_dream", (7, 6), (27, 7)),
    ("does_it_lead_anywhere", (2, 5), (45, 5)),
    ("the_guide", (2, 5), (45, 5)),
    ("new_names", (2, 5), (45, 5)),
])
def test_no_scene_can_be_walked_around(app, scene_id, start, goal):
    on = next(s for s in data.story() if s["id"] == scene_id)["on"]
    here = TileMap(on["step"])
    seen, todo = {start, *map(tuple, on["at"])}, [start]
    assert not here.blocked(*start)
    while todo:
        x, y = todo.pop()
        for dx, dy in STEP.values():
            spot = (x + dx, y + dy)
            if spot not in seen and not here.blocked(*spot):
                seen.add(spot)
                todo.append(spot)
    assert goal not in seen


def _walk(app, ow, goal):
    """Walk to a tile one step at a time, playing whatever scenes start on the way."""
    ow.lead = (ow.player.x, ow.player.y)
    for d in ow.route(ow.player, goal):
        map_id = ow.map.id
        assert ow.player.try_step(d, ow.map, ow.npcs)
        ow.player.px, ow.player.py, ow.player.moving = ow.player.x * 32, ow.player.y * 32, False
        ow.on_step()
        settle(app, ow)
        if ow.map.id != map_id or (ow.player.x, ow.player.y) == goal:
            return
    if (ow.player.x, ow.player.y) != goal:  # a scene moved him: go on from there
        _walk(app, ow, goal)


def _use(app, ow, stand, facing):
    _walk(app, ow, stand)
    ow.player.facing = facing
    ow.interact()
    settle(app, ow)


def test_the_road_from_sealenski_to_qantan(app, monkeypatch):
    hear(monkeypatch)
    random.seed(0)
    monkeypatch.setattr("game.world.tilemap.TileMap.roll_encounter", lambda *a: None)
    jump.start(app, "the_send_off")
    ow, state = app.scenes[0], app.state
    settle(app, ow)
    assert state.items["jerky"] == 3 and not {"Sister Darwin", "Bishop Alakhine"} & {n.data["name"] for n in ow.npcs}

    _walk(app, ow, (39, 6))
    _walk(app, ow, (29, 3))
    assert state.map_id == "mountain_path" and ow.player.mount

    _walk(app, ow, (8, 5))
    assert "narrow_path" in state.flags and not ow.player.mount and not ow.followers[0].mount
    _walk(app, ow, (15, 5))
    assert ow.map.tile(14, 5) == "chasm" and (ow.player.x, ow.player.y) in ((15, 5), (16, 5))
    _walk(app, ow, (29, 5))
    assert state.map_id == "storm"  # the camp, the quarrel and the morning after play themselves
    assert ow.followers[0].mount and not ow.player.mount  # Collin is too ill to walk

    _use(app, ow, (19, 4), "up")
    assert "the_gash" in state.flags and state.map_id == "mountain_cave"
    assert [m.id for m in state.party] == ["jason"]
    talked = next(n for n in ow.npcs if n.data["name"] == "Eric")
    _use(app, ow, (talked.x, talked.y + 1), "up")
    assert "campfire_talk" in state.flags
    _walk(app, ow, (8, 9))
    _walk(app, ow, (12, 5))
    assert "the_angel" in state.flags and state.map_id == "mountain_cave"
    assert [m.id for m in state.others()] == ["collin", "eric", "katelyn"]

    _walk(app, ow, (8, 9))
    assert all(f.mount for f in [ow.player, *ow.followers])
    _walk(app, ow, (23, 6))
    _walk(app, ow, (21, 5))
    assert {"brothers", "lunch", "dinner", "second_vision"} <= state.flags
    assert state.map_id == "golden_wood" and ow.player.mount
    _walk(app, ow, (27, 7))
    _walk(app, ow, (45, 5))
    assert state.map_id == "qantan_road"
    assert [m.id for m in state.party] == ["jason", "collin", "vithia"]
    ow.load_map("golden_wood", (25, 7), "left")  # back over the bridge: all five have a horse
    assert len(ow.followers) == 4 and all(f.mount for f in ow.followers)
    ow.load_map("qantan_road", (5, 5), "right")
    assert state.party[2].level == state.party[0].level and state.goal == "Go down to Qantan"
