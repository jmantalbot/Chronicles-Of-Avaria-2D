"""The title screen."""
import math

from game import settings
from game.engine import art, ui
from game.engine.app import Scene
from game.scenes.overworld import Snowfall
from game.state import GameState


class Title(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.menu = ui.Menu(["New Game", "Quit"])
        self.t = 0.0
        self.snow = Snowfall(120, seed=3)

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
        surf.blit(art.backdrop("title", w, h), (0, 0))
        self.snow.draw(surf, (0, 0), self.t)
        bob = round(math.sin(self.t * 1.5) * 2)
        ui.text(surf, "Chronicles of Avaria", (w // 2, 64 + bob), (255, 222, 120), scale=4, align="center",
                outline=(40, 22, 30))
        ui.text(surf, "The Mark of the Phoenix", (w // 2, 128), (236, 240, 255), scale=2, align="center",
                outline=(24, 26, 60))
        ui.box(surf, (w // 2 - 80, 196, 160, 64))
        self.menu.draw(surf, w // 2 - 62, 210)
        ui.text(surf, "Z confirm   X back   Esc menu   F11 fullscreen", (w // 2, h - 22), (220, 228, 250),
                align="center", outline=(24, 26, 60))
