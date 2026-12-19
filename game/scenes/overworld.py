"""Walking around a map: movement, talking, signs, warps and random battles."""
import pygame

from game import settings
from game.engine import ui
from game.engine.app import Scene
from game.scenes.dialogue import Dialogue
from game.scenes.pause import PauseMenu
from game.world.actor import Actor
from game.world.tilemap import TileMap

T = settings.TILE
DIRECTIONS = ("up", "down", "left", "right")


class Overworld(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.fade = 1.0          # 1 = black; fades in on map load
        self.pending_warp = None
        self.load_map(app.state.map_id, app.state.pos, app.state.facing)

    def load_map(self, map_id, pos, facing):
        state = self.app.state
        state.map_id, state.pos, state.facing = map_id, tuple(pos), facing
        self.map = TileMap(map_id)
        self.player = Actor(*pos, state.party[0].look, facing)
        self.npcs = []
        for n in self.map.npcs:
            npc = Actor(*n["pos"], n["look"], n.get("facing", "down"))
            npc.data = n
            self.npcs.append(npc)
        self.banner = 2.0  # seconds to show the map name
        self.fade = 1.0

    # ------------------------------------------------------------ update
    def update(self, dt):
        self.banner = max(0.0, self.banner - dt)
        if self.pending_warp:
            self.fade = min(1.0, self.fade + dt * 4)
            if self.fade >= 1.0:
                w = self.pending_warp
                self.pending_warp = None
                self.load_map(w["to"], w["dest"], w["facing"])
            return
        self.fade = max(0.0, self.fade - dt * 3)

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
            self.pending_warp = warp
            return
        enemies = self.map.roll_encounter(p.x, p.y)
        if enemies:
            from game.scenes.battle import BattleIntro  # avoid an import cycle
            self.app.push(BattleIntro(self.app, enemies, on_defeat=self.after_defeat))

    def after_defeat(self):
        """Wake up at home, with Sierra, a little poorer."""
        state = self.app.state
        for m in state.party:
            m.restore_all()
        state.italos //= 2
        self.load_map("sealenski", (5, 7), "left")
        self.app.push(Dialogue(self.app, ["You wake by the fire at home. Sierra has been watching over you.",
                                          "(Half of your Italos were lost.)"], None))

    def interact(self):
        tx, ty = self.player.facing_tile()
        for npc in self.npcs:
            if (npc.x, npc.y) == (tx, ty):
                npc.facing = {"up": "down", "down": "up", "left": "right", "right": "left"}[self.player.facing]
                n = npc.data
                on_close = self.rest if n.get("heals") else None
                self.app.push(Dialogue(self.app, n["lines"], n["name"], on_close))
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
        surf.blit(self.map.image, (-cam[0], -cam[1]))
        # Draw actors top to bottom so lower ones overlap higher ones.
        for actor in sorted(self.npcs + [self.player], key=lambda a: a.py):
            actor.draw(surf, cam)

        if self.banner > 0:
            r = ui.box(surf, (8, 8, ui.font().size(self.map.name)[0] + 28, 30))
            ui.text(surf, self.map.name, (r.x + 14, r.y + 7))

        if self.fade > 0:
            veil = pygame.Surface(surf.get_size())
            veil.set_alpha(int(255 * self.fade))
            surf.blit(veil, (0, 0))
