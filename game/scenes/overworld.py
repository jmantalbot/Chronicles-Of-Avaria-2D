"""Walking around a map: movement, talking, signs, warps and random battles."""
import math
import random
from collections import deque
from functools import cache

import pygame

from game import data, settings
from game.engine import art, ui
from game.engine.app import Scene
from game.engine.backdrops import BAYER
from game.scenes.card import Card
from game.scenes.dialogue import Dialogue
from game.scenes.pause import PauseMenu
from game.world.actor import STEP, Actor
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
        self.walks = []          # story walks under way
        self.glides = []         # people and boats being carried along, whatever the ground
        self.stone = None        # a stone in flight
        self.brief = None        # who is holding a pose only until the pause ends
        self.pause = 0.0         # seconds before the next story step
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

    def place_npcs(self, keep=False):
        """Who is on the map depends on how far the story has got. Those who stay keep their place."""
        here = {id(n.data): n for n in self.npcs} if keep else {}
        self.npcs = []
        for n in self.map.npcs:
            if self.app.state.met(n):
                npc = here.get(id(n)) or Actor(*n["pos"], n["look"], n.get("facing", "down"))
                npc.data = n
                npc.pose = n.get("pose", npc.pose)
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

    def actor(self, name):
        """Whoever a story step means: the player's character, or an NPC by "id" or name."""
        if name == self.app.state.party[0].name:
            return self.player
        return next(n for n in self.npcs if name in (n.data.get("id"), n.data["name"]))

    def route(self, actor, goal):
        """The shortest way for an actor to a tile, around walls and people, as directions."""
        start, goal = (actor.x, actor.y), tuple(goal)
        taken = {(a.x, a.y) for a in [self.player, *self.npcs] if a is not actor} - {goal}
        came, queue = {start: None}, deque([start])
        while queue and goal not in came:
            at = queue.popleft()
            for d, (dx, dy) in STEP.items():
                n = (at[0] + dx, at[1] + dy)
                if n not in came and n not in taken and not self.map.blocked(*n):
                    came[n] = (at, d)
                    queue.append(n)
        if goal not in came:
            raise ValueError(f"no way from {start} to {goal} on {self.map.id}")
        path = []
        while came[goal]:
            goal, d = came[goal]
            path.append(d)
        return path[::-1]

    def act_out(self, dt):
        """Carry on with story walks, glides and pauses. Returns True while the script must wait for them."""
        for walk in self.walks:
            actor, path = walk["actor"], walk["path"]
            actor.update(dt, walk["speed"])
            if not actor.moving and path and not actor.try_step(path.pop(0), self.map, []):
                raise ValueError(f"a story walk on {self.map.id} runs into something at {actor.facing_tile()}")
        self.walks = [w for w in self.walks if w["actor"].moving or w["path"]]
        for g in self.glides:
            step = min(dt, g["left"])
            g["left"] -= step
            for a in g["actors"]:
                a.px += g["by"][0] * T * step / g["for"]
                a.py += g["by"][1] * T * step / g["for"]
                a.x, a.y = round(a.px / T), round(a.py / T)
        self.glides = [g for g in self.glides if g["left"] > 0]
        if self.stone and self.stone.done(dt):
            self.stone = None
        for a in [self.player, *self.npcs]:
            a.pose_time += dt
        self.pause = max(0.0, self.pause - dt)
        if self.brief and not self.pause:
            self.brief.pose = self.brief = None
        self.app.state.pos = (self.player.x, self.player.y)
        return bool(self.pause or self.stone or any(w["wait"] for w in self.walks + self.glides))

    def run_step(self, step):
        state = self.app.state
        if "say" in step:
            self.app.push(Dialogue(self.app, step["say"], step.get("by")))
        elif "walk" in step:
            actor = self.actor(step["walk"])
            path = list(step["path"]) if "path" in step else self.route(actor, step["to"])
            speed = settings.RUN_SPEED if step.get("run") else settings.WALK_SPEED
            self.walks.append({"actor": actor, "path": path, "speed": speed, "wait": step.get("wait", True)})
        elif "glide" in step:
            self.glides.append({"actors": [self.actor(n) for n in step["glide"]], "by": step["by"],
                                "for": step["for"], "left": step["for"], "wait": step.get("wait", True)})
        elif "place" in step:
            actor = self.actor(step["place"])
            actor.x, actor.y = step["at"]
            actor.px, actor.py = actor.x * T, actor.y * T
        elif "toss" in step:
            self.stone = Stone(self.actor(step["toss"]), step["to"], step.get("skips", 0), step.get("star", False))
        elif "turn" in step:
            self.actor(step["turn"]).facing = step["to"]
        elif "pause" in step:
            self.pause = step["pause"]
        elif "act" in step:
            actor = self.actor(step["act"])
            actor.pose, actor.pose_time, actor.shift = step["pose"], 0.0, step.get("shift", 0)
            if "for" in step:
                self.pause, self.brief = step["for"], actor
            if step["pose"] == "rummage":
                actor.facing = "down"
        elif "carry" in step:
            self.actor(step["carry"]).carrying = step["sword"]
        elif "wear" in step:
            member = next(m for m in state.party if m.id == step["wear"])
            member.look = {**member.look, **step["look"]}
            self.player.look = state.party[0].look
        elif "warp" in step:
            self.load_map(step["warp"], step["at"], step.get("facing", "down"))
        elif "card" in step:
            self.fade = 1.0
            self.app.push(Card(self.app, step["card"]))
        elif "set" in step:
            state.flags.add(step["set"])
            self.place_npcs(keep=True)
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
        if self.act_out(dt):
            return
        if self.script and not self.player.moving:
            # "warp" then "card" play back to back in the dark; everything else waits for the fade.
            # Steps that take no time all happen in the same frame.
            while (self.script and (self.fade == 0 or "card" in self.script[0]) and self.app.scenes[-1] is self
                   and not self.act_out(0)):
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
        if self.stone:
            self.stone.draw(surf, cam)
        surf.blit(self.map.front, (-cam[0], -cam[1]))
        if self.map.tint:
            surf.fill(self.map.tint, special_flags=pygame.BLEND_RGB_MULT)
        for x, y in self.map.fires:
            glow = firelight(int(self.time * 7) % 3)
            surf.blit(glow, glow.get_rect(center=(x * T + T // 2 - cam[0], y * T + T // 2 - cam[1])),
                      special_flags=pygame.BLEND_RGB_ADD)
        if self.map.light and self.app.state.met(self.map.light):
            surf.blit(self.map.light_frames[frame], (-cam[0], -cam[1]), special_flags=pygame.BLEND_RGB_MULT)
        hanging = self.map.white_sword
        if hanging and self.app.state.met(hanging):  # drawn over the dark: it makes its own light
            x, y = hanging["pos"][0] * T + T // 2 - cam[0], hanging["pos"][1] * T + 34 - cam[1]
            glow = swordlight(int(4 + 2 * math.sin(self.time * 1.6)))
            surf.blit(glow, glow.get_rect(center=(x, y)), special_flags=pygame.BLEND_RGB_ADD)
            surf.blit(art.white_sword(), art.white_sword().get_rect(center=(x, y)))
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


@cache
def swordlight(strength):
    """The white sword's own faint, cold light."""
    s = pygame.Surface((56, 76))
    for y in range(76):
        for x in range(56):
            k = int(max(0.0, 1 - math.hypot(x / 28 - 1, y / 38 - 1)) * strength + BAYER[y & 3][x & 3] / 16)
            s.set_at((x, y), (9 * k, 11 * k, 15 * k))
    return s


class Stone:
    """A stone (or a sea star) thrown over the water, skipping as many times as it is told."""

    def __init__(self, thrower, to, skips, star):
        self.start = thrower.px + T // 2, thrower.py + 4
        self.end = to[0] * T + T // 2, to[1] * T + T // 2
        self.hops, self.star, self.t = skips + 1, star, 0.0
        self.time = 0.35 + 0.3 * self.hops

    def done(self, dt):
        self.t += dt
        return self.t > self.time + 0.6  # the last ripple spreads

    def at(self, f):
        return tuple(a + (b - a) * f for a, b in zip(self.start, self.end, strict=True))

    def draw(self, surf, cam):
        f = min(1.0, self.t / self.time)
        for hop in range(1, self.hops + 1):
            age = self.t - self.time * hop / self.hops
            if 0 <= age < 0.6:
                x, y = self.at(hop / self.hops)
                r = 3 + int(age * 18)
                pygame.draw.ellipse(surf, (150, 176, 204), (x - cam[0] - r, y - cam[1] - r // 2, 2 * r, r), 1)
        if f < 1:
            x, y = self.at(f)
            arc = f * self.hops
            y -= abs(math.sin(math.pi * arc)) * 22 / (1 + int(arc))
            if self.star:
                x, y = round(x - cam[0]), round(y - cam[1])
                pygame.draw.line(surf, (206, 112, 84), (x - 3, y), (x + 3, y), 2)
                pygame.draw.line(surf, (226, 142, 104), (x, y - 3), (x, y + 3), 2)
            else:
                pygame.draw.ellipse(surf, (188, 192, 204), (round(x - cam[0]) - 3, round(y - cam[1]) - 1, 6, 4))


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
