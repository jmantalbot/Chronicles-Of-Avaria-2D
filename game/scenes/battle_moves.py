"""How blows look: the timing of each kind of move, and the sparks, arcs, dust and light around it.

The battle screen says who acts on whom; a Move then says, moment by moment, where the
actor is, which pose they hold, and when the blow lands. Rules never depend on any of this.
"""
import math
import random

import pygame

# Seconds from the start: when the blow lands, and when the actor is back in place.
TIMING = {"melee": (0.56, 1.12), "bow": (0.72, 1.15), "speak": (0.6, 0.9), "aid": (0.3, 0.6)}
HIT_STOP = 0.08
ARC_COLORS = {"white": ((255, 255, 255), (176, 204, 255)), "black": ((188, 176, 236), (52, 38, 86)),
              "green": ((230, 246, 214), (84, 150, 100)),
              "steel": ((236, 238, 244), (128, 140, 164)), "blood": ((236, 170, 160), (120, 24, 36))}
BURSTS = {"fire": ((255, 220, 140), (240, 140, 60), (160, 48, 32)),
          "water": ((226, 242, 255), (120, 176, 220), (52, 92, 150)),
          "wind": ((240, 250, 244), (178, 214, 200), (110, 150, 144)),
          "earth": ((214, 176, 124), (150, 108, 66), (92, 62, 40)),
          "heal": ((240, 246, 200), (160, 208, 140), (86, 140, 96)),
          "word": ((250, 236, 190), (214, 176, 100), (130, 96, 60))}


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


class Move:
    def __init__(self, kind, actor, home, target, there):
        self.kind, self.actor, self.target = kind, actor, target
        self.home, self.there = home, there  # feet, before and beside the target
        self.t = 0.0
        self.landed = False
        self.impact, self.length = TIMING[kind]

    @property
    def done(self):
        return self.t >= self.length

    def pose(self):
        t = self.t
        if self.kind == "melee":
            if t < 0.10:
                return "ready"
            if t < self.impact - 0.05:
                return "windup"
            if t < self.impact + 0.05:
                return "strike"
            return "follow" if t < self.impact + 0.24 else "idle"
        if self.kind == "bow":
            return "windup" if t < 0.55 else "strike" if t < 0.85 else "idle"
        return "cast" if t < self.impact + 0.15 else "idle"

    def place(self):
        """Where the actor's feet are, and how high off the ground."""
        (x0, y0), (x1, y1) = self.home, self.there
        if self.kind != "melee":
            return x0, y0, 0
        if self.t < self.impact + 0.24:
            f = ease((self.t - 0.08) / 0.30)
        else:
            f = 1 - ease((self.t - self.impact - 0.24) / (self.length - self.impact - 0.26))
        return round(x0 + (x1 - x0) * f), round(y0 + (y1 - y0) * f), round(math.sin(math.pi * f) * 16)


