"""The turn-based battle screen.

Each round, everyone acts once in order of speed. On a party member's turn
the player picks Fight / Eldera / Item / Flee, then a target. Results are shown
as a queue of messages; when it empties, the next turn begins.
"""
from collections import deque
import math
import random

import pygame

from game import data, settings
from game.battle import rules
from game.engine import art, pixel, ui
from game.engine.app import Scene
from game.state import gain_xp, make_enemy

W, H = settings.VIEW_W, settings.VIEW_H
PANEL_Y = 252
MESSAGE_TIME = 1.2
DIE_TIME = 0.6

ENEMY_SLOTS = {  # feet positions
    1: [(170, 196)],
    2: [(130, 170), (220, 214)],
    3: [(110, 160), (220, 190), (120, 232)],
}
PARTY_SLOTS = [(500, 176), (540, 222), (470, 236)]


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
        self.flash = {}      # combatant -> seconds of hit-flash left
        self.dying = {}      # enemy -> seconds of fade-out left
        self.gone = set()    # enemies that have faded away
        self.t = 0.0
        self.backdrop = data.map_data(app.state.map_id).get("battle_bg", "snowfield")
        self.shadow = pixel.shadow(56, 12, alpha=110)
        self.shadow_small = pixel.shadow(28, 8, alpha=110)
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
                self.flash[who] = 0.18
                if who.is_enemy and not who.alive:
                    self.dying[who] = DIE_TIME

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
        self.t += dt
        for e in list(self.dying):
            if e not in self.flash:
                self.dying[e] -= dt
                if self.dying[e] <= 0:
                    del self.dying[e]
                    self.gone.add(e)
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
        """Where a combatant's feet are."""
        if c.is_enemy:
            return ENEMY_SLOTS[len(self.enemies)][self.enemies.index(c)]
        return PARTY_SLOTS[self.party.index(c)]

    def draw(self, surf):
        surf.blit(art.backdrop(self.backdrop, W, PANEL_Y), (0, 0))
        for e in self.enemies:
            self.draw_enemy(surf, e)
        for m in self.party:
            self.draw_member(surf, m)

        if self.mode == "target":
            target = self.targets[self.target_index]
            x, y = self.position(target)
            h = art.enemy(target.sprite).get_height() if target.is_enemy else 48
            ui.cursor(surf, x - 30 if target.is_enemy else x - 30, y - h // 2 - 6)

        for who, txt, kind, left in self.popups:
            x, y = self.position(who)
            age = 1 - left
            hop = int(abs(math.sin(min(age, 0.5) * 2 * math.pi)) * 10 * max(0, 1 - age * 2))
            color = (120, 250, 140) if kind == "heal" else (255, 255, 255)
            ui.text(surf, txt, (x, y - 64 - hop), color, scale=2, align="center", outline=(24, 18, 34))

        self.draw_panel(surf)

    def draw_enemy(self, surf, e):
        img = art.enemy(e.sprite)
        x, y = self.position(e)
        if e is self.actor and self.mode == "messages":
            x += 10  # lunges toward the party
        if e in self.gone:
            return
        if e in self.dying:  # fades out in red, as defeated monsters do
            img = img.copy()
            img.fill((255, 110, 130, int(255 * self.dying[e] / DIE_TIME)), special_flags=pygame.BLEND_RGBA_MULT)
        surf.blit(self.shadow, (x - self.shadow.get_width() // 2, y - 6))
        bob = 0 if not e.alive else int(math.sin(self.t * 3 + self.enemies.index(e)) * 1.2)
        rect = img.get_rect(midbottom=(x, y + bob))
        surf.blit(img, rect)
        if e in self.flash:
            surf.blit(pixel.silhouette(img, (255, 255, 255, 220)), rect)

    def draw_member(self, surf, m):
        x, y = self.position(m)
        if m is self.actor and self.mode != "messages":
            x -= 14  # steps forward to act
        if m.alive:
            frame = 1 if m is self.actor and int(self.t * 4) % 2 else 0
            img = art.person(m.look, "left", frame)
        else:
            img = pygame.transform.rotate(art.person(m.look, "left", 0), -90)
            img = img.copy()
            img.fill((170, 160, 200, 255), special_flags=pygame.BLEND_RGBA_MULT)
        surf.blit(self.shadow_small, (x - self.shadow_small.get_width() // 2, y - 5))
        rect = img.get_rect(midbottom=(x, y))
        if m in self.flash and int(self.flash[m] * 30) % 2:
            rect.x += 2
        surf.blit(img, rect)

    def draw_panel(self, surf):
        # Top: the current message, one window across the screen.
        if self.mode == "messages" and self.messages:
            lines = ui.wrap(self.messages[0][0], W - 52)
            r = ui.box(surf, (10, 8, W - 20, 22 + 20 * len(lines)))
            for i, line in enumerate(lines):
                ui.text(surf, line, (r.x + 18, r.y + 11 + i * 20))

        left = ui.box(surf, (8, PANEL_Y, 212, H - PANEL_Y - 8))
        right = ui.box(surf, (224, PANEL_Y, W - 232, H - PANEL_Y - 8))

        # Left: the enemies' names, as in the old Final Fantasy games.
        names = []
        for e in self.enemies:
            if e.alive:
                names.append(e.name)
        for i, n in enumerate(names[:4]):
            ui.text(surf, n, (left.x + 16, left.y + 14 + i * 22))

        # Right: party status.
        for i, m in enumerate(self.party):
            y = right.y + 14 + i * 34
            if m is self.actor and not m.is_enemy:
                color = settings.COLOR_HILITE
            else:
                color = settings.COLOR_TEXT if m.alive else settings.COLOR_BAD
            ui.text(surf, m.name, (right.x + 16, y), color)
            ui.text(surf, f"{m.hp}", (right.x + 168, y), align="right")
            ui.text(surf, f"/{m.max_hp}", (right.x + 170, y), settings.COLOR_DIM)
            ui.bar(surf, (right.x + 108, y + 20, 110, 6), m.hp / m.max_hp, settings.COLOR_HP)
            if m.max_vg:
                ui.text(surf, "VG", (right.x + 238, y), settings.COLOR_DIM)
                ui.text(surf, f"{m.vg}", (right.x + 310, y), align="right")
                ui.bar(surf, (right.x + 238, y + 20, 80, 6), m.vg / m.max_vg, settings.COLOR_VG)

        # Commands pop up over the enemy list.
        if self.mode in ("command", "submenu", "target"):
            cmd = ui.box(surf, (16, PANEL_Y - 34, 148, 120))
            ui.text(surf, self.actor.name, (cmd.x + 14, cmd.y + 10), settings.COLOR_HILITE)
            self.menu.draw(surf, cmd.x + 10, cmd.y + 32)
        if self.mode == "submenu":
            kind, ids, menu = self.sub
            width = max([ui.text_width(o) for o in menu.options] + [120]) + 48
            sub = ui.box(surf, (172, PANEL_Y - 34, width, 24 + 20 * max(1, len(menu.options))))
            menu.draw(surf, sub.x + 10, sub.y + 12)
        if self.mode == "target":
            name = self.targets[self.target_index].name
            tb = ui.box(surf, (172, PANEL_Y - 34, ui.text_width(name) + 36, 36))
            ui.text(surf, name, (tb.x + 18, tb.y + 10))
