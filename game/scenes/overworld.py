"""Walking around a map: movement, talking, signs, warps and random battles."""
import math
import random
from collections import deque
from functools import cache

import pygame

from game import data, settings
from game.engine import ui
from game.engine.app import Scene
from game.engine.backdrops import BAYER
from game.scenes.card import Card
from game.scenes.dialogue import Dialogue
from game.scenes.pause import PauseMenu
from game.world.actor import Actor
from game.world.tilemap import TileMap

T = settings.TILE
DIRECTIONS = ("up", "down", "left", "right")
GOAL_TIME = 5.0  # seconds a new goal stays on screen


class Overworld(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.fade = 1.0          # 1 = black; fades in on map load
        self.pending_warp = None
        self.snowfall = Snowfall()
        self.time = 0.0
        self.script = deque()    # story steps still to play
        self.goal_time = 0.0
        self.load_map(app.state.map_id, app.state.pos, app.state.facing)

    def load_map(self, map_id, pos, facing):
        state = self.app.state
        state.map_id, state.pos, state.facing = map_id, tuple(pos), facing
        self.map = TileMap(map_id)
        self.player = Actor(*pos, state.party[0].look, facing)
        self.place_npcs()
        self.entered = True  # look for a story scene that starts on arrival
        self.banner = 2.0  # seconds to show the map name
        self.fade = 1.0

    def place_npcs(self):
        """Who is on the map depends on how far the story has got."""
        self.npcs = []
        for n in self.map.npcs:
            if self.app.state.met(n):
                npc = Actor(*n["pos"], n["look"], n.get("facing", "down"))
                npc.data = n
                self.npcs.append(npc)

    # ------------------------------------------------------------- story
    def play(self, **trigger):
        """Start the first story scene waiting for this trigger. Each scene plays once."""
        state = self.app.state
        for scene in data.story():
            on = scene["on"]
            if scene["id"] in state.flags or not state.met(scene) or on.keys() != trigger.keys():
                continue
            if all(trigger[k] in on[k] if k == "at" else trigger[k] == on[k] for k in on):
                state.flags.add(scene["id"])
                self.script.extend(scene["do"])
                return True
        return False

    def run_step(self, step):
        state = self.app.state
        if "say" in step:
            self.app.push(Dialogue(self.app, step["say"], step.get("by")))
        elif "warp" in step:
            self.load_map(step["warp"], step["at"], step.get("facing", "down"))
        elif "card" in step:
            self.fade = 1.0
            self.app.push(Card(self.app, step["card"]))
        elif "set" in step:
            state.flags.add(step["set"])
            self.place_npcs()
        elif "party" in step:
            state.set_party(step["party"])
            self.player.look = state.party[0].look
        elif "goal" in step:
            state.goal = step["goal"]
            self.goal_time = GOAL_TIME
        elif "italos" in step:
            state.italos += step["italos"]
        elif "give" in step:
            for item, count in step["give"].items():
                state.items[item] = state.items.get(item, 0) + count
        elif "heal" in step:
            self.rest()
        elif "losing_battle" in step or "sparring" in step:
            from game.scenes.battle import BattleIntro  # avoid an import cycle
            self.app.push(BattleIntro(self.app, step.get("losing_battle") or step["sparring"], step=step))
        else:
            raise ValueError(f"unknown story step: {step}")

    # ------------------------------------------------------------ update
    def update(self, dt):
        self.time += dt
        self.banner = max(0.0, self.banner - dt)
        self.goal_time = max(0.0, self.goal_time - dt)
        if self.pending_warp:
            self.fade = min(1.0, self.fade + dt * 4)
            if self.fade >= 1.0:
                w = self.pending_warp
                self.pending_warp = None
                self.load_map(w["to"], w["dest"], w["facing"])
            return
        self.fade = max(0.0, self.fade - dt * 3)

        if self.entered and not self.script:
            self.entered = False
            self.play(enter=self.map.id)
        if self.script and not self.player.moving:
            # "warp" then "card" play back to back in the dark; everything else waits for the fade.
            if self.fade == 0 or "card" in self.script[0]:
                self.run_step(self.script.popleft())
            return

        p = self.player
        speed = settings.RUN_SPEED if self.input.held("run") else settings.WALK_SPEED
        if p.update(dt, speed):
            self.on_step()
            if self.pending_warp or self.app.scenes[-1] is not self:
                return

        if p.moving:
            return
        if self.input.pressed("menu"):
            self.app.push(PauseMenu(self.app))
            return
        if self.input.pressed("confirm"):
            self.interact()
            return
        for d in DIRECTIONS:
            if self.input.held(d):
                if not p.try_step(d, self.map, self.npcs):
                    p.anim = 0
                break

    def on_step(self):
        p = self.player
        state = self.app.state
        state.pos, state.facing = (p.x, p.y), p.facing
        warp = self.map.warps.get((p.x, p.y))
        if warp:
            self.take_warp(warp)
            return
        if self.play(step=self.map.id, at=[p.x, p.y]):
            return
        enemies = self.map.roll_encounter(p.x, p.y)
        if enemies:
            from game.scenes.battle import BattleIntro  # avoid an import cycle
            self.app.push(BattleIntro(self.app, enemies, on_defeat=self.after_defeat))

    def take_warp(self, warp):
        if self.app.state.met(warp):
            self.pending_warp = warp
        else:
            self.app.push(Dialogue(self.app, warp["closed"]))

    def after_defeat(self):
        """Wake up somewhere safe, a little poorer. Where depends on the story."""
        state = self.app.state
        for m in state.party:
            m.restore_all()
        state.italos //= 2
        wake = next(d for d in data.load("defeat") if state.met(d))
        self.load_map(wake["map"], wake["pos"], wake["facing"])
        self.app.push(Dialogue(self.app, wake["lines"]))

    def interact(self):
        tx, ty = self.player.facing_tile()
        for npc in self.npcs:
            if (npc.x, npc.y) == (tx, ty):
                npc.facing = {"up": "down", "down": "up", "left": "right", "right": "left"}[self.player.facing]
                n = npc.data
                if self.play(talk=n["name"]):
                    return
                on_close = self.rest if n.get("heals") else None
                self.app.push(Dialogue(self.app, n["lines"], n["name"], on_close))
                return
        warp = self.map.warps.get((tx, ty))
        if warp and self.map.blocked(tx, ty):  # a door: you go in by facing it
            self.take_warp(warp)
            return
        sign = self.map.signs.get((tx, ty))
        if sign:
            self.app.push(Dialogue(self.app, [sign]))

    def rest(self):
        for m in self.app.state.party:
            m.restore_all()

    # -------------------------------------------------------------- draw
    def camera(self):
        cx = self.player.px + T / 2 - settings.VIEW_W / 2
        cy = self.player.py + T / 2 - settings.VIEW_H / 2
        mw, mh = self.map.w * T, self.map.h * T
        cx = max(0, min(cx, mw - settings.VIEW_W)) if mw > settings.VIEW_W else (mw - settings.VIEW_W) / 2
        cy = max(0, min(cy, mh - settings.VIEW_H)) if mh > settings.VIEW_H else (mh - settings.VIEW_H) / 2
        return round(cx), round(cy)

    def draw(self, surf):
        cam = self.camera()
        frame = int(self.time * 3) % len(self.map.ground)
        surf.blit(self.map.ground[frame], (-cam[0], -cam[1]))
        # Draw actors top to bottom so lower ones overlap higher ones.
        for actor in sorted(self.npcs + [self.player], key=lambda a: a.py):
            actor.draw(surf, cam)
        surf.blit(self.map.front, (-cam[0], -cam[1]))
        if self.map.tint:
            surf.fill(self.map.tint, special_flags=pygame.BLEND_RGB_MULT)
        for x, y in self.map.fires:
            glow = firelight(int(self.time * 7) % 3)
            surf.blit(glow, glow.get_rect(center=(x * T + T // 2 - cam[0], y * T + T // 2 - cam[1])),
                      special_flags=pygame.BLEND_RGB_ADD)
        if self.map.light and self.app.state.met(self.map.light):
            surf.blit(self.map.light_frames[frame], (-cam[0], -cam[1]), special_flags=pygame.BLEND_RGB_MULT)
        if not self.map.indoors:
            self.snowfall.draw(surf, cam, self.time)

        if self.banner > 0:
            w = ui.text_width(self.map.name) + 32
            r = ui.box(surf, (8, 8, w, 34))
            ui.text(surf, self.map.name, (r.x + 16, r.y + 9))

        if self.goal_time > 0 and self.app.state.goal:
            w = ui.text_width(self.app.state.goal) + 32
            r = ui.box(surf, (settings.VIEW_W - w - 8, 8, w, 34))
            ui.text(surf, self.app.state.goal, (r.x + 16, r.y + 9), settings.COLOR_HILITE)

        if self.fade > 0:
            veil = pygame.Surface(surf.get_size())
            veil.set_alpha(int(255 * self.fade))
            surf.blit(veil, (0, 0))


@cache
def firelight(flicker):
    """A pool of warm light to add over the night, fading out in dithered steps."""
    rx, ry = 100 + flicker * 3, 68 + flicker * 2
    s = pygame.Surface((2 * rx, 2 * ry))
    for y in range(2 * ry):
        for x in range(2 * rx):
            k = int(max(0.0, 1 - math.hypot(x / rx - 1, y / ry - 1)) * 8 + BAYER[y & 3][x & 3] / 16)
            if k:
                s.set_at((x, y), (17 * k, 8 * k, 2 * k))
    return s


class Snowfall:
    """Flakes in three depths: near ones are bigger, faster and move more with the camera."""

    def __init__(self, count=90, seed=7):
        r = random.Random(seed)
        self.flakes = [(r.random() * settings.VIEW_W, r.random() * settings.VIEW_H, r.choice((0, 0, 1, 1, 2)),
                        r.random() * 6.28) for _ in range(count)]

    def draw(self, surf, cam, t):
        w, h = settings.VIEW_W, settings.VIEW_H
        for x0, y0, depth, phase in self.flakes:
            speed = (14, 26, 44)[depth]
            parallax = (0.3, 0.6, 1.0)[depth]
            x = (x0 + math.sin(t * 0.9 + phase) * 6 - cam[0] * parallax + t * 8) % w
            y = (y0 + t * speed - cam[1] * parallax) % h
            if depth == 2:
                surf.fill((255, 255, 255), (int(x), int(y), 2, 2))
            elif depth == 1:
                surf.fill((240, 246, 255), (int(x), int(y), 1, 2) if int(t * 4 + phase) % 2 else (int(x), int(y), 2, 1))
            else:
                surf.set_at((int(x), int(y)), (214, 226, 246))
