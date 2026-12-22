"""Play the story in a test: press on through scenes, talk to people, step on tiles."""
from game.scenes.battle import Battle
from game.scenes.overworld import Overworld


def settle(app, ow):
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


def talk(ow, name):
    npc = next(n for n in ow.npcs if n.data["name"] == name)
    for facing, dx, dy in (("up", 0, 1), ("right", -1, 0), ("left", 1, 0), ("down", 0, -1)):
        x, y = npc.x + dx, npc.y + dy
        if not ow.map.blocked(x, y):
            ow.player.x, ow.player.y, ow.player.facing = x, y, facing
            return ow.interact()
    raise AssertionError(f"nobody can reach {name}")


def hear(monkeypatch):
    """Whoever speaks in a story scene must be there to be seen. (A letter is only read.)"""
    run_step = Overworld.run_step

    def check(ow, step):
        if "by" in step and "say" in step and not step["by"].endswith("letter"):
            ow.actor(step["by"])  # raises if they aren't on the map
        run_step(ow, step)
    monkeypatch.setattr(Overworld, "run_step", check)


def step_to(ow, x, y):
    ow.player.x, ow.player.y = x, y
    ow.on_step()
