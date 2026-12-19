"""Something that walks on the tile grid: the player or an NPC.

Movement is tile-by-tile, like Pokemon: an actor is always heading from one
tile to the next, and only picks a new direction once it arrives.
"""
from game import settings
from game.engine import art

T = settings.TILE
STEP = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}


class Actor:
    def __init__(self, x, y, look, facing="down"):
        self.x, self.y = x, y          # tile the actor is on (or arriving at)
        self.px, self.py = x * T, y * T  # pixel position, for smooth movement
        self.look = look
        self.facing = facing
        self.moving = False
        self.anim = 0.0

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
        frame = int(self.anim * 2) % 2 if self.moving else 0
        surf.blit(art.person(self.look, self.facing, frame), (round(self.px - cam[0]), round(self.py - cam[1])))
