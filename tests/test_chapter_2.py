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


def _hear(monkeypatch):
    """Whoever speaks in a story scene must be there to be seen. (A letter is only read.)"""
    run_step = Overworld.run_step

    def check(ow, step):
        if "by" in step and "say" in step and not step["by"].endswith("letter"):
            ow.actor(step["by"])  # raises if they aren't on the map
        run_step(ow, step)
    monkeypatch.setattr(Overworld, "run_step", check)


def _step_to(ow, x, y):
    ow.player.x, ow.player.y = x, y
    ow.on_step()


def test_chapter_two_plays_through(app, monkeypatch):
    _hear(monkeypatch)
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
    ow.player.x, ow.player.y, ow.player.facing = 16, 5, "up"  # the church door
    ow.interact()
    _settle(app, ow)
    assert "horses" in state.flags and [f.member.id for f in ow.followers] == ["collin"]
    assert ow.player.mount and ow.followers[0].mount and "Horse" not in {n.data["name"] for n in ow.npcs}
    ow.load_map("bedroom", (4, 5), "up")
    assert ow.map.tile(2, 2) == "casement_day" and not ow.player.mount
    ow.load_map("sealenski", (6, 5), "down")
    assert ow.player.mount and ow.followers[0].mount
    assert state.goal.startswith("Take the road east")
    assert all(state.met(w) for w in ow.map.warps.values() if w["to"] == "snowy_plains")
