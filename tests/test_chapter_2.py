"""Play Chapter II from the end of Chapter I to the road east, by talking and stepping."""
import random

from game.scenes.battle import Battle
from game.scenes.overworld import Overworld
from game.state import GameState


def _settle(app, ow):
    """Press confirm until the overworld is waiting for the player. Returns the battles fought."""
    fought = []
    for _ in range(20000):
        if app.scenes[-1] is ow and not (ow.script or ow.entered or ow.fade or ow.pending_warp):
            return fought
        top = app.scenes[-1]
        if isinstance(top, Battle) and (not fought or fought[-1][0] is not top):
            fought.append((top, [m.id for m in top.party], [e.id for e in top.enemies]))
        app.input._pressed.add("confirm")
        app.step(0.1)
    raise AssertionError("the story got stuck")


def _talk(ow, name):
    npc = next(n for n in ow.npcs if n.data["name"] == name)
    for facing, dx, dy in (("up", 0, 1), ("right", -1, 0), ("left", 1, 0), ("down", 0, -1)):
        x, y = npc.x + dx, npc.y + dy
        if not ow.map.blocked(x, y):
            ow.player.x, ow.player.y, ow.player.facing = x, y, facing
            return ow.interact()
    raise AssertionError(f"nobody can reach {name}")


def _step_to(ow, x, y):
    ow.player.x, ow.player.y = x, y
    ow.on_step()


def test_chapter_two_plays_through(app):
    random.seed(0)
    app.state = state = GameState.new_game()
    state.set_party(["jason"])
    state.items = {"medicine": 3}
    state.flags.add("chapter_1_done")
    state.map_id, state.pos = "home", (5, 6)
    ow = Overworld(app)
    app.push(ow)

    assert _settle(app, ow) == [] and state.map_id == "sealenski"
    ow.player.x, ow.player.y, ow.player.facing = 26, 5, "up"  # the forge door
    ow.interact()
    _settle(app, ow)
    _talk(ow, "Daniel Danska")
    _settle(app, ow)
    assert "daniel_said_yes" in state.flags
    _talk(ow, "Amelia")
    _settle(app, ow)
    assert state.map_id == "beach" and [m.id for m in state.party] == ["collin"]

    _step_to(ow, 9, 5)
    fought = _settle(app, ow)
    assert [f[1:] for f in fought] == [(["collin"], ["pirate_raider"])]
    assert state.map_id == "beach_raid" and [m.id for m in state.party] == ["jason"]

    _step_to(ow, 9, 5)
    fought = _settle(app, ow)
    assert [f[1:] for f in fought] == [(["jason"], ["pirate_captain"])]
    assert [m.id for m in state.party] == ["jason", "collin"]
    assert all(m.hp == m.max_hp for m in state.party) and state.items == {"medicine": 3}

    assert not {"Sierra", "Amelia"} & {n.data["name"] for n in ow.npcs}
    _talk(ow, "Bishop Alakhine")
    _settle(app, ow)
    assert state.goal.startswith("Take the road east")
    assert all(state.met(w) for w in ow.map.warps.values() if w["to"] == "snowy_plains")
