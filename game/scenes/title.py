"""The title screen."""
import math

import pygame

from game import settings
from game.engine import art, ui
from game.engine.app import Scene
from game.state import GameState


class Title(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.menu = ui.Menu(["New Game", "Quit"])
        self.t = 0.0

    def update(self, dt):
        self.t += dt
        choice = self.menu.update(self.input)
        if choice == 0:
            from game.scenes.overworld import Overworld
            self.app.state = GameState.new_game()
            self.app.replace_all(Overworld(self.app))
        elif choice == 1:
            self.app.quit()

    def draw(self, surf):
        w, h = settings.VIEW_W, settings.VIEW_H
        snow = art.tile("snow")
        for y in range(0, h, settings.TILE):
            for x in range(0, w, settings.TILE):
                surf.blit(snow, (x, y))
        veil = pygame.Surface((w, h), pygame.SRCALPHA)
        veil.fill((10, 20, 50, 150))
        surf.blit(veil, (0, 0))

        bob = math.sin(self.t * 2) * 3
        ui.text(surf, "Chronicles of Avaria", (w // 2, 80 + bob), settings.COLOR_HILITE, size=44, align="center")
        ui.text(surf, "Volume I: The Mark of the Phoenix", (w // 2, 128), size=18, align="center")
        ui.box(surf, (w // 2 - 70, 200, 140, 56))
        self.menu.draw(surf, w // 2 - 56, 210)
        ui.text(surf, "Arrows/WASD move   Z/Enter confirm   X back   Esc menu   F11 fullscreen",
                (w // 2, h - 24), settings.COLOR_DIM, size=14, align="center")
