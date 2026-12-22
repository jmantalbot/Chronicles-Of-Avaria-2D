"""Play Chapter II from the end of Chapter I to the road east, by talking and stepping."""
import random

from playing import hear, settle, step_to, talk

from game.scenes.overworld import Overworld
from game.state import GameState


def test_chapter_two_plays_through(app, monkeypatch):
    hear(monkeypatch)
    random.seed(0)
    app.state = state = GameState.new_game()
    state.set_party(["jason"])
    state.items = {"medicine": 3}
    state.flags.add("chapter_1_done")
    state.map_id, state.pos = "home", (5, 6)
    ow = Overworld(app)
    app.push(ow)

    assert settle(app, ow) == [] and state.map_id == "sealenski"
    ow.player.x, ow.player.y, ow.player.facing = 26, 5, "up"  # the forge door
    ow.interact()
    settle(app, ow)
    talk(ow, "Daniel Danska")
    settle(app, ow)
    assert "daniel_said_yes" in state.flags
    talk(ow, "Amelia")
    settle(app, ow)
    assert state.map_id == "beach" and [m.id for m in state.party] == ["collin"]

    step_to(ow, 9, 5)
    fought = settle(app, ow)
    assert [f[1:] for f in fought] == [(["collin"], ["pirate_raider"])]
    assert state.map_id == "beach_raid" and [m.id for m in state.party] == ["jason"]

    step_to(ow, 9, 5)
    fought = settle(app, ow)
    assert [f[1:] for f in fought] == [(["jason"], ["pirate_captain"])]
    assert [m.id for m in state.party] == ["jason", "collin"]
    assert all(m.hp == m.max_hp for m in state.party) and state.items == {"medicine": 3}

    assert not {"Sierra", "Amelia"} & {n.data["name"] for n in ow.npcs}
    ow.player.x, ow.player.y, ow.player.facing = 16, 5, "up"  # the church door
    ow.interact()
    settle(app, ow)
    assert "horses" in state.flags and [f.member.id for f in ow.followers] == ["collin"]
    assert ow.player.mount and ow.followers[0].mount and "Horse" not in {n.data["name"] for n in ow.npcs}
    ow.load_map("bedroom", (4, 5), "up")
    assert ow.map.tile(2, 2) == "casement_day" and not ow.player.mount
    ow.load_map("sealenski", (6, 5), "down")
    assert ow.player.mount and ow.followers[0].mount
    assert state.goal.startswith("Take the road east")
    assert all(state.met(w) for w in ow.map.warps.values() if w["to"] == "snowy_plains")
