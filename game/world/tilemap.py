"""A map made of tiles, loaded from data/maps/<id>.json.

Each map is a grid of characters; the map's "legend" says which tile each
character is. TILE_RULES says how each tile behaves.
"""
import random

import pygame

from game import data, settings
# importing these adds their tiles
from game.engine import capital, city, deep, depths, heights, interiors, plains, tiles, wilds  # noqa: F401

T = settings.TILE

TILE_RULES = {
    "snow": {},
    "path": {},
    "ice": {},
    "pier": {},
    "drift": {"encounter": True},
    "water": {"solid": True},
    "pine": {"solid": True},
    "rock": {"solid": True},
    "cliff": {"solid": True},
    "pirate_fire": {"solid": True},
    "wall": {"solid": True},
    "chapel": {"solid": True},
    "roof": {"solid": True},
    "door": {"solid": True},
    "chapel_door": {"solid": True},
    # Indoors and in caves
    "boards": {},
    "dark_boards": {},
    "flags": {},
    "cave_floor": {},
    "rug": {},
    "mat": {},
    "bench": {},
    "ledge": {},
    "void": {"solid": True},
    "log_wall": {"solid": True},
    "oak_wall": {"solid": True},
    "stone_wall": {"solid": True},
    "cave_wall": {"solid": True},
    "hearth": {"solid": True},
    "forge_fire": {"solid": True},
    "weapon_rack": {"solid": True},
    "tools": {"solid": True},
    "shelf": {"solid": True},
    "casement": {"solid": True},
    "casement_day": {"solid": True},
    "stairs": {"solid": True},
    "casks": {"solid": True},
    "sea_window": {"solid": True},
    "table": {"solid": True},
    "bar": {"solid": True},
    "anvil": {"solid": True},
    "barrel": {"solid": True},
    "quench": {"solid": True},
    "crate": {"solid": True},
    "coal": {"solid": True},
    "tide_pool": {"solid": True},
    "stalagmite": {"solid": True},
    "crag": {"solid": True},
    "cave_mouth": {"solid": True},
    "clock": {"solid": True},
    # The dungeons
    "basalt": {},
    "rime": {},
    "glaze": {"slides": True},  # smooth ice: no stopping until something is in the way
    "crust": {},
    **dict.fromkeys(("basalt_wall", "rime_wall", "lava", "melt", "passage", "cliff_cave", "fire_cave", "ember_spike",
                     "ice_spike", "chest", "chest_open", "plug"), {"solid": True}),
    # The mountains, the bridge and the visions
    "golden_bridge": {},
    "gold_line": {},
    "ash": {},
    "furrow": {},
    "chasm": {"solid": True},
    "cliff_pine": {"solid": True},
    "stars": {"solid": True},
    "campfire": {"solid": True},
    "tent": {"solid": True},
    "log": {"solid": True},
    "ruin": {"solid": True},
    "mast": {"solid": True},
    "bars": {"solid": True},
    "fountain": {"solid": True},
    "stained_glass": {"solid": True},
    "crucifix": {"solid": True},
    "altar": {"solid": True},
    "candelabra": {"solid": True},
    "pew": {"solid": True},
    "bed": {"solid": True},
    # Hinshawt: the grass, and the dwarven cities
    "grass": {},
    "tall_grass": {"encounter": True},
    "trail": {},
    "ford": {},
    "stream": {"solid": True},
    "broadleaf": {"solid": True},
    "stone": {"solid": True},
    "volcano": {"solid": True},
    "eruption": {"solid": True},
    "cobble": {},
    "slates": {},
    "house_front": {"solid": True},
    "house_dark": {"solid": True},
    "house_door": {"solid": True},
    "house_roof": {"solid": True},
    "stall_red": {"solid": True},
    "stall_green": {"solid": True},
    "street_lamp": {"solid": True},
    "rubbish": {"solid": True},
    "blaze": {"solid": True},
    "hay": {"solid": True},
    "rail": {"solid": True},
    "pot": {"solid": True},
    "skull_shelf": {"solid": True},
    "armour_stand": {"solid": True},
    # The cliffs, the cave of the Eight Paths, and Macafir
    "flood": {},
    "rope_bridge": {},
    "deck": {},
    "tree_stairs": {},
    "open_door": {},
    "cliff_face": {"solid": True},
    "brink": {"solid": True},
    "cave_opening": {"solid": True},
    "arch": {"solid": True},
    "arch_shut": {"solid": True},
    "stone_door": {"solid": True},
    "basin": {"solid": True},
    "cup_shelf": {"solid": True},
    "wine": {"solid": True},
    "cup_gold": {"solid": True},
    "cup_silver": {"solid": True},
    "cup_jewel": {"solid": True},
    "cup_wood": {"solid": True},
    "gulf": {"solid": True},
    "canopy": {"solid": True},
    "cedar": {"solid": True},
    "owl_door": {"solid": True},
    "owl_window": {"solid": True},
    "oak_doors": {"solid": True},
    "throne": {"solid": True},
    # Liva, Koraq and Atalanata
    "marble": {},
    "sand": {},
    "roses": {},
    "canal_bridge": {},
    "shack_top": {},
    "scales": {},
    "hedge": {"solid": True},
    "crowd": {"solid": True},
    "alley": {"solid": True},
    "canal_clear": {"solid": True},
    "canal_grey": {"solid": True},
    "canal_black": {"solid": True},
    "canal_red": {"solid": True},
    "falls": {"solid": True},
    "marble_wall": {"solid": True},
    "city_wall": {"solid": True},
    "city_gate": {"solid": True},
    "palace_front": {"solid": True},
    "palace_door": {"solid": True},
    "cathedral_front": {"solid": True},
    "painting": {"solid": True},
    "inner_door": {"solid": True},
    "statue": {"solid": True},
    "statue_queen": {"solid": True},
    "column": {"solid": True},
    "balustrade": {"solid": True},
    "bell_tower": {"solid": True},
    "pirate_flag": {"solid": True},
    "grave": {"solid": True},
    "fin": {"solid": True},
    "horn": {"solid": True},
    "far_sea": {"solid": True},
    "wreck": {"solid": True},
    "ship": {"solid": True},
    "pirate_ship": {"solid": True},
    "liva_front": {"solid": True},
    "liva_door": {"solid": True},
    "liva_roof": {"solid": True},
    "koraq_front": {"solid": True},
    "koraq_door": {"solid": True},
    "koraq_roof": {"solid": True},
    "shack_front": {"solid": True},
    "shack_door": {"solid": True},
    "shack_roof": {"solid": True},
}


