"""Play Chapters V to VIII from the send-off to the road to Qantan, on foot: every place can be reached."""
import random

import pytest
from playing import can_slip_past, cross, hear, settle, use, walk

from game import jump


@pytest.mark.parametrize("scene_id, start, goal", [
    ("the_send_off", (30, 6), (39, 6)),
    ("narrow_path_scene", (1, 5), (29, 5)),
    ("the_boulder", (1, 5), (29, 5)),
    ("the_whiteout", (4, 15), (19, 3)),
    ("brothers", (3, 11), (23, 6)),
    ("lunch", (1, 23), (12, 13)),
    ("buried_road", (1, 23), (12, 13)),
    ("another_dream", (7, 6), (27, 7)),
    ("does_it_lead_anywhere", (2, 5), (45, 5)),
    ("the_guide", (2, 5), (45, 5)),
    ("new_names", (2, 5), (45, 5)),
])
def test_no_scene_can_be_walked_around(app, scene_id, start, goal):
    assert not can_slip_past(scene_id, start, goal)


def test_the_road_from_sealenski_to_qantan(app, monkeypatch):
    hear(monkeypatch)
    random.seed(0)
    monkeypatch.setattr("game.world.tilemap.TileMap.roll_encounter", lambda *a: None)
    jump.start(app, "the_send_off")
    ow, state = app.scenes[0], app.state
    settle(app, ow)
    assert state.items["jerky"] == 3 and not {"Sister Darwin", "Bishop Alakhine"} & {n.data["name"] for n in ow.npcs}

    walk(app, ow, (39, 6))
    walk(app, ow, (29, 3))
    assert state.map_id == "mountain_path" and ow.player.mount

    walk(app, ow, (8, 5))
    assert "narrow_path" in state.flags and not ow.player.mount and not ow.followers[0].mount
    walk(app, ow, (15, 5))
    assert ow.map.tile(14, 5) == "chasm" and (ow.player.x, ow.player.y) in ((15, 5), (16, 5))
    walk(app, ow, (29, 5))
    assert state.map_id == "storm"  # the camp, the quarrel and the morning after play themselves
    assert ow.followers[0].mount and not ow.player.mount  # Collin is too ill to walk

    use(app, ow, (19, 4), "up")
    assert "the_gash" in state.flags and state.map_id == "mountain_cave"
    assert [m.id for m in state.party] == ["jason"]
    talked = next(n for n in ow.npcs if n.data["name"] == "Eric")
    use(app, ow, (talked.x, talked.y + 1), "up")
    assert "campfire_talk" in state.flags
    walk(app, ow, (8, 9))
    walk(app, ow, (12, 5))
    assert "the_angel" in state.flags and state.map_id == "mountain_cave"
    assert [m.id for m in state.others()] == ["collin", "eric", "katelyn"]

    walk(app, ow, (8, 9))
    assert all(f.mount for f in [ow.player, *ow.followers])
    walk(app, ow, (23, 6))
    walk(app, ow, (16, 14))
    assert "lunch" in state.flags and ow.player.mount
    use(app, ow, (12, 13), "up")  # the road is buried, so they go through the mountain, on foot
    assert state.map_id == "ice_mouth" and not ow.player.mount
    ow.load_map("switchbacks", (12, 13), "down")
    assert not ow.player.mount  # the horses are still inside
    ow.load_map("ice_mouth", (4, 10), "up")
    cross(app, ow, "switchbacks")
    assert "evangelion_ram" in state.flags and ow.player.mount
    walk(app, ow, (21, 5))
    assert {"brothers", "lunch", "dinner", "second_vision"} <= state.flags
    assert state.map_id == "golden_wood" and ow.player.mount
    walk(app, ow, (27, 7))
    walk(app, ow, (45, 5))
    assert state.map_id == "qantan_road"
    assert [m.id for m in state.party] == ["jason", "collin", "vithia", "eric", "katelyn"]
    ow.load_map("golden_wood", (25, 7), "left")  # back over the bridge: all five have a horse
    assert len(ow.followers) == 4 and all(f.mount for f in ow.followers)
    ow.load_map("qantan_road", (5, 5), "right")
    assert state.party[2].level == state.party[0].level and state.goal == "Go down to Qantan"
