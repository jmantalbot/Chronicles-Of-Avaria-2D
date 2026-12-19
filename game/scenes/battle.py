"""The turn-based battle screen.

Each round, everyone acts once in order of speed. On a party member's turn
the player picks Fight / Eldera / Item / Flee, then a target. Results are shown
as a queue of messages; when it empties, the next turn begins.
"""
from collections import deque
import random

import pygame

from game import data, settings
from game.battle import rules
from game.engine import art, ui
from game.engine.app import Scene
from game.state import gain_xp, make_enemy

W, H = settings.VIEW_W, settings.VIEW_H
PANEL_Y = 252
MESSAGE_TIME = 1.2

ENEMY_SLOTS = {
    1: [(160, 160)],
    2: [(120, 125), (190, 190)],
    3: [(100, 110), (200, 150), (110, 200)],
}
PARTY_SLOTS = [(480, 130), (530, 195), (470, 230)]


class BattleIntro(Scene):
    """A quick flash before the battle starts, like stepping into tall grass."""
    transparent = True

    def __init__(self, app, enemy_ids, on_defeat=None):
        super().__init__(app)
        self.enemy_ids, self.on_defeat = enemy_ids, on_defeat
        self.t = 0.0

    def update(self, dt):
        self.t += dt
        if self.t >= 0.7:
            self.app.pop()
            self.app.push(Battle(self.app, self.enemy_ids, self.on_defeat))

    def draw(self, surf):
        if int(self.t * 10) % 2 == 0:
            surf.fill((255, 255, 255), special_flags=pygame.BLEND_RGB_ADD)
        bars = int(self.t / 0.7 * (H // 2))
        surf.fill((0, 0, 0), (0, 0, W, bars))
        surf.fill((0, 0, 0), (0, H - bars, W, bars))


class Battle(Scene):
    def __init__(self, app, enemy_ids, on_defeat=None):
        super().__init__(app)
        self.state = app.state
        self.party = self.state.party
        self.enemies = [make_enemy(e) for e in enemy_ids]
        self._name_duplicates()
        self.on_defeat = on_defeat

        self.messages = deque()
        self.msg_time = 0.0
        self.popups = []     # [combatant, text, kind, seconds_left]
        self.flash = {}      # combatant -> seconds of hit-blink left
        self.queue = []
        self.actor = None
        self.mode = "messages"
        self.after_messages = self.next_turn
        self.menu = None
        self.pending = None  # what the player chose, waiting on a target

        names = " and ".join(e.name for e in self.enemies)
        self.say([(f"{names} {'appears' if len(self.enemies) == 1 else 'appear'}!", [])])

    def _name_duplicates(self):
        counts = {}
        for e in self.enemies:
            counts[e.name] = counts.get(e.name, 0) + 1
        seen = {}
        for e in self.enemies:
            if counts[e.name] > 1:
                seen[e.name] = seen.get(e.name, 0) + 1
                e.name = f"{e.name} {'ABC'[seen[e.name] - 1]}"

    # ------------------------------------------------------- turn flow
    def say(self, results):
        for msg, popups in results:
            self.messages.append((msg, popups))
        self.mode = "messages"
        self._show_next_message()

    def _show_next_message(self):
        if not self.messages:
            return
        msg, popups = self.messages[0]
        self.msg_time = MESSAGE_TIME
        for who, txt, kind in popups:
            self.popups.append([who, txt, kind, 1.0])
            if kind == "damage":
                self.flash[who] = 0.4

    def next_turn(self):
        if not any(e.alive for e in self.enemies):
            return self.victory()
        if not any(m.alive for m in self.party):
            return self.defeat()
        while True:
            if not self.queue:
                everyone = [c for c in self.party + self.enemies if c.alive]
                self.queue = sorted(everyone, key=lambda c: c.spd + random.random(), reverse=True)
            self.actor = self.queue.pop(0)
            if self.actor.alive:
                break
        if self.actor.is_enemy:
            self.after_messages = self.next_turn
            self.say(rules.enemy_turn(self.actor, self.party))
        else:
            self.open_commands()

    def open_commands(self):
        has_items = bool(self.state.items)
        self.menu = ui.Menu(["Fight", "Eldera", "Item", "Flee"],
                            [True, bool(self.actor.spells), has_items, True])
        self.mode = "command"

    def act(self, results):
        self.after_messages = self.next_turn
        self.say(results)

    def victory(self):
        xp = sum(e.xp_reward for e in self.enemies)
        italos = sum(e.italos_reward for e in self.enemies)
        self.state.italos += italos
        results = [("Victory!", []), (f"Gained {xp} XP and {italos} Italos.", [])]
        for m in self.party:
            if m.alive:
                results += [(msg, []) for msg in gain_xp(m, xp)]
        self.after_messages = self.end
        self.say(results)

    def defeat(self):
        self.after_messages = self.end_defeat
        self.say([("The party has fallen...", [])])

    def end(self):
        self.app.pop()

    def end_defeat(self):
        self.app.pop()
        if self.on_defeat:
            self.on_defeat()

    # ---------------------------------------------------------- update
    def update(self, dt):
        for p in self.popups:
            p[3] -= dt
        self.popups = [p for p in self.popups if p[3] > 0]
        for who in list(self.flash):
            self.flash[who] -= dt
            if self.flash[who] <= 0:
                del self.flash[who]

        handler = getattr(self, f"update_{self.mode}")
        handler(dt)

    def update_messages(self, dt):
        if not self.messages:
            self.after_messages()
            return
        self.msg_time -= dt
        if self.msg_time <= 0 or self.input.pressed("confirm"):
            self.messages.popleft()
            self._show_next_message()

    def update_command(self, dt):
        choice = self.menu.update(self.input)
        if choice is None or choice == -1:
            return
        if choice == 0:
            self.choose_target("enemy", ("fight", None))
        elif choice == 1:
            spells = [data.eldera()[s] for s in self.actor.spells]
            labels = [f"{s['name']} ({s['meaning']})  {s['cost']} VG" for s in spells]
            self.sub = ("eldera", self.actor.spells, ui.Menu(labels))
            self.mode = "submenu"
        elif choice == 2:
            ids = list(self.state.items)
            labels = [f"{data.items()[i]['name']}  x{self.state.items[i]}" for i in ids]
            self.sub = ("item", ids, ui.Menu(labels))
            self.mode = "submenu"
        elif choice == 3:
            if random.random() < rules.FLEE_CHANCE:
                self.after_messages = self.end
                self.say([("You got away safely!", [])])
            else:
                self.act([("Couldn't get away!", [])])

    def update_submenu(self, dt):
        kind, ids, menu = self.sub
        choice = menu.update(self.input)
        if choice is None:
            return
        if choice == -1:
            self.mode = "command"
            return
        chosen = ids[choice]
        if kind == "eldera":
            target = data.eldera()[chosen]["target"]
            if target == "all_enemies":
                self.act(rules.speak(self.actor, chosen, [e for e in self.enemies if e.alive]))
            else:
                self.choose_target(target, ("eldera", chosen))
        else:
            self.choose_target("ally", ("item", chosen))

    def choose_target(self, side, pending):
        self.pending = pending
        pool = self.enemies if side == "enemy" else self.party
        self.targets = [c for c in pool if c.alive]  # nothing here revives (yet)
        self.target_index = 0
        self.mode = "target"

    def update_target(self, dt):
        inp = self.input
        if inp.pressed("up") or inp.pressed("left"):
            self.target_index = (self.target_index - 1) % len(self.targets)
        if inp.pressed("down") or inp.pressed("right"):
            self.target_index = (self.target_index + 1) % len(self.targets)
        if inp.pressed("cancel"):
            self.mode = "command" if self.pending[0] == "fight" else "submenu"
            return
        if not inp.pressed("confirm"):
            return
        target = self.targets[self.target_index]
        kind, what = self.pending
        if kind == "fight":
            self.act(rules.attack(self.actor, target))
        elif kind == "eldera":
            self.act(rules.speak(self.actor, what, [target]))
        else:
            self.act(rules.use_item(self.actor, what, target, self.state.items))

    # ------------------------------------------------------------ draw
    def position(self, c):
        if c.is_enemy:
            return ENEMY_SLOTS[len(self.enemies)][self.enemies.index(c)]
        return PARTY_SLOTS[self.party.index(c)]

    def draw(self, surf):
        self.draw_background(surf)
        for e in self.enemies:
            if e.alive or e in self.flash:
                self.draw_combatant(surf, e, art.enemy(e.sprite, 64))
        for m in self.party:
            img = art.person(m.look, "left", 0, scale=2)
            if not m.alive:
                img = pygame.transform.rotate(img, 90)
            self.draw_combatant(surf, m, img)

        if self.mode == "target":
            x, y = self.position(self.targets[self.target_index])
            ui.cursor(surf, x - 44, y - 6)

        for who, txt, kind, left in self.popups:
            x, y = self.position(who)
            color = settings.COLOR_HP if kind == "heal" else settings.COLOR_TEXT
            ui.text(surf, txt, (x, y - 50 - (1 - left) * 16), color, size=20, align="center")

        self.draw_panel(surf)

    def draw_background(self, surf):
        for y in range(0, 150):
            c = 30 + y // 3
            surf.fill((c // 2, c // 2 + 10, c + 40), (0, y, W, 1))
        surf.fill((224, 238, 246), (0, 150, W, PANEL_Y - 150))
        for x, w in ((0, 140), (120, 200), (380, 160), (500, 160)):
            peak_x, peak_y = x + w // 2, 70 + x % 40
            pygame.draw.polygon(surf, (60, 74, 100), [(x, 150), (peak_x, peak_y), (x + w, 150)])
            snowcap = [(peak_x - 14, peak_y + 22), (peak_x, peak_y), (peak_x + 14, peak_y + 22)]
            pygame.draw.polygon(surf, (240, 246, 255), snowcap)

    def draw_combatant(self, surf, c, img):
        x, y = self.position(c)
        if c is self.actor and self.mode != "messages" or (c is self.actor and c.is_enemy):
            x += 12 if c.is_enemy else -12  # the one acting steps forward
        if c in self.flash and int(self.flash[c] * 20) % 2 == 0:
            return
        pygame.draw.ellipse(surf, (190, 206, 218), (x - 24, y + 22, 48, 12))
        surf.blit(img, img.get_rect(midbottom=(x, y + 30)))

    def draw_panel(self, surf):
        left = ui.box(surf, (8, PANEL_Y, 250, H - PANEL_Y - 8))
        right = ui.box(surf, (264, PANEL_Y, W - 272, H - PANEL_Y - 8))

        # left box: messages, commands or the sub-menu
        if self.mode == "messages" and self.messages:
            for i, line in enumerate(ui.wrap(self.messages[0][0], left.width - 24)):
                ui.text(surf, line, (left.x + 12, left.y + 12 + i * 18))
        elif self.mode in ("command", "target", "submenu"):
            if self.mode == "submenu":
                self.sub[2].draw(surf, left.x + 10, left.y + 10, size=14, line_h=18)
            elif self.mode == "target":
                ui.text(surf, "Choose a target.", (left.x + 12, left.y + 12), settings.COLOR_DIM)
                ui.text(surf, self.targets[self.target_index].name, (left.x + 12, left.y + 34))
            else:
                ui.text(surf, f"{self.actor.name}?", (left.x + 12, left.y + 8), settings.COLOR_HILITE)
                self.menu.draw(surf, left.x + 10, left.y + 28, line_h=17)

        # right box: party status
        for i, m in enumerate(self.party):
            y = right.y + 12 + i * 40
            if m is self.actor:
                color = settings.COLOR_HILITE
            else:
                color = settings.COLOR_TEXT if m.alive else settings.COLOR_BAD
            ui.text(surf, m.name, (right.x + 12, y), color)
            ui.text(surf, f"HP {m.hp}/{m.max_hp}", (right.x + 100, y), size=14)
            ui.bar(surf, (right.x + 100, y + 16, 110, 6), m.hp / m.max_hp, settings.COLOR_HP)
            if m.max_vg:
                ui.text(surf, f"VG {m.vg}/{m.max_vg}", (right.x + 230, y), size=14)
                ui.bar(surf, (right.x + 230, y + 16, 90, 6), m.vg / m.max_vg, settings.COLOR_VG)