class TileMap:
    def __init__(self, map_id, met=lambda when: False):
        d = data.map_data(map_id)
        self.id = map_id
        self.name = d["name"]
        self.grid = [[d["legend"][ch] for ch in row] for row in d["rows"]]
        if "day" in d and met(d["day"]):  # {"if": flags}: when daylight comes through the windows
            self.grid = [["casement_day" if t == "casement" else t for t in row] for row in self.grid]
        self.changes = d.get("changes", [])  # [{"if": flags, "tiles": [[x, y, tile], ...]}]: once the story does that
        self.h = len(self.grid)
        self.w = len(self.grid[0])
        self.npcs = d.get("npcs", [])
        self.warps = {tuple(w["pos"]): w for w in d.get("warps", [])}
        self.encounters = d.get("encounters")
        self.white_sword = d.get("white_sword")  # {"pos": ..., "unless": ...}: where it hangs
        self.tint = d.get("tint")  # [r, g, b] the whole view is multiplied by, e.g. for night
        self.night = d.get("night")  # {"tint": ..., "if": flags}: a tint for part of the story
        self.weather = d.get("weather", None if d.get("indoors") else "snow")  # snow, storm, ash or null
        self.music = d["music"]  # a tune, or a list of {"play": tune, "if": flags}: the first that fits
        self.dungeon = d.get("dungeon")  # which dungeon this is a part of: see ADR 0007
        self.fire = d.get("fire")  # {"pos", "lines", "spent"}: where the party can rest, once a visit
        self.plugs = d.get("plugs", [])  # {"pos", "turns": flags}: boulders that turn lava aside, and back again
        self.flying = d.get("flying", False)  # the leader is in the air here, over whatever lies below
        self.unseen = d.get("unseen")  # {"if": flags}: nobody here can see the party
        self.caught = d.get("caught")  # [{"if": flags, "pos", "facing", "lines"}]: where anyone its guards see goes
        rides = d.get("horses", [])  # {"if": flags, "riders": ids}: the party rides here, or only those named
        self.horses = rides if isinstance(rides, list) else [rides]  # several: whichever applies first
        # "light": {"ambient": colour, "when": [flags, ...]}: how dark it is away from fires and windows.
        self.light = d.get("light")
        self.made = None  # the changes already made
        self.change(met)

    def change(self, met):
        """Make the changes the story has got to, and draw the map if it looks different."""
        self.signs = {tuple(s["pos"]): s["text"] for s in data.map_data(self.id).get("signs", []) if met(s)}
        due = [c for c in self.changes if met(c)]
        if due == self.made:
            return
        self.made = due
        for c in due:
            for x, y, tile in c.get("tiles", []):
                self.grid[y][x] = tile
            if "swap" in c:  # {"volcano": "eruption"}: every one of them
                self.grid = [[c["swap"].get(tile, tile) for tile in row] for row in self.grid]
            self.weather = c.get("weather", self.weather)
        self.fires = [(x, y) for y in range(self.h) for x in range(self.w) if self.grid[y][x] in tiles.FIRES]
        self.ground, self.front = self._render()
        self.light_frames = interiors.light(self.grid, self.light["ambient"]) if self.light else []

    def tile(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.grid[y][x]
        return None

    def rule(self, x, y, key):
        name = self.tile(x, y)
        return name is not None and TILE_RULES.get(name, {}).get(key, False)

    def blocked(self, x, y):
        return self.tile(x, y) is None or self.rule(x, y, "solid") and not self.flying

    def roll_encounter(self, x, y):
        """After a step: returns a list of enemy ids if a battle starts, else None."""
        if not self.encounters or not self.rule(x, y, "encounter"):
            return None
        if random.random() >= self.encounters["rate"]:
            return None
        groups = self.encounters["groups"]
        group = random.choices(groups, weights=[g["weight"] for g in groups])[0]
        return group["enemies"]

    def _render(self):
        """One ground image per sea animation frame, plus a front layer (tree tops)."""
        size = (self.w * T, self.h * T)
        grounds = [pygame.Surface(size).convert() for _ in range(tiles.WATER_FRAMES)]
        front = pygame.Surface(size, pygame.SRCALPHA)
        for y in range(self.h):
            for x in range(self.w):
                for f, ground in enumerate(grounds):
                    img, top = tiles.draw(tiles.Ctx(self.grid, x, y, f))
                    ground.blit(img, (x * T, y * T))
                    if top is not None and f == 0:
                        front.blit(top, (x * T, (y - 1) * T))
        return grounds, front