class Effects:
    """Short-lived drawings over the battlefield."""

    def __init__(self):
        self.bits = []   # [x, y, vx, vy, gravity, seconds left, life, colours, size]
        self.arcs = []   # [x, y, facing, seconds, colours, size]
        self.rings = []  # [x, y, seconds, colour]
        self.shots = []  # [start, end, seconds, flight time]
        self.shake = 0.0

    def spray(self, x, y, n, speed, colors, gravity=260, up=60, life=0.45, size=2, spread=6):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            v = random.uniform(0.3, 1) * speed
            span = random.uniform(0.6, 1) * life
            self.bits.append([x + random.uniform(-spread, spread), y + random.uniform(-spread, spread),
                              math.cos(a) * v, math.sin(a) * v - up, gravity, span, span, colors, size])

    def dust(self, x, y, snowy):
        light = (206, 214, 230) if snowy else (112, 104, 104)
        self.spray(x, y, 9, 46, (light, light, (120, 122, 140) if snowy else (70, 64, 70)), 60, 14, 0.5, 3, 14)

    def slash(self, x, y, facing, style):
        colors = ARC_COLORS.get(style, ARC_COLORS["steel"])
        if style == "claws":  # four raking lines
            self.arcs += [[x - facing * 14 * i, y + 5 * i, facing, 0.0, colors, 54] for i in range(4)]
        else:
            self.arcs.append([x, y, facing, 0.0, colors, 62])

    def hit(self, x, y, guarded, hard):
        if guarded:
            self.rings.append([x, y, 0.0, (255, 236, 180)])
            self.spray(x, y, 16, 190, ((255, 250, 220), (250, 196, 96), (150, 84, 44)))
        else:
            self.spray(x, y, 12, 170, ((255, 255, 255), (226, 214, 200), (140, 120, 120)))
            self.spray(x, y, 8, 110, ((150, 36, 40), (112, 24, 32), (70, 16, 26)), 340, 70, 0.6)
        self.shake = 0.34 if hard else 0.12 if guarded else 0.2

    def burst(self, x, y, element):
        colors = BURSTS.get(element, BURSTS["word"])
        if element == "heal":
            self.spray(x, y + 30, 26, 24, colors, -90, 26, 1.0, 2, 26)
        else:
            self.rings.append([x, y, 0.0, colors[0]])
            self.spray(x, y + 16, 46, 100, colors, -170, 40, 0.8, 4, 20)
            self.shake = 0.24

    def gather(self, x, y):
        """Motes drawn in toward a speaker's raised hand."""
        a = random.uniform(0, math.tau)
        self.bits.append([x + math.cos(a) * 44, y + math.sin(a) * 44, -math.cos(a) * 110, -math.sin(a) * 110, 0,
                          0.38, 0.38, BURSTS["word"], 2])

    def update(self, dt):
        self.shake = max(0.0, self.shake - dt)
        for b in self.bits:
            b[0] += b[2] * dt
            b[1] += b[3] * dt
            b[3] += b[4] * dt
            b[5] -= dt
        self.bits = [b for b in self.bits if b[5] > 0]
        for group, slot, life in ((self.arcs, 3, 0.24), (self.rings, 2, 0.3)):
            for e in group:
                e[slot] += dt
            group[:] = [e for e in group if e[slot] < life]
        for s in self.shots:
            s[2] += dt
        self.shots = [s for s in self.shots if s[2] < s[3]]

    def offset(self):
        if not self.shake:
            return 0, 0
        reach = 1 + round(self.shake * 16)
        return random.randint(-reach, reach), random.randint(-reach, reach) // 2

    def draw(self, surf):
        for x, y, facing, t, (bright, dim), r in self.arcs:
            self._arc(surf, x, y, facing, t / 0.24, bright, dim, r)
        for x, y, t, color in self.rings:
            r = 6 + int(t * 170)
            pygame.draw.ellipse(surf, color, (x - r, y - r * 3 // 4, 2 * r, r * 3 // 2), 2 if t < 0.15 else 1)
        for x, y, _, _, _, left, life, colors, size in self.bits:
            age = 1 - left / life
            s = max(1, round(size * (1 - age * 0.6)))
            surf.fill(colors[min(2, int(age * 3))], (int(x), int(y), s, s))
        for (x0, y0), (x1, y1), t, flight in self.shots:
            f = t / flight
            x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f - math.sin(math.pi * f) * 14
            n = math.hypot(x1 - x0, y1 - y0)
            ux, uy = (x1 - x0) / n, (y1 - y0) / n
            pygame.draw.line(surf, (120, 128, 150), (x - ux * 60, y - uy * 60), (x - ux * 26, y - uy * 26), 1)
            pygame.draw.line(surf, (116, 90, 68), (x - ux * 26, y - uy * 26), (x, y), 2)
            pygame.draw.line(surf, (226, 230, 240), (x, y), (x + ux * 6, y + uy * 6), 3)

    @staticmethod
    def _arc(surf, x, y, facing, f, bright, dim, r):
        """A crescent sweeping down across the target, its tail thinning as it goes."""
        head = -110 + 200 * ease(f * 1.8)
        tail = -110 + 200 * ease(f * 1.8 - 0.75)
        if head - tail < 4:
            return
        for color, grow, thick in ((dim, 2, 1.0), (bright, 0, 0.55)):
            outer, inner = [], []
            for i in range(15):
                k = i / 14
                a = math.radians(tail + (head - tail) * k)
                wide = 15 * math.sin(math.pi * (0.12 + 0.8 * k)) * thick * (1 - f * 0.5)
                for points, radius in ((outer, r + grow), (inner, r - wide)):
                    points.append((x + facing * math.cos(a) * radius, y + math.sin(a) * radius * 0.8))
            pygame.draw.polygon(surf, color, outer + inner[::-1])
