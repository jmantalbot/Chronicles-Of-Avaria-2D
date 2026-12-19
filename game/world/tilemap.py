"""A map made of tiles, loaded from data/maps/<id>.json.

Each map is a grid of characters; the map's "legend" says which tile each
character is. TILE_RULES says how each tile behaves.
"""
import random

import pygame

from game import data, settings
from game.engine import art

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
    "wall": {"solid": True},
    "chapel": {"solid": True},
    "roof": {"solid": True},
    "door": {"solid": True},
    "chapel_door": {"solid": True},
}


class TileMap:
    def __init__(self, map_id):
        d = data.map_data(map_id)
        self.id = map_id
        self.name = d["name"]
        self.grid = [[d["legend"][ch] for ch in row] for row in d["rows"]]
        self.h = len(self.grid)
        self.w = len(self.grid[0])
        self.npcs = d.get("npcs", [])
        self.signs = {tuple(s["pos"]): s["text"] for s in d.get("signs", [])}
        self.warps = {tuple(w["pos"]): w for w in d.get("warps", [])}
        self.encounters = d.get("encounters")
        self.image = self._render()

    def tile(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.grid[y][x]
        return None

    def rule(self, x, y, key):
        name = self.tile(x, y)
        return name is not None and TILE_RULES.get(name, {}).get(key, False)

    def blocked(self, x, y):
        return self.tile(x, y) is None or self.rule(x, y, "solid")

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
        img = pygame.Surface((self.w * T, self.h * T)).convert()
        for y, row in enumerate(self.grid):
            for x, name in enumerate(row):
                img.blit(art.tile(name), (x * T, y * T))
        return img
