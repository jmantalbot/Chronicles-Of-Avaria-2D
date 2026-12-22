"""The title screen."""
import math

from game import save, settings
from game.engine import art, music, ui
from game.engine.app import Scene
from game.scenes.chapters import Chapters
from game.scenes.overworld import Overworld, Snowfall
from game.scenes.slots import Slots
from game.state import GameState


class Title(Scene):
    def __init__(self, app):
        super().__init__(app)
        saved = any(save.path(slot).exists() for slot in range(save.SLOTS))
        self.menu = ui.Menu(["Continue"] * saved + ["New Game"] + ["Chapters"] * settings.DEV + ["Quit"])
        self.t = 0.0
        self.snow = Snowfall(120, seed=3)

    def update(self, dt):
        self.t += dt
        music.play("title")
        choice = self.menu.chosen(self.input)
        if choice == "Continue":
            self.app.push(Slots(self.app))
        elif choice == "Chapters":
            self.app.push(Chapters(self.app))
        elif choice == "New Game":
            self.app.state = GameState.new_game()
            self.app.replace_all(Overworld(self.app))
        elif choice == "Quit":
            self.app.quit()

    def draw(self, surf):
        w, h = settings.VIEW_W, settings.VIEW_H
        surf.blit(art.backdrop("title", w, h), (0, 0))
        self.snow.draw(surf, (0, 0), self.t)
        bob = round(math.sin(self.t * 1.5) * 2)
        ui.text(surf, "Chronicles of Avaria", (w // 2, 64 + bob), (214, 172, 92), scale=4, align="center",
                outline=(40, 22, 30))
        ui.text(surf, "The Mark of the Phoenix", (w // 2, 128), (200, 194, 182), scale=2, align="center",
                outline=(24, 26, 60))
        ui.box(surf, (w // 2 - 80, 196, 160, 24 + ui.LINE_H * len(self.menu.options)))
        self.menu.draw(surf, w // 2 - 62, 210)
        hint = ("A confirm   B back / run   Start menu" if self.input.using_pad
                else "Z confirm   X back   Esc menu   F11 fullscreen")
        ui.text(surf, hint, (w // 2, h - 22), (140, 136, 140), align="center", outline=(24, 26, 60))
