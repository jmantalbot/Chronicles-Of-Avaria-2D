"""The main loop and the scene stack.

A Scene is one screen of the game (title, overworld, battle, menu). Scenes are
kept on a stack: a battle is pushed on top of the overworld and popped when it
ends, so the overworld resumes exactly where it was.
"""
import pygame

from game import settings
from game.engine.input import Input


class Scene:
    # If True, the scene below is drawn first (menus and dialogue over the map).
    transparent = False

    def __init__(self, app):
        self.app = app

    @property
    def input(self):
        return self.app.input

    def update(self, dt):
        pass

    def idle(self, dt):
        """Called instead of update when seen beneath another scene: for what moves without playing on."""

    def draw(self, surf):
        pass

    def on_resume(self):
        """Called when the scene above this one is popped."""


class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(settings.TITLE)
        self.screen = pygame.display.set_mode(
            (settings.VIEW_W, settings.VIEW_H), pygame.SCALED | pygame.RESIZABLE
        )
        self.clock = pygame.time.Clock()
        self.input = Input()
        self.scenes = []
        self.state = None  # GameState, created by the title screen
        self.running = True

    # --- scene stack ---
    def push(self, scene):
        self.scenes.append(scene)
        self.input.consume()

    def pop(self):
        self.scenes.pop()
        self.input.consume()
        if self.scenes:
            self.scenes[-1].on_resume()

    def replace_all(self, scene):
        self.scenes = [scene]
        self.input.consume()

    def quit(self):
        self.running = False

    # --- loop ---
    def run(self, first_scene):
        self.push(first_scene)
        while self.running and self.scenes:
            # Cap dt so a stalled frame (dragging the window) can't teleport things.
            dt = min(self.clock.tick(settings.FPS) / 1000.0, 1 / 20)
            self.step(dt)
        pygame.quit()

    def step(self, dt):
        """One frame: read input, update the top scene, draw."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                pygame.display.toggle_fullscreen()
            self.input.handle(event)

        self.scenes[-1].update(dt)
        if not self.scenes:
            return

        self.screen.fill((0, 0, 0))
        first = len(self.scenes) - 1
        while first > 0 and self.scenes[first].transparent:
            first -= 1
        for scene in self.scenes[first:-1]:
            scene.idle(dt)
        for scene in self.scenes[first:]:
            scene.draw(self.screen)
        pygame.display.flip()
        self.input.end_frame()
