"""Keyboard input mapped to game actions, so scenes never check raw keys."""
import pygame

KEYMAP = {
    "up": (pygame.K_UP, pygame.K_w),
    "down": (pygame.K_DOWN, pygame.K_s),
    "left": (pygame.K_LEFT, pygame.K_a),
    "right": (pygame.K_RIGHT, pygame.K_d),
    "confirm": (pygame.K_z, pygame.K_RETURN, pygame.K_SPACE),
    "cancel": (pygame.K_x, pygame.K_BACKSPACE, pygame.K_ESCAPE),
    "menu": (pygame.K_ESCAPE, pygame.K_TAB),
    "run": (pygame.K_LSHIFT, pygame.K_RSHIFT),
}


class Input:
    def __init__(self):
        self._pressed = set()

    def handle(self, event):
        if event.type == pygame.KEYDOWN:
            for action, keys in KEYMAP.items():
                if event.key in keys:
                    self._pressed.add(action)

    def end_frame(self):
        self._pressed.clear()

    def pressed(self, action):
        """True only on the frame the key went down (menus, confirming)."""
        return action in self._pressed

    def held(self, action):
        """True for as long as the key is down (walking, running)."""
        keys = pygame.key.get_pressed()
        return any(keys[k] for k in KEYMAP[action])

    def consume(self):
        """Forget this frame's presses, so one key press can't act twice."""
        self._pressed.clear()
