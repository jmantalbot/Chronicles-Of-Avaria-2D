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
TEXT_Y = 272         # top of the text box along the bottom of the screen
MESSAGE_TIME = 1.2
DIE_TIME = 0.6

# Staged like a handheld RPG: the enemies face us on a platform in the middle
# distance, the party stands on a platform in the foreground, seen from behind,
# cut off by the text box. Positions are feet.
ENEMY_PAD = (176, 212, 300, 44)   # centre x, centre y, width, height
PARTY_PAD = (478, 280, 390, 60)
ENEMY_SLOTS = {
    1: [(176, 212)],
    2: [(116, 204), (240, 218)],
    3: [(86, 200), (266, 202), (176, 222)],
}
PARTY_SLOTS = {
    1: [(478, 288)],
    2: [(396, 288), (508, 284)],
    3: [(380, 290), (480, 282), (582, 290)],
    4: [(372, 270), (486, 264), (430, 302), (560, 298)],  # two rows: back pair, front pair
}


def _pad(w, h, snowy):
    """A snowy platform: a lit oval with a shaded rim, like a battle stage. Elsewhere, only shade."""
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    if not snowy:
        pygame.draw.ellipse(s, (8, 6, 14, 90), (0, 0, w, h))
        pygame.draw.ellipse(s, (8, 6, 14, 130), (w // 8, h // 8, w * 3 // 4, h * 3 // 4))
        return s
    pygame.draw.ellipse(s, (44, 46, 64, 150), (0, 0, w, h))
    pygame.draw.ellipse(s, (96, 102, 124, 190), (4, 2, w - 8, h - 8))
    pygame.draw.ellipse(s, (122, 128, 150, 200), (w // 6, 4, w * 2 // 3, h - 16))
    return s


class BattleIntro(Scene):
    """A quick flash before the battle starts, like stepping into tall grass."""
    transparent = True

    def __init__(self, app, enemy_ids, on_defeat=None, step=None):
        super().__init__(app)
        self.enemy_ids, self.on_defeat, self.step = enemy_ids, on_defeat, step
        self.t = 0.0

    def update(self, dt):
        self.t += dt
        if self.t >= 0.7:
            self.app.pop()
            self.app.push(Battle(self.app, self.enemy_ids, self.on_defeat, self.step))

    def draw(self, surf):
        if int(self.t * 10) % 2 == 0:
            surf.fill((255, 255, 255), special_flags=pygame.BLEND_RGB_ADD)
        bars = int(self.t / 0.7 * (H // 2))
        surf.fill((0, 0, 0), (0, 0, W, bars))
        surf.fill((0, 0, 0), (0, H - bars, W, bars))


class Battle(Scene):
    """A battle. Story battles pass their `step` (see docs/decisions/0002-story-scenes-as-data.md):

    - "losing_battle" only ends in defeat: whenever the enemies fall, the "then" group arrives.
    - "sparring" teaches: each lesson allows one command, and the bout ends after the last.
    """

    def __init__(self, app, enemy_ids, on_defeat=None, step=None):
        super().__init__(app)
        self.state = app.state
        step = step or {}
        self.losing = step if "losing_battle" in step else None
        self.sparring = step if "sparring" in step else None
        self.lessons = list(step.get("lessons", []))
        self.taught = False  # the current lesson has been explained
        self.wait = False    # messages wait for a button press
        self.bag = dict(self.state.items)  # given back after a battle that couldn't be won
        self.party = self.state.party[:rules.BATTLE_PARTY_SIZE]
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
        self.backdrop = step.get("backdrop") or data.map_data(app.state.map_id).get("battle_bg", "snowfield")
        self.shadow = pixel.shadow(56, 12, alpha=110)
        snowy = self.backdrop == "snowfield"
        self.pads = [(_pad(w, h, snowy), (x - w // 2, y - h // 2)) for x, y, w, h in (ENEMY_PAD, PARTY_PAD)]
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
    def say(self, results, wait=False):
        self.wait = wait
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
            return self.reinforce() if self.losing else self.victory()
        joined = self.fill_fallen_places()
        if joined:
            return self.say(joined)
        if not any(m.alive for m in self.party):
            return self.defeat()
        while True:
            if not self.queue:
                everyone = [c for c in self.party + self.enemies if c.alive]
                self.queue = sorted(everyone, key=lambda c: c.spd + random.random(), reverse=True)
            self.actor = self.queue.pop(0)
            if self.actor.alive and (self.actor.is_enemy or self.actor in self.party):
                break
        self.actor.guarding = False
        if self.actor.is_enemy:
            self.after_messages = self.next_turn
            self.say(rules.enemy_turn(self.actor, self.party))
        else:
            self.open_commands()

    def reserve(self):
        return [m for m in self.state.party if m not in self.party and m.alive]

    def swap_in(self, out, into):
        self.state.swap(out, into)
        self.party = self.state.party[:rules.BATTLE_PARTY_SIZE]

    def fill_fallen_places(self):
        """A fallen fighter's place goes to the first member still standing in reserve."""
        joined = []
        for m in list(self.party):
            reserve = self.reserve()
            if not m.alive and reserve:
                self.swap_in(m, reserve[0])
                joined.append((f"{reserve[0].name} joins the fight!", []))
        return joined

    def open_commands(self):
        if self.sparring and not self.lessons:
            self.after_messages = self.end
            return self.say([(line, []) for line in self.sparring["end"]], wait=True)
        if self.lessons and not self.taught:
            self.taught = True
            self.after_messages = self.open_commands
            return self.say([(line, []) for line in self.lessons[0]["say"]], wait=True)
        options = {"Fight": True, "Defend": True}
        if self.actor.spells:
            options["Eldera"] = True
        options["Item"] = bool(self.state.items)
        if self.reserve():
            options["Swap"] = True
        options["Flee"] = not self.losing
        if self.lessons:
            options = {o: o == self.lessons[0]["do"] for o in options}
        self.menu = ui.Menu(list(options), list(options.values()))
        self.menu.index = list(options.values()).index(True)
        self.mode = "command"

    def act(self, results):
        if self.lessons:
            self.lessons.pop(0)
            self.taught = False
        self.after_messages = self.next_turn
        self.say(results)

    def reinforce(self):
        self.enemies = [make_enemy(e) for e in self.losing["then"]]
        self._name_duplicates()
        self.queue = []
        self.gone.clear()
        self.popups.clear()
        self.after_messages = self.next_turn
        self.say([(self.losing["more"], [])])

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
        self.say([(self.losing["defeat"] if self.losing else "The party has fallen...", [])])

    def end(self):
        self.app.pop()

    def end_defeat(self):
        if self.losing:
            self.state.items = self.bag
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
        if (self.msg_time <= 0 and not self.wait) or self.input.pressed("confirm"):
            self.messages.popleft()
            self._show_next_message()

    def update_command(self, dt):
        index = self.menu.update(self.input)
        if index is None or index == -1:
            return
        choice = self.menu.options[index]
        if choice == "Fight":
            self.choose_target("enemy", ("fight", None))
        elif choice == "Defend":
            self.act(rules.defend(self.actor))
        elif choice == "Eldera":
            spells = [data.eldera()[s] for s in self.actor.spells]
            labels = [f"{s['name']}  {s['cost']}" for s in spells]
            self.sub = ("eldera", self.actor.spells, ui.Menu(labels))
            self.mode = "submenu"
        elif choice == "Item":
            ids = [i for i in self.state.items if not self.lessons or "heal" in data.items()[i]]
            labels = [f"{data.items()[i]['name']}  x{self.state.items[i]}" for i in ids]
            self.sub = ("item", ids, ui.Menu(labels))
            self.mode = "submenu"
        elif choice == "Swap":
            reserve = self.reserve()
            self.sub = ("swap", reserve, ui.Menu([f"{m.name}  {m.hp}/{m.max_hp}" for m in reserve]))
            self.mode = "submenu"
        elif choice == "Flee":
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
        if kind == "swap":
            out = self.actor
            self.swap_in(out, chosen)
            self.act([(f"{out.name} falls back, and {chosen.name} steps in!", [])])
        elif kind == "eldera":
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
        x, y = PARTY_SLOTS[len(self.party)][self.party.index(c)]
        if c is self.actor and self.mode != "messages":
            y -= 10  # steps up to act
        return x, y

    def image(self, c):
        if c.is_enemy:
            return art.enemy(c.sprite)
        return art.battler(c.look, int(self.t * 2 + self.party.index(c)) % 2)

    def draw(self, surf):
        surf.blit(art.backdrop(self.backdrop, W, H), (0, 0))
        for pad, pos in self.pads:
            surf.blit(pad, pos)
        for e in sorted(self.enemies, key=lambda e: self.position(e)[1]):
            self.draw_enemy(surf, e)
        for m in sorted(self.party, key=lambda m: self.position(m)[1]):
            self.draw_member(surf, m)

        if self.mode == "target":
            target = self.targets[self.target_index]
            x, y = self.position(target)
            img = self.image(target)
            ui.cursor(surf, x - img.get_width() // 2 - 14, max(y - img.get_height() // 2, 40))

        for who, txt, kind, left in self.popups:
            x, y = self.position(who)
            top = max(y - self.image(who).get_height(), 30)
            age = 1 - left
            hop = int(abs(math.sin(min(age, 0.5) * 2 * math.pi)) * 10 * max(0, 1 - age * 2))
            color = (150, 210, 130) if kind == "heal" else (255, 255, 255)
            ui.text(surf, txt, (x, top - 4 - hop), color, scale=2, align="center", outline=(24, 18, 34))

        self.draw_plates(surf)
        self.draw_text_box(surf)

    def draw_enemy(self, surf, e):
        img = art.enemy(e.sprite)
        x, y = self.position(e)
        if e is self.actor and self.mode == "messages":
            x, y = x + 12, y + 6  # lunges toward the party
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
        img = self.image(m)
        if not m.alive:  # slumps down, greyed
            img = img.copy()
            img.fill((150, 140, 180, 255), special_flags=pygame.BLEND_RGBA_MULT)
            y += 28
        rect = img.get_rect(midbottom=(x, y))
        if m in self.flash and int(self.flash[m] * 30) % 2:
            rect.x += 3
        surf.blit(img, rect)
        if m in self.flash:
            surf.blit(pixel.silhouette(img, (255, 255, 255, 160)), rect)

    def draw_plates(self, surf):
        """Name plates with HP bars: the enemies' top left, the party's top right."""
        foes = [e for e in self.enemies if e not in self.gone]
        if foes:
            r = ui.box(surf, (8, 8, 214, 14 + 26 * len(foes)))
            for i, e in enumerate(foes):
                y = r.y + 8 + i * 26
                ui.text(surf, e.name, (r.x + 12, y))
                ui.bar(surf, (r.x + 12, y + 19, 188, 4), e.hp / e.max_hp, settings.COLOR_HP)
        # Up to three get a plate each; four share one panel so the field stays clear.
        compact = len(self.party) > 3
        if compact:
            panel = ui.box(surf, (W - 222, 8, 214, 10 + 26 * len(self.party)))
        for i, m in enumerate(self.party):
            if compact:
                r, bar_y = pygame.Rect(panel.x, panel.y + i * 26, panel.w, 26), 21
            else:
                r, bar_y = ui.box(surf, (W - 222, 8 + i * 50, 214, 46)), 27
            color = settings.COLOR_TEXT if m.alive else settings.COLOR_BAD
            if m is self.actor:
                color = settings.COLOR_HILITE
            ui.text(surf, m.name, (r.x + 12, r.y + 6), color)
            ui.text(surf, f"{m.hp}/{m.max_hp}", (r.right - 12, r.y + 6), align="right")
            ui.bar(surf, (r.x + 12, r.y + bar_y, 190, 4), m.hp / m.max_hp, settings.COLOR_HP)
            if m.max_vg:
                ui.bar(surf, (r.x + 12, r.y + bar_y + 6, 190, 2), m.vg / m.max_vg, settings.COLOR_VG)

    def draw_text_box(self, surf):
        """Messages and prompts along the bottom; menus pop up at its right."""
        r = ui.box(surf, (8, TEXT_Y, W - 16, H - TEXT_Y - 8))
        if self.mode == "messages":
            line = self.messages[0][0] if self.messages else ""
        elif self.mode == "target":
            line = f"Target: {self.targets[self.target_index].name}"
        else:
            line = f"What will {self.actor.name} do?"
        for i, part in enumerate(ui.wrap(line, r.w - 40 if self.mode == "messages" else r.w - 220)[:3]):
            ui.text(surf, part, (r.x + 18, r.y + 12 + i * 20))
        menu = self.menu if self.mode == "command" else self.sub[2] if self.mode == "submenu" else None
        if menu:
            width = max(150, max(ui.text_width(o) for o in menu.options) + 44)
            height = 22 + ui.LINE_H * len(menu.options)
            m = ui.box(surf, (W - 16 - width, H - 8 - height, width, height))
            menu.draw(surf, m.x + 12, m.y + 10)
