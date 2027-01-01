"""Start at any scene of the story, for testing.

Everything the earlier scenes would have changed is applied first, so the
party, the bag, the swords and the flags are what a player would arrive with.
"""
from game import data, settings
from game.scenes.overworld import Overworld
from game.state import GameState, raise_to
from game.world.actor import STEP
from game.world.tilemap import TILE_RULES


def start(app, scene_id):
    app.state = state_before(scene_id)
    ow = Overworld(app)
    app.replace_all(ow)
    on = next(s for s in data.story() if s["id"] == scene_id)["on"]
    if "talk" in on or "look" in on:
        ow.interact()
    elif "step" in on:
        ow.on_step()
    # a scene that starts on entering a map starts by itself


def state_before(scene_id):
    state = GameState.new_game()
    for chapter in data.load("chapters"):
        scenes = data.load(f"story/{chapter['story']}")
        if any(s["id"] == scene_id for s in scenes):
            for m in [*state.party, *state.away.values()]:
                raise_to(m, chapter["level"])
        for scene in scenes:
            go_to(state, scene["on"])
            if scene["id"] == scene_id:
                state.rest()
                return state
            state.flags.add(scene["id"])
            for step in scene["do"]:
                if "warp" in step:
                    state.map_id, state.pos, state.facing = step["warp"], tuple(step["at"]), step.get("facing", "down")
                else:
                    state.apply(step)
    raise ValueError(f"no scene called {scene_id}")


def join_volume(state, volume):
    """The party of a volume the story hasn't reached yet, wherever it stands."""
    state.order = []
    state.flags.add("later_volume")
    state.set_party(volume["party"])
    for m in state.party:
        raise_to(m, volume["level"])


def go_to(state, on):
    """Stand where the scene starts: just inside its map, on its tile, or in front of who or what it is about."""
    if "step" in on:
        state.map_id, state.pos = on["step"], tuple(on["at"][0])
    elif "look" in on:
        rows, legend = (data.map_data(on["look"])[k] for k in ("rows", "legend"))
        x, y = on["at"][0]
        state.map_id = on["look"]
        state.facing, state.pos = next((facing, (x - dx, y - dy)) for facing, (dx, dy) in STEP.items()
                                       if not TILE_RULES[legend[rows[y - dy][x - dx]]].get("solid"))
    elif "talk" in on:
        state.map_id, state.pos, state.facing = beside(state, on["talk"])
    elif state.map_id != on["enter"]:
        warp = next(w for m in [state.map_id, *maps()] for w in data.map_data(m).get("warps", [])
                    if w["to"] == on["enter"])
        state.map_id, state.pos, state.facing = warp["to"], tuple(warp["dest"]), warp["facing"]


def maps():
    return sorted(p.stem for p in (settings.DATA / "maps").glob("*.json"))


def beside(state, name):
    for map_id in [state.map_id, *maps()]:
        d = data.map_data(map_id)
        here = [n for n in d.get("npcs", []) if state.met(n)]
        for npc in here:
            for facing, (dx, dy) in STEP.items():
                x, y = npc["pos"][0] - dx, npc["pos"][1] - dy
                free = 0 <= y < len(d["rows"]) and 0 <= x < len(d["rows"][0]) and [x, y] not in [n["pos"] for n in here]
                if npc["name"] == name and free and not TILE_RULES[d["legend"][d["rows"][y][x]]].get("solid"):
                    return map_id, (x, y), facing
    raise ValueError(f"nobody called {name} can be reached")
