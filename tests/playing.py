"""Play the story in a test: press on through scenes, talk to people, step on tiles."""
from game import data
from game.scenes.battle import Battle, BattleIntro
from game.scenes.overworld import Overworld
from game.world.actor import STEP
from game.world.tilemap import TILE_RULES, TileMap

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
            if {"again", "retreat", "fall"} & top.step.keys():  # only attacking, as this does, would never beat a boss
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


def fight(app, ow, win=True):
    """Play out the battle that has just begun."""
    while not isinstance(app.scenes[-1], Battle):
        app.step(0.1)
    battle = app.scenes[-1]
    for c in battle.enemies if win else app.state.party:
        c.hp = 0
    battle.messages.clear()
    battle.next_turn()
    settle(app, ow)


def fight_to(app, ow, goal):
    """Walk there, and win every fight on the way."""
    if ow.map.plugs:
        turn_flows(app, ow, goal)
        settle(app, ow)
    room = ow.map.id
    for _ in range(300):
        for m in app.state.party:
            m.hp = m.max_hp
        if ow.map.id != room or (ow.player.x, ow.player.y) == tuple(goal):
            return
        npcs, ow.npcs = ow.npcs, []  # the way there, whoever stands in it
        way = ow.route(ow.player, goal)
        ow.npcs = npcs
        ow.player.try_step(way[0], ow.map, ow.npcs)
        ow.player.px, ow.player.py, ow.player.moving = ow.player.x * 32, ow.player.y * 32, False
        ow.on_step()
        settle(app, ow)
        if ow.map.id == room:
            app.step(0.01)
            if isinstance(app.scenes[-1], BattleIntro):
                fight(app, ow)
    raise AssertionError(f"never reached {goal} in {room}")


def turn_flows(app, ow, goal):
    """Shove whatever boulders open the way to a tile, and walk there. Returns how many it took."""
    here = data.map_data(ow.map.id)
    flags = {f for plug in ow.map.plugs for f in plug["turns"]}

    def solid(x, y, on):
        tile = here["legend"][here["rows"][y][x]]
        for c in here["changes"]:
            if on.issuperset(c.get("if", [])) and on.isdisjoint(c.get("unless", [])):
                tile = next((t for cx, cy, t in c["tiles"] if (cx, cy) == (x, y)), tile)
        return TILE_RULES[tile].get("solid", False)
    start = (ow.player.x, ow.player.y, frozenset(flags & app.state.flags))
    came, todo = {start: None}, [start]
    for at in todo:
        x, y, on = at
        if (x, y) == tuple(goal):
            break
        for d, (dx, dy) in STEP.items():
            spot = (x + dx, y + dy)
            plug = next((p for p in ow.map.plugs if tuple(p["pos"]) == spot), None)
            to = (x, y, on ^ frozenset(plug["turns"])) if plug else (*spot, on)
            if to not in came and (plug or not solid(*spot, on)):
                came[to] = (at, d, bool(plug))
                todo.append(to)
    else:
        raise AssertionError(f"no way to {goal}")
    steps = []
    while came[at]:
        at, *step = came[at]
        steps.append(step)
    for d, shoved in reversed(steps):
        if shoved:
            ow.player.facing = d
            ow.interact()
        else:
            assert ow.player.try_step(d, ow.map, ow.npcs)
            ow.player.px, ow.player.py, ow.player.moving = ow.player.x * 32, ow.player.y * 32, False
            ow.on_step()
    return sum(shoved for _, shoved in steps)


def cross(app, ow, outside):
    """Through a dungeon on foot: every room, every foe in the way, every chest. Ends back outside."""
    seen = []
    while ow.map.id != outside:
        here = ow.map.id
        seen.append(here)
        for scene in data.story():
            x, y = scene["on"].get("at", [[0, 0]])[0]
            if scene["on"].get("look") == here and ow.map.tile(x, y) == "chest":
                facing, dx, dy = next((f, dx, dy) for f, (dx, dy) in STEP.items() if not ow.map.blocked(x - dx, y - dy))
                fight_to(app, ow, (x - dx, y - dy))
                ow.player.facing = facing
                ow.interact()
                settle(app, ow)
                assert ow.map.tile(x, y) == "chest_open"
        ways = [w for w in ow.map.warps.values() if w["to"] not in seen and app.state.met(w)]
        on = next((w for w in ways if w["to"] != outside), ways[0] if ways and len(seen) > 1 else None)
        if on is None:  # the volcano throws them out once its queen has fallen
            fight_to(app, ow, next(s["on"]["at"][1] for s in data.story() if s["on"].get("step") == here))
            continue
        x, y = on["pos"]
        door = ow.map.blocked(x, y)
        fight_to(app, ow, (x, y + 1) if door else (x, y))
        if door and ow.map.id == here:
            use(app, ow, (x, y + 1), "up")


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
