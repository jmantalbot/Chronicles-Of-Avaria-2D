"""Global constants. Tweak these first when changing the game's look and feel."""
from pathlib import Path

TITLE = "Chronicles of Avaria"

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DATA = ROOT / "data"
SAVES = ROOT / "saves"

# The game draws to a small "virtual" screen and pygame scales it up with
# crisp pixels. 640x360 is 16:9 and scales cleanly to 720p (x2) and 1080p (x3).
VIEW_W, VIEW_H = 640, 360
TILE = 32  # matches the 32x32 tiles drawn in Pixil
FPS = 60
DEV = False  # main.py --dev: the Chapters menu, for starting anywhere in the story

WALK_SPEED = 4.0   # tiles per second
RUN_SPEED = 8.0    # while holding Shift
GALLOP_SPEED = 11.0  # a Cervidæ at full tilt

# Window palette, in the spirit of classic SNES/GBA menus.
COLOR_BOX = (30, 30, 42)
COLOR_BOX_BORDER = (186, 156, 96)
COLOR_TEXT = (246, 236, 212)
COLOR_DIM = (178, 148, 120)
COLOR_HILITE = (240, 200, 104)
COLOR_HP = (138, 168, 66)
COLOR_MP = (92, 156, 214)
COLOR_BAD = (232, 110, 84)
