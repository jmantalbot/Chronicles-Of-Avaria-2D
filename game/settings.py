"""Global constants. Tweak these first when changing the game's look and feel."""
from pathlib import Path

TITLE = "Chronicles of Avaria"

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DATA = ROOT / "data"

# The game draws to a small "virtual" screen and pygame scales it up with
# crisp pixels. 640x360 is 16:9 and scales cleanly to 720p (x2) and 1080p (x3).
VIEW_W, VIEW_H = 640, 360
TILE = 32  # matches the 32x32 tiles drawn in Pixil
FPS = 60

WALK_SPEED = 4.0   # tiles per second
RUN_SPEED = 8.0    # while holding Shift

# Window palette, in the spirit of classic SNES/GBA menus.
COLOR_BOX = (24, 32, 72)
COLOR_BOX_BORDER = (220, 220, 235)
COLOR_TEXT = (248, 248, 248)
COLOR_DIM = (150, 156, 190)
COLOR_HILITE = (255, 220, 96)
COLOR_HP = (90, 200, 110)
COLOR_VG = (90, 160, 240)
COLOR_BAD = (230, 80, 80)
