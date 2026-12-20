"""Battle backdrops: a painted scene behind the fight.

`backdrop(name, w, h)` returns a w x h surface. `name` comes from the map's
"battle_bg" (default "snowfield").
"""
import pygame


def _snowfield(w, h):
    s = pygame.Surface((w, h))
    horizon = int(h * 0.55)
    for y in range(horizon):
        t = y / horizon
        s.fill((int(20 + 40 * t), int(26 + 50 * t), int(60 + 80 * t)), (0, y, w, 1))
    for x, mw in ((0, 160), (130, 220), (360, 200), (500, 180)):
        peak = horizon - 70 - x % 30
        pygame.draw.polygon(s, (64, 78, 112), [(x, horizon), (x + mw // 2, peak), (x + mw, horizon)])
    s.fill((222, 234, 246), (0, horizon, w, h - horizon))
    return s


MAKERS = {"snowfield": _snowfield}


def backdrop(name, w, h):
    return MAKERS.get(name, _snowfield)(w, h)
