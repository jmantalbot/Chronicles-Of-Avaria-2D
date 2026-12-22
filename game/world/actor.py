"""Something that walks on the tile grid: the player or an NPC.

Movement is tile-by-tile, like Pokemon: an actor is always heading from one
tile to the next, and only picks a new direction once it arrives.
"""
import pygame

from game import settings
from game.engine import art, pixel, sprites

T = settings.TILE
STEP = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
WALK_CYCLE = (1, 0, 2, 0)  # step, stand, other step, stand
R = sprites.RUMMAGE
RUMMAGE = (R, R + 1, R, R + 1, R + 1, R, R + 2, R + 2, R + 2)  # the bag, the bag, the coat
_shadow = None


class Actor:
    def __init__(self, x, y, look, facing="down"):
        self.x, self.y = x, y          # tile the actor is on (or arriving at)
        self.px, self.py = x * T, y * T  # pixel position, for smooth movement
        self.look = look
        self.facing = facing
        self.moving = False
        self.anim = 0.0
        self.pose = None     # what a story scene has them doing (see ADR 0002)
        self.pose_time = 0.0
        self.shift = 0       # pixels to one side, to lean on someone
        self.carrying = False  # the white sword, flat across both hands

    def try_step(self, direction, tilemap, others):
        """Start moving one tile. Returns True if the step began."""
        self.facing = direction
        dx, dy = STEP[direction]
        nx, ny = self.x + dx, self.y + dy
        if tilemap.blocked(nx, ny) or any((o.x, o.y) == (nx, ny) for o in others):
            return False
        self.x, self.y = nx, ny
        self.moving = True
        return True

    def update(self, dt, speed):
        """Advance toward the target tile. Returns True on the frame it arrives."""
        if not self.moving:
            return False
        self.anim += dt * speed
        tx, ty = self.x * T, self.y * T
        dist = speed * T * dt
        self.px += max(-dist, min(dist, tx - self.px))
        self.py += max(-dist, min(dist, ty - self.py))
        if (self.px, self.py) == (tx, ty):
            self.moving = False
            return True
        return False

    def facing_tile(self):
        dx, dy = STEP[self.facing]
        return self.x + dx, self.y + dy

    def draw(self, surf, cam):
        global _shadow
        if _shadow is None:
            _shadow = pixel.shadow(22, 7)
        frame = WALK_CYCLE[int(self.anim * 2) % 4] if self.moving else 0
        tick = int(self.pose_time * 6)
        if self.pose == "rummage":
            frame = RUMMAGE[tick % len(RUMMAGE)]
        elif self.pose == "struggle" and not self.moving:
            frame = WALK_CYCLE[tick % 4]
        img = art.person(self.look, self.facing, frame)
        if self.pose == "fallen":
            img = pygame.transform.rotate(img, 90)
        elif self.pose in ("sit", "weep"):  # knees folded under them
            img = img.subsurface((0, 0, img.get_width(), img.get_height() - 9))
        x = round(self.px - cam[0]) + (T - img.get_width()) // 2 + self.shift
        y = round(self.py - cam[1]) + T - img.get_height()
        if self.pose == "strain":  # sags under a weight, and shakes
            x += int(self.pose_time * 16) % 2
            y += 2
        elif self.pose == "struggle":
            x += (0, 1, 0, -1)[tick % 4]
        elif self.pose == "weep":  # shoulders shaking, with a breath between
            y += tick % 2 if tick % 9 < 6 else 0
        if img.get_width() <= 32:
            surf.blit(_shadow, (x + (img.get_width() - 22) // 2, y + img.get_height() - 5))
        sword = art.white_sword(flat=True) if self.carrying else None
        at = sword and (x + (img.get_width() - sword.get_width()) // 2, y + 27)
        if sword and self.facing == "up":
            surf.blit(sword, at)
        surf.blit(img, (x, y))
        if sword and self.facing != "up":
            surf.blit(sword, at)
