"""Keyboard and controller input mapped to game actions, so scenes never check raw keys.

Controllers go through SDL's game controller layer, which gives every supported
pad the Xbox layout.
"""
import pygame
from pygame._sdl2 import controller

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
PADMAP = {
    "up": (pygame.CONTROLLER_BUTTON_DPAD_UP,),
    "down": (pygame.CONTROLLER_BUTTON_DPAD_DOWN,),
    "left": (pygame.CONTROLLER_BUTTON_DPAD_LEFT,),
    "right": (pygame.CONTROLLER_BUTTON_DPAD_RIGHT,),
    "confirm": (pygame.CONTROLLER_BUTTON_A,),
    "cancel": (pygame.CONTROLLER_BUTTON_B,),
    "menu": (pygame.CONTROLLER_BUTTON_START,),
    "run": (pygame.CONTROLLER_BUTTON_B, pygame.CONTROLLER_BUTTON_X),
}
# How far the stick (0 to 32768) must lean to count, and how far back it must come to stop.
STICK_ON, STICK_OFF = 16000, 11000


class Input:
    def __init__(self):
        self._pressed = set()
        self._buttons = set()
        self._stick = [0, 0]
        self._leaning = None  # the direction the stick is held in
        self.pads = {}  # connected controllers by instance id
        self.using_pad = False  # whether the last input came from a controller, for button hints
        controller.init()

    def handle(self, event):
        if event.type == pygame.KEYDOWN:
            self.using_pad = False
            self._press(KEYMAP, event.key)
        elif event.type == pygame.CONTROLLERBUTTONDOWN:
            self.using_pad = True
            self._buttons.add(event.button)
            self._press(PADMAP, event.button)
        elif event.type == pygame.CONTROLLERBUTTONUP:
            self._buttons.discard(event.button)
        elif event.type == pygame.CONTROLLERAXISMOTION:
            if event.axis in (pygame.CONTROLLER_AXIS_LEFTX, pygame.CONTROLLER_AXIS_LEFTY):
                self._stick[event.axis == pygame.CONTROLLER_AXIS_LEFTY] = event.value
                self._lean()
        elif event.type == pygame.CONTROLLERDEVICEADDED:
            pad = controller.Controller(event.device_index)
            self.pads[pad.as_joystick().get_instance_id()] = pad
            self.using_pad = True
        elif event.type == pygame.CONTROLLERDEVICEREMOVED:
            # Let go of everything, or Jason would keep walking.
            self.pads.pop(event.instance_id, None)
            self._buttons.clear()
            self._stick, self._leaning = [0, 0], None
            self.using_pad = bool(self.pads)

    def _press(self, mapping, code):
        self._pressed.update(action for action, codes in mapping.items() if code in codes)

    def _lean(self):
        x, y = self._stick
        far = max(abs(x), abs(y))
        if far < (STICK_OFF if self._leaning else STICK_ON):
            self._leaning = None
            return
        way = ("right" if x > 0 else "left") if abs(x) > abs(y) else ("down" if y > 0 else "up")
        if way != self._leaning:
            self.using_pad = True
            self._leaning = way
            self._pressed.add(way)

    def end_frame(self):
        self._pressed.clear()

    def pressed(self, action):
        """True only on the frame the key or button went down (menus, confirming)."""
        return action in self._pressed

    def held(self, action):
        """True for as long as the key or button is down (walking, running)."""
        keys = pygame.key.get_pressed()
        return (self._leaning == action or any(b in self._buttons for b in PADMAP[action])
                or any(keys[k] for k in KEYMAP[action]))

    def consume(self):
        """Forget this frame's presses, so one key press can't act twice."""
        self._pressed.clear()
