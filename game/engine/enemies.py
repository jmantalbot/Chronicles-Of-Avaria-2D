"""Battle enemies, about 64 pixels tall, facing right (toward the party).

`enemy(name)` returns the sprite; `name` is the "sprite" field in data/enemies.json.
"""
import pygame

from game.engine.pixel import fill, outline

SIZE = 64


def _pirate(coat, bandana, wide):
    s = pygame.Surface((SIZE, SIZE), pygame.SRCALPHA)
    w = 26 if wide else 20
    x0 = 32 - w // 2
    fill(s, (50, 40, 36), x0 + 3, 44, 7, 16)
    fill(s, (50, 40, 36), x0 + w - 10, 44, 7, 16)
    fill(s, coat, x0, 22, w, 24)
    fill(s, tuple(int(c * 0.6) for c in coat), x0 + w - 5, 22, 5, 24)
    fill(s, (206, 164, 132), 24, 6, 16, 16)
    fill(s, bandana, 22, 4, 20, 6)
    fill(s, (20, 16, 20), 27, 12, 4, 3)
    fill(s, (30, 20, 20), 35, 12, 2, 2)
    for i in range(14):  # cutlass
        fill(s, (220, 222, 232), x0 + w + 2 + i // 2, 34 - i, 2, 2)
    fill(s, (150, 116, 50), x0 + w - 1, 34, 6, 3)
    return outline(s)


def _aicra():
    s = pygame.Surface((SIZE, SIZE), pygame.SRCALPHA)
    pygame.draw.polygon(s, (30, 12, 40), [(30, 4), (50, 60), (10, 60)])
    pygame.draw.polygon(s, (58, 26, 72), [(30, 4), (40, 30), (20, 30)])
    pygame.draw.ellipse(s, (0, 0, 0), (22, 12, 16, 14))
    fill(s, (240, 50, 50), 26, 18, 3, 2)
    fill(s, (240, 50, 50), 32, 18, 3, 2)
    pygame.draw.line(s, (120, 96, 76), (52, 6), (48, 62), 3)
    pygame.draw.arc(s, (220, 222, 232), (26, 2, 30, 20), 0.4, 3.0, 3)
    return outline(s)


MAKERS = {
    "pirate": lambda: _pirate((70, 60, 96), (180, 40, 40), False),
    "brute": lambda: _pirate((116, 64, 44), (40, 40, 44), True),
    "aicra": _aicra,
}


def enemy(name):
    return MAKERS[name]()
