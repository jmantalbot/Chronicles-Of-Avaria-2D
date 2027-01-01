"""Walking around a map: movement, talking, signs, warps and random battles."""
import math
import random
from collections import deque
from functools import cache, partial
from itertools import cycle, pairwise

import pygame

from game import data, settings
from game.engine import art, music, ui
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
FLASH_TIME = 0.9
SIGHT = 5  # tiles a guard sees ahead
LOOK_TIME = 1.7  # seconds before a guard turns to look another way
STALK_TIME, STALK_SPEED = 0.9, 2.5  # seconds between a foe's paces, and tiles a second
FIRE_SHARE = 0.5  # of the missing MP
READ_TIME = 1.6, 0.055   # seconds a heard line stays: for any line, and more for each letter
FLAKES = ((214, 226, 246), (240, 246, 255), (255, 255, 255))  # far, middle, near
ASH = ((70, 64, 70), (104, 96, 100), (132, 122, 122))


class Overworld(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.fade = 1.0          # 1 = black; fades in on map load
        self.pending_warp = None
        self.weather = {"snow": Snowfall(), "storm": Snowfall(420, wind=460, fall=5),
                        "ash": Snowfall(70, wind=3, fall=0.5, colors=ASH), "rain": Rainfall()}
        self.flash = 0.0         # seconds of white light left
        self.shake = 0.0         # seconds the ground still trembles
        self.time = 0.0
        self.script = deque()    # story steps still to play
        self.playing = None      # the id of the scene they came from
        self.goal_time = 0.0
        self.player = None
        self.followers = []      # the rest of the party, walking behind
        self.puffs = []          # snow kicked up: [x, y, vx, vy, seconds left]
        self.walks = []          # story walks under way
        self.glides = []         # people and boats being carried along, whatever the ground
        self.stone = None        # a stone in flight
        self.brief = None        # who is holding a pose only until the pause ends
        self.trial = None        # a trial under way: its step, and what the scene does after it
        self.heard = None        # words that come and go by themselves: (who, text)
        self.pace = settings.WALK_SPEED
        self.pause = 0.0         # seconds before the next story step
        self.load_map(app.state.map_id, app.state.pos, app.state.facing)

    def load_map(self, map_id, pos, facing):
        state = self.app.state
        if data.map_data(map_id).get("dungeon") != data.map_data(state.map_id).get("dungeon"):
            state.beaten.clear()  # whoever was beaten in there comes back
        state.map_id, state.pos, state.facing = map_id, tuple(pos), facing
        self.map = TileMap(map_id, state.met)
        self.fled = None  # the foe the party last ran from, until it is out of reach
        mount = self.player and self.player.mount
        self.player = Actor(*pos, state.leader_look(), facing)
        self.player.flying = self.map.flying
        self.player.mount = mount if self.script else None  # a story ride carries on into the next map
        self.puffs.clear()
        self.tune = None  # a tune a story scene asked for, until the next map
        self.place_npcs()
        self.gather_followers()
        self.find_tint()
        self.entered = True  # look for a story scene that starts on arrival
        self.banner = 2.0  # seconds to show the map name
        self.fade = 1.0

    def find_tint(self):
        night = self.map.night
        self.tint = night["tint"] if night and self.app.state.met(night) else self.map.tint

    def map_tune(self):
        tunes = self.map.music
        return tunes if isinstance(tunes, str) else next(t["play"] for t in tunes if self.app.state.met(t))

    def place_npcs(self, keep=False):
        """Who is on the map depends on how far the story has got. Those who stay keep their place."""
        here = {id(n.data): n for n in self.npcs} if keep else {}
        self.npcs = []
        for n in self.map.npcs:
            if self.app.state.met(n) and self.foe_id(n) not in self.app.state.beaten:
                npc = here.get(id(n)) or Actor(*n["pos"], n["look"], n.get("facing", "down"))
                npc.data = n
                npc.pose = n.get("pose", npc.pose)
                self.npcs.append(npc)
        self.find_unseen()

    def find_unseen(self):
        """Whether a word hides the party on this map: {"unseen": {"if": flags}}."""
        hidden = self.map.unseen is not None and self.app.state.met(self.map.unseen)
        for a in [self.player, *self.followers]:
            a.unseen = hidden

    def gather_followers(self):
        """The rest of the party falls in behind whoever leads."""
        p = self.player
        self.lead = (p.x, p.y)  # the leader's tile when the others last looked
        others = self.app.state.others()
        self.followers = [Actor(p.x, p.y, m.look, p.facing) for m in others]
        for f, m in zip(self.followers, others, strict=True):
            f.member, f.path = m, []  # path: the tiles between them and the leader, his own last
        self.find_unseen()
        if ride := self.ride():
            riders, own = ride.get("riders"), data.load("horses")
            coats = own["coats"] if self.app.state.met(own) else {}
            for a, who, coat in zip([p, *self.followers], [self.app.state.party[0], *others],
                                    cycle(("bay", "grey")), strict=False):
                if "body" in a.look and (riders is None or who.id in riders):  # an animal goes on its own feet
                    a.mount = Actor(p.x, p.y, {"sprite": coats.get(who.id, coat)})
            back = {"up": "down", "down": "up", "left": "right", "right": "left"}[p.facing]
            sides = [d for d in DIRECTIONS if d not in (back, p.facing)]
            spots = [(p.x + 2 * STEP[d][0], p.y + 2 * STEP[d][1]) for d in (back, *sides, p.facing)]
            for f in self.followers:  # two horses don't fit on one tile, so they start apart
                while spots:
                    x, y = spots.pop(0)
                    if not self.map.blocked(x, y) and (x, y) not in self.map.warps:
                        f.x, f.y = x, y
                        f.path = self.way_to_leader(f)
                        if len(f.path) <= 4:
                            f.px, f.py = x * T, y * T
                            break
                        f.x, f.y, f.path = p.x, p.y, []

    def ride(self):
        """The map's entry that puts the party on horseback just now, or None on foot."""
        return next((h for h in self.map.horses if self.app.state.met(h)), None)

    def way_to_leader(self, f):
        """The tiles a follower would walk to reach the leader, when they have lost his footsteps."""
        x, y = f.x, f.y
        try:
            steps = self.route(f, self.lead)
        except ValueError:
            return [self.lead]
        path = []
        for d in steps:
            x, y = x + STEP[d][0], y + STEP[d][1]
            path.append((x, y))
        return path

    def fall_in(self):
        """Note where the leader has stepped, and start anyone who now has room to follow."""
        p, last = self.player, self.lead
        self.lead = tile = (p.x, p.y)
        staged = [w["actor"] for w in self.walks]
        gap = 2 if p.mount else 1  # horses need more room
        for i, f in enumerate(self.followers, 1):
            if f in staged or self.script and f.pose:
                f.path = None  # the scene has them doing something else
                continue
            if tile != last:
                here = (f.x, f.y)
                if tile == here and math.dist(tile, last) == 1:  # he turned back: they change places
                    self.send(f, last)
                    f.path = [tile]
                elif f.path is not None and tile in f.path:
                    f.path = f.path[:f.path.index(tile) + 1]
                elif f.path is not None and all(math.dist(a, b) == 1 for a, b in pairwise([here, *f.path, tile])):
                    f.path.append(tile)
                else:
                    f.path = self.way_to_leader(f)
            if f.path and not f.moving:
                if len(f.path) > i * gap:
                    self.send(f, f.path.pop(0))
                elif not self.script:
                    f.face(f.path[0])

    def send(self, f, tile):
        f.face(tile)
        f.x, f.y = tile
        f.moving, f.pose = True, None

    def follow(self, dt):
        """Everyone walks in the leader's footsteps, in time with him."""
        others, walking = self.app.state.others(), {f.member: f for f in self.followers}
        if list(walking) != others:
            self.player.look = self.app.state.leader_look()
            if walking.keys() == set(others):  # only the line-up has changed: they stay where they stood
                self.followers = [walking[m] for m in others]
                for f in self.followers:
                    f.path = None
            else:
                self.gather_followers()
        self.fall_in()
        gap = 2 if self.player.mount else 1
        staged = [w["actor"] for w in self.walks]
        for i, f in enumerate(self.followers, 1):
            if f not in staged:
                behind = len(f.path or ()) - i * gap  # tiles to catch up
                f.update(dt, self.pace * (1 + max(0, behind)))
        self.fall_in()

    def kick_up(self, actor, count):
        """Snow thrown up by hooves."""
        for _ in range(count):
            self.puffs.append([actor.px + random.uniform(-14, 46), actor.py + 28 + random.uniform(-2, 4),
                               random.uniform(-26, 26), random.uniform(-46, -12), 0.4])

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
                self.playing = scene["id"]
                self.script.extend(scene["do"])
                return True
        return False

    def actor(self, name):
        """Whoever a story step means: the player's character, or an NPC by "id" or name."""
        if name == self.app.state.party[0].name:
            return self.player
        for f in self.followers:
            if f.member.name == name:
                return f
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
            if actor.mount and actor.moving and random.random() < dt * 24:
                self.kick_up(actor, 2)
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
                if "leap" in g:
                    a.lift = max(0.0, math.sin(math.pi * (1 - g["left"] / g["for"]))) * g["leap"]
                    if g["left"] <= 0:
                        a.lift = 0
                        self.kick_up(a, 26)
        self.glides = [g for g in self.glides if g["left"] > 0]
        if self.stone and self.stone.done(dt):
            self.stone = None
        for a in [self.player, *self.npcs, *self.followers]:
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
            if actor.mount and step.get("run"):
                speed = settings.GALLOP_SPEED
            actor.pose = None
            self.walks.append({"actor": actor, "path": path, "speed": speed, "wait": step.get("wait", True)})
        elif "glide" in step:
            self.glides.append({"actors": [self.actor(n) for n in step["glide"]], "by": step["by"],
                                "for": step["for"], "left": step["for"], "wait": step.get("wait", True),
                                **({"leap": step["leap"]} if "leap" in step else {})})
        elif "flash" in step:
            self.flash = FLASH_TIME
            self.pause = step["flash"]
        elif "prepare" in step:  # no saving here: a save would forget the rest of the scene
            self.app.push(PauseMenu(self.app, saving=False))
        elif "hear" in step:
            self.heard = step.get("by"), step["hear"]
            self.pause = READ_TIME[0] + READ_TIME[1] * len(step["hear"])
        elif "trial" in step:
            self.trial = (step, list(self.script)) if step["trial"] else None
            if step["trial"]:
                self.script.extendleft(reversed([*step["trial"], {"trial": None}]))
        elif "plain" in step:  # as they dressed at home, before the journey
            member = next(m for m in state.party if m.name == step["plain"])
            self.actor(step["plain"]).look = data.party()[member.id]["look"]
        elif "shake" in step:
            self.shake = self.pause = step["shake"]
        elif "music" in step:
            self.tune = step["music"]
        elif "mount" in step:
            self.mount(self.actor(step["mount"]), step)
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
            actor = self.actor(step["carry"])
            held = step["sword"]  # true: their own; or "white" or "black"
            actor.carrying = actor.look.get("sword", "white") if held is True else held
        elif "warp" in step:
            self.load_map(step["warp"], step["at"], step.get("facing", "down"))
        elif "card" in step:
            self.fade = 1.0
            self.app.push(Card(self.app, step["card"]))
        elif "battle" in step or "losing_battle" in step or "sparring" in step:
            from game.scenes.battle import BattleIntro  # avoid an import cycle
            foes = step.get("battle") or step.get("losing_battle") or step["sparring"]
            after = None
            if "again" in step:  # a boss: beaten, they rest and try once more
                after = partial(self.try_again, step)
            elif "retreat" in step:  # a boss nobody has to fight
                after = partial(self.retreat, step)
            elif "fall" in step:  # a dungeon's boss
                after = self.fall
            elif "battle" in step:  # won or lost, the story goes on
                after = state.rest
            self.app.push(BattleIntro(self.app, foes, on_defeat=after, step=step))
        elif self.apply(step):
            self.player.look = state.leader_look()
            if "set" in step:
                self.map.change(state.met)
                self.place_npcs(keep=True)
                self.find_tint()
            elif "goal" in step:
                self.goal_time = GOAL_TIME
        else:
            raise ValueError(f"unknown story step: {step}")

    def try_again(self, step):
        self.app.state.rest()
        self.script.extendleft([step, {"prepare": True}, {"say": step["again"]}])

    def retreat(self, step):
        """Beaten, they rest and go on their way. The scene is over, and can be started again."""
        self.app.state.rest()
        self.app.state.flags.discard(self.playing)
        self.script = deque([{"say": step["retreat"]}])

    def fail_trial(self):
        """The leader moved. Everything goes back to how the trial began."""
        step, after = self.trial
        self.trial = self.heard = self.brief = None
        self.walks.clear()
        self.glides.clear()
        self.pause, self.flash = 0.0, FLASH_TIME
        self.player.pose = None
        self.place_npcs()
        self.script = deque([{"say": step["moved"]}, step, *after])

    def apply(self, step):
        """A step that changes the state. If that changes who is here, or who rides, they stay where they stood."""
        state = self.app.state
        others, rode = state.others(), self.ride()
        stood = {a.data["name"]: a for a in self.npcs} | {f.member.name: f for f in self.followers}
        done = state.apply(step)
        if others != state.others() or rode != self.ride():
            self.player.mount = None
            self.gather_followers()
            for f in self.followers:
                if f.member.name in stood:
                    was = stood[f.member.name]
                    f.x, f.y, f.px, f.py, f.facing, f.pose = was.x, was.y, was.px, was.py, was.facing, was.pose
                    f.path = None  # they find their own way when the leader next moves
        return done

    def mount(self, actor, step):
        """Climb onto the animal named by "on", or with null get down at a tile and leave it standing."""
        if step["on"]:
            animal = self.actor(step["on"])
            self.npcs.remove(animal)
            actor.mount, actor.facing = animal, animal.facing
            actor.x, actor.y = animal.x, animal.y
        else:
            animal, actor.mount = actor.mount, None
            animal.x, animal.y, animal.facing, animal.pose = actor.x, actor.y, actor.facing, None
            animal.px, animal.py = actor.x * T, actor.y * T
            self.npcs.append(animal)
            actor.x, actor.y = step["at"]
        actor.px, actor.py = actor.x * T, actor.y * T

    # ------------------------------------------------------------ update
    def update(self, dt):
        self.time += dt
        music.play(self.tune or self.map_tune())
        self.banner = max(0.0, self.banner - dt)
        self.goal_time = max(0.0, self.goal_time - dt)
        self.flash = max(0.0, self.flash - dt)
        self.shake = max(0.0, self.shake - dt)
        if self.pending_warp:
            self.fade = min(1.0, self.fade + dt * 4)
            if self.fade >= 1.0:
                w = self.pending_warp
                self.pending_warp = None
                self.load_map(w["to"], w["dest"], w["facing"])
            return
        self.fade = max(0.0, self.fade - dt * 3)
        self.pace = settings.RUN_SPEED if self.input.held("run") else settings.WALK_SPEED
        if self.map.flying:
            self.pace = settings.GALLOP_SPEED
        self.follow(dt)
        for f in self.puffs:
            f[0] += f[2] * dt
            f[1] += f[3] * dt
            f[3] += 130 * dt
            f[4] -= dt
        self.puffs = [f for f in self.puffs if f[4] > 0]

        if self.entered and not self.script:
            self.entered = False
            self.play(enter=self.map.id)
        if self.trial and any(self.input.pressed(d) for d in DIRECTIONS):
            self.fail_trial()
        if self.act_out(dt):
            return
        self.heard = None
        if self.script and not self.player.moving:
            # "warp" then "card" play back to back in the dark; everything else waits for the fade.
            # Steps that take no time all happen in the same frame.
            while (self.script and (self.fade == 0 or "card" in self.script[0]) and self.app.scenes[-1] is self
                   and not self.act_out(0)):
                self.run_step(self.script.popleft())
            return

        if self.keep_watch():
            return
        p = self.player
        arrived = p.update(dt, self.pace)
        if self.map.rule(p.x, p.y, "slides"):
            p.anim = 0  # his feet are still
        if arrived:
            self.on_step()
            if self.pending_warp or self.app.scenes[-1] is not self:
                return
        if not self.script and self.stalk(dt):  # before he can set off again, or holding a key would run past them
            return

        if p.moving:
            return
        if self.map.rule(p.x, p.y, "slides") and not self.script and p.try_step(p.facing, self.map, self.npcs):
            self.fall_in()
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
                self.fall_in()  # they set off in the same frame he does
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

    def watched(self, guard):
        """The tiles a guard can see: straight ahead, until something stands in the way."""
        dx, dy = STEP[guard.facing]
        tiles = []
        for n in range(1, SIGHT + 1):
            x, y = guard.x + n * dx, guard.y + n * dy
            if self.map.blocked(x, y):
                break
            tiles.append((x, y))
        return tiles

    def guards(self):
        return [n for n in self.npcs if "watch" in n.data] if not self.player.unseen else []

    def keep_watch(self):
        """Guards look about them. Whoever is seen starts the map again. Returns True if that has happened."""
        for guard in self.guards():
            ways = guard.data["watch"]
            guard.facing = ways[int(self.time / LOOK_TIME) % len(ways)]
            if (self.player.x, self.player.y) in self.watched(guard):
                caught = next(c for c in self.map.caught if self.app.state.met(c))
                self.load_map(self.map.id, caught["pos"], caught["facing"])
                self.app.push(Dialogue(self.app, caught["lines"]))
                return True
        return False

    def foe_id(self, npc):
        """What a beaten foe is remembered by. Anyone else has none."""
        return f"{self.map.id} {npc['pos'][0]} {npc['pos'][1]}" if "foes" in npc else None

    def stalk(self, dt):
        """Foes pace the dungeon, and fight whoever comes next to them. Returns True if one does."""
        p = self.player
        for npc in self.npcs:
            if "foes" not in npc.data:
                continue
            npc.update(dt, STALK_SPEED)
            paces = npc.data.get("paces")
            if paces and not npc.moving and npc.pose_time > STALK_TIME:
                npc.pose_time = 0.0
                if npc.try_step(paces[npc.stride % len(paces)], self.map, [p, *self.npcs, *self.followers]):
                    npc.stride += 1
            near = abs(npc.x - p.x) + abs(npc.y - p.y) <= 1
            if npc is self.fled:
                self.fled = npc if near else None
            elif near and not p.moving:
                self.meet(npc)
                return True
        return False

    def meet(self, npc):
        from game.scenes.battle import BattleIntro  # avoid an import cycle
        self.fled = npc  # unless they win, or wake somewhere else
        npc.face((self.player.x, self.player.y))

        def won():
            self.app.state.beaten.append(self.foe_id(npc.data))
            self.npcs.remove(npc)
        self.app.push(BattleIntro(self.app, npc.data["foes"], on_defeat=self.after_defeat, on_win=won))

    def sit_by_fire(self):
        """A fire gives back all HP but only half of the missing MP, and burns once a visit."""
        state, fire = self.app.state, self.map.fire
        if "fire" in state.beaten:
            self.app.push(Dialogue(self.app, fire["spent"]))
            return
        state.beaten.append("fire")
        state.rest(FIRE_SHARE)
        talk = partial(self.play, look=self.map.id, at=fire["pos"])  # the first time, someone has something to say
        self.app.push(Dialogue(self.app, fire["lines"], None, talk))

    def shove(self, plug):
        """Push a boulder: the flows it turns stop if they were running, and start if they weren't."""
        self.app.state.flags ^= set(plug["turns"])
        self.map.change(self.app.state.met)
        self.shake = 0.4
        for f in self.followers:
            if self.map.blocked(f.x, f.y):  # out of the way, quickly
                f.x, f.y, f.px, f.py = self.player.x, self.player.y, self.player.px, self.player.py
                f.moving, f.path = False, []

    def fall(self):
        """Beaten by a dungeon's boss: the scene can be started again, once they have found their way back."""
        self.app.state.flags.discard(self.playing)
        self.script.clear()
        self.after_defeat()

    def after_defeat(self):
        """Wake up somewhere safe, a little poorer. Where depends on the story."""
        state = self.app.state
        state.rest()
        state.italos //= 2
        wake = next(d for d in data.load("defeat") if state.met(d) and d.get("dungeon") == self.map.dungeon)
        self.load_map(wake["map"], wake["pos"], wake["facing"])
        self.app.push(Dialogue(self.app, wake["lines"]))

    def interact(self):
        tx, ty = self.player.facing_tile()
        for npc in self.npcs:
            if (npc.x, npc.y) == (tx, ty):
                npc.facing = {"up": "down", "down": "up", "left": "right", "right": "left"}[self.player.facing]
                n = npc.data
                if "foes" in n:
                    return self.meet(npc)
                if self.play(talk=n["name"]):
                    return
                on_close = self.app.state.rest if n.get("heals") else None
                self.app.push(Dialogue(self.app, n["lines"], n["name"], on_close))
                return
        if self.map.fire and self.map.fire["pos"] == [tx, ty]:
            return self.sit_by_fire()
        if self.play(look=self.map.id, at=[tx, ty]):
            return
        for plug in self.map.plugs:
            if plug["pos"] == [tx, ty]:
                return self.shove(plug)
        warp = self.map.warps.get((tx, ty))
        if warp and self.map.blocked(tx, ty):  # a door: you go in by facing it
            self.take_warp(warp)
            return
        sign = self.map.signs.get((tx, ty))
        if sign:
            self.app.push(Dialogue(self.app, [sign]))

    # -------------------------------------------------------------- draw
    def camera(self):
        cx = self.player.px + T / 2 - settings.VIEW_W / 2
        cy = self.player.py + T / 2 - settings.VIEW_H / 2
        mw, mh = self.map.w * T, self.map.h * T
        cx = max(0, min(cx, mw - settings.VIEW_W)) if mw > settings.VIEW_W else (mw - settings.VIEW_W) / 2
        cy = max(0, min(cy, mh - settings.VIEW_H)) if mh > settings.VIEW_H else (mh - settings.VIEW_H) / 2
        if self.shake:
            cy += 3 * math.sin(self.time * 60)
        return round(cx), round(cy)

    def draw(self, surf):
        cam = self.camera()
        frame = int(self.time * 3) % len(self.map.ground)
        surf.blit(self.map.ground[frame], (-cam[0], -cam[1]))
        for guard in self.guards():  # the light of his lantern
            for x, y in self.watched(guard):
                surf.fill((52, 40, 16), (x * T - cam[0], y * T - cam[1], T, T), special_flags=pygame.BLEND_RGB_ADD)
        # Draw actors top to bottom so lower ones overlap higher ones.
        for actor in sorted(self.followers + self.npcs + [self.player], key=lambda a: a.py):
            actor.draw(surf, cam)
        for x, y, _, _, left in self.puffs:
            size = 1 + int(left * 8)
            surf.fill((214, 222, 238), (round(x - cam[0]), round(y - cam[1]), size, size))
        if self.stone:
            self.stone.draw(surf, cam)
        surf.blit(self.map.front, (-cam[0], -cam[1]))
        if self.tint:
            surf.fill(self.tint, special_flags=pygame.BLEND_RGB_MULT)
        for x, y in self.map.fires:
            glow = firelight(int(self.time * 7) % 3)
            surf.blit(glow, glow.get_rect(center=(x * T + T // 2 - cam[0], y * T + T // 2 - cam[1])),
                      special_flags=pygame.BLEND_RGB_ADD)
        for a in self.npcs:
            if a.look.get("glow"):
                glow = halo(int(self.time * 3) % 3)
                surf.blit(glow, glow.get_rect(center=(a.px + T // 2 - cam[0], a.py - 16 - cam[1])),
                          special_flags=pygame.BLEND_RGB_ADD)
        light = self.map.light
        if light and any(self.app.state.met(when) for when in light.get("when", [light])):
            surf.blit(self.map.light_frames[frame], (-cam[0], -cam[1]), special_flags=pygame.BLEND_RGB_MULT)
        hanging = self.map.white_sword
        if hanging and self.app.state.met(hanging):  # drawn over the dark: it makes its own light
            x, y = hanging["pos"][0] * T + T // 2 - cam[0], hanging["pos"][1] * T + 34 - cam[1]
            glow = swordlight(int(4 + 2 * math.sin(self.time * 1.6)))
            surf.blit(glow, glow.get_rect(center=(x, y)), special_flags=pygame.BLEND_RGB_ADD)
            surf.blit(art.gear_icon(), art.gear_icon().get_rect(center=(x, y)))
        if self.map.weather == "storm":
            veil = whiteout()
            surf.blit(veil, veil.get_rect(center=(self.player.px + 16 - cam[0], self.player.py - cam[1])))
        if self.map.weather:
            self.weather[self.map.weather].draw(surf, cam, self.time)
        if self.flash:
            glare = pygame.Surface(surf.get_size())
            glare.fill((255, 252, 240))
            glare.set_alpha(int(255 * self.flash / FLASH_TIME))
            surf.blit(glare, (0, 0))

        if self.heard:
            who, words = self.heard
            lines = ui.wrap(words, settings.VIEW_W - 120)
            y = settings.VIEW_H - 24 - len(lines) * (ui.LINE_H + 2)
            top = y - ui.LINE_H - 12 if who else y - 8
            shade = pygame.Surface((settings.VIEW_W, settings.VIEW_H - top), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 170))
            surf.blit(shade, (0, top))
            if who:
                ui.text(surf, who, (60, y - ui.LINE_H - 4), settings.COLOR_HILITE)
            ui.mark(surf, words, (settings.VIEW_W - 8, top - 12), align="right")
            for i, line in enumerate(lines):
                ui.text(surf, line, (60, y + i * (ui.LINE_H + 2)))

        if self.banner > 0 and self.map.name:
            w = ui.text_width(self.map.name) + 32
            r = ui.box(surf, (8, 8, w, 34))
            ui.text(surf, self.map.name, (r.x + 16, r.y + 9))

        if self.goal_time > 0 and self.app.state.goal:
            w = ui.text_width(self.app.state.goal) + 32
            r = ui.box(surf, (settings.VIEW_W - w - 8, 8, w, 34))
            ui.text(surf, self.app.state.goal, (r.x + 16, r.y + 9), settings.COLOR_HILITE)
            ui.mark(surf, self.app.state.goal, (r.right - 4, r.bottom + 4), align="right")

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
def halo(flicker):
    """The light an angel stands in, falling over everything near."""
    r = 150 + 4 * flicker
    s = pygame.Surface((2 * r, 2 * r))
    for y in range(2 * r):
        for x in range(2 * r):
            k = int(max(0.0, 1 - math.hypot(x / r - 1, y / r - 1)) * 10 + BAYER[y & 3][x & 3] / 16)
            s.set_at((x, y), (13 * k, 12 * k, 9 * k))
    return s


@cache
def whiteout():
    """What a snowstorm leaves to see: a little ground around the player, and white beyond it."""
    w, h = 2 * settings.VIEW_W, 2 * settings.VIEW_H
    s = pygame.Surface((w // 2, h // 2), pygame.SRCALPHA)  # drawn at half size, so the steps are big and soft
    for y in range(h // 2):
        for x in range(w // 2):
            k = math.hypot((x - w / 4) / 105, (y - h / 4) / 72) * 8 + BAYER[y & 3][x & 3] / 16
            s.set_at((x, y), (206, 214, 228, min(232, 26 * int(k))))
    return pygame.transform.scale(s, (w, h))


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

    def __init__(self, count=90, seed=7, wind=8, fall=1, colors=FLAKES):
        self.wind, self.fall, self.colors = wind, fall, colors
        r = random.Random(seed)
        self.flakes = [(r.random() * settings.VIEW_W, r.random() * settings.VIEW_H, r.choice((0, 0, 1, 1, 2)),
                        r.random() * 6.28) for _ in range(count)]

    def draw(self, surf, cam, t):
        w, h = settings.VIEW_W, settings.VIEW_H
        streak = self.wind // 60  # driven snow blurs
        for x0, y0, depth, phase in self.flakes:
            speed = (14, 26, 44)[depth] * self.fall
            parallax = (0.3, 0.6, 1.0)[depth]
            x = (x0 + math.sin(t * 0.9 + phase) * 6 - cam[0] * parallax + t * self.wind) % w
            y = (y0 + t * speed - cam[1] * parallax) % h
            if depth == 2:
                surf.fill(self.colors[2], (int(x), int(y), 2 + streak, 2))
            elif depth == 1:
                size = (1, 2) if int(t * 4 + phase) % 2 and not streak else (2 + streak, 1)
                surf.fill(self.colors[1], (int(x), int(y), *size))
            else:
                surf.set_at((int(x), int(y)), self.colors[0])


class Rainfall:
    """Slanting streaks, and a ring where some of them land."""

    def __init__(self, count=150, seed=9):
        r = random.Random(seed)
        self.drops = [(r.random() * settings.VIEW_W, r.random() * settings.VIEW_H, r.uniform(0.7, 1.2))
                      for _ in range(count)]

    def draw(self, surf, cam, t):
        w, h = settings.VIEW_W, settings.VIEW_H
        for i, (x0, y0, near) in enumerate(self.drops):
            x = int((x0 - cam[0] * near - t * 90) % w)
            y = int((y0 - cam[1] * near + t * 520 * near) % h)
            pygame.draw.line(surf, (96, 112, 140) if near < 1 else (136, 152, 178), (x, y), (x - 2, y + int(11 * near)))
            if i % 4 == 0 and int(t * 6 + i) % 5 == 0:
                rx, ry = int((x0 * 3 - cam[0]) % w), int((y0 * 3 - cam[1]) % h)
                pygame.draw.ellipse(surf, (110, 126, 152), (rx, ry, 6, 3), 1)
