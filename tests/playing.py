"""Play the story in a test: press on through scenes, talk to people, step on tiles."""
from game import data
from game.scenes.battle import Battle
from game.scenes.overworld import Overworld
from game.world.actor import STEP
from game.world.tilemap import TileMap

MYTHOS = ("Leviathan", "Serpirca", "Amptavæen")


def settle(app, ow):
    """Press confirm until the overworld is waiting for the player. Returns the battles fought."""
    fought = []
    for _ in range(20000):
        if app.scenes[-1] is ow and not (ow.script or ow.entered or ow.fade or ow.pending_warp):
            return fought
        top = app.scenes[-1]
        if isinstance(top, Battle) and (not fought or fought[-1][0] is not top):
            fought.append((top, [m.id for m in top.party], [e.id for e in top.enemies]))
            if "again" in top.step or "retreat" in top.step:  # only attacking, as this does, would never beat a boss
                for foe in top.enemies:
                    foe.hp = 1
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
    """Whoever speaks in a story scene must be there to be seen.

    A letter is only read, and a mythos speaks in the mind.
    """
    run_step = Overworld.run_step

    def check(ow, step):
        if "by" in step and "say" in step and not step["by"].endswith(("letter", "diary", "voice", *MYTHOS)):
            ow.actor(step["by"])  # raises if they aren't on the map
        run_step(ow, step)
    monkeypatch.setattr(Overworld, "run_step", check)


def step_to(ow, x, y):
    ow.player.x, ow.player.y = x, y
    ow.player.px, ow.player.py = x * 32, y * 32
    ow.on_step()


def walk(app, ow, goal):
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
        walk(app, ow, goal)


def use(app, ow, stand, facing):
    walk(app, ow, stand)
    ow.player.facing = facing
    ow.interact()
    settle(app, ow)


def can_slip_past(scene_id, start, goal):
    """Whether someone can walk from start to goal without setting off a scene that waits on certain tiles."""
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
    return goal in seen
