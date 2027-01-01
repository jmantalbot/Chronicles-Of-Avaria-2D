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
from game.engine import art, music, pixel, ui
from game.engine.app import Scene
from game.scenes.battle_moves import HIT_STOP, Effects, Move
from game.state import gain_xp, make_enemy

W, H = settings.VIEW_W, settings.VIEW_H
TEXT_Y = 272         # top of the text box along the bottom of the screen
MESSAGE_TIME = 1.2
DIE_TIME = 0.9
HURT_TIME = 0.36
# how an enemy's blow looks, if not a blade's
CUTS = {"aicra": "blood", **dict.fromkeys(
    ("wolf", "old_wolf", "pack_leader", "bear", "brown_bear", "boar", "adder", "lynx", "raven", "bristleback",
     "forest_cat", "hound", "leviathan", "throat", "bat", "salamander", "stoneback", "crawler", "furnaceback",
     "ember_queen", "frost_bat", "ram", "snow_owl", "pale_mother", "evangelion_ram", "cinder_hound", "lava_crab",
     "lava_eel", "magma_hulk"), "claws")}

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

    def __init__(self, app, enemy_ids, on_defeat=None, step=None, on_win=None):
        super().__init__(app)
        self.enemy_ids, self.on_defeat, self.step, self.on_win = enemy_ids, on_defeat, step, on_win
        self.t = 0.0
        # Drawing the fighters' poses takes a moment: do one a frame behind the flash.
        foes = {data.enemies()[e]["sprite"] for e in enemy_ids}
        self.unseen = [(art.enemy, s, p) for s in sorted(foes) for p in art.ENEMY_POSES]
        self.unseen += [(art.battler, m.look, p) for m in app.state.party[:rules.BATTLE_PARTY_SIZE]
                        for p in art.BATTLER_POSES]

    def update(self, dt):
        self.t += dt
        music.play("battle")
        if self.unseen:
            make, *what = self.unseen.pop()
            make(*what)
        if self.t >= 0.7:
            self.app.pop()
            self.app.push(Battle(self.app, self.enemy_ids, self.on_defeat, self.step, self.on_win))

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
    - "battle" can be won or lost, and the story goes on either way.

    "who" names the only party members who fight, and they come to it rested. Nobody flees from the story.
    """

    def __init__(self, app, enemy_ids, on_defeat=None, step=None, on_win=None):
        super().__init__(app)
        self.on_win = on_win
        self.state = app.state
        self.step = step = step or {}
        self.losing = step if "losing_battle" in step else None
        self.sparring = step if "sparring" in step else None
        self.lessons = list(step.get("lessons", []))
        self.taught = False  # the current lesson has been explained
        self.wait = False    # messages wait for a button press
        self.bag = dict(self.state.items)  # given back after losing a story battle
        self.party = [m for m in self.state.party if m.id in step.get("who", [m.id])][:rules.BATTLE_PARTY_SIZE]
        if "who" in step:  # nobody comes to a duel already beaten
            for m in self.party:
                m.restore_all()
        for m in self.state.party:
            rules.settle(m)
        self.formation = list(self.state.party)  # swaps last only as long as the battle
        self.face(enemy_ids)
        self.on_defeat = on_defeat

        self.messages = deque()
        self.msg_time = 0.0
        self.popups = []     # [combatant, text, kind, seconds_left]
        self.flash = {}      # combatant -> seconds of hit-flash left
        self.hurt = {}       # combatant -> seconds of recoil left
        self.shown = {}      # combatant -> HP on their bar, which drains after a blow lands
        self.move = None     # the blow being struck
        self.intent = None   # (kind of move, element) behind the messages being shown
        self.held = []       # numbers to show when the blow lands
        self.stop = 0.0      # a beat of stillness on impact
        self.fx = Effects()
        self.dying = {}      # enemy -> seconds of fade-out left
        self.gone = set()    # enemies that have faded away
        self.t = 0.0
        self.backdrop = step.get("backdrop") or data.map_data(app.state.map_id).get("battle_bg", "snowfield")
        self.shadow = pixel.shadow(56, 12, alpha=110)
        snowy = self.backdrop == "snowfield"
        self.pads = [(_pad(w, h, snowy), (x - w // 2, y - h // 2)) for x, y, w, h in (ENEMY_PAD, PARTY_PAD)]
        self.cast = False    # the speaker has already raised a hand this turn
        self.snowy = snowy
        self.queue = []
        self.actor = None
        self.mode = "messages"
        self.after_messages = self.next_turn
        self.menu = None
        self.pending = None  # what the player chose, waiting on a target

        names = " and ".join(e.name for e in self.enemies)
        self.say([(f"{names} {'appears' if len(self.enemies) == 1 else 'appear'}!", [])])

    def face(self, enemy_ids):
        self.enemies = [make_enemy(e) for e in enemy_ids]
        for e in self.enemies:
            e.seen = self.state.known.setdefault(e.id, [])  # what is learned here is remembered
        self._name_duplicates()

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
    def say(self, results, wait=False, intent=None):
        self.wait = wait
        self.intent = intent
        for msg, popups in results:
            self.messages.append((msg, popups))
        self.mode = "messages"
        self._show_next_message()

    def _show_next_message(self):
        if not self.messages:
            return
        msg, popups = self.messages[0]
        self.msg_time = MESSAGE_TIME
        self.held = list(popups)
        kind = self.intent and self.intent[0]
        if kind in ("melee", "bow") and popups and popups[0][2] != "cost":
            self.start_move(kind, popups[0][0])
        elif kind in ("speak", "aid") and self.move is None and not self.cast:
            self.cast = True
            self.start_move(kind, popups[0][0] if popups else self.actor)
        else:
            self.land()

    def start_move(self, kind, target):
        home, there = self.position(self.actor), self.position(target)
        side = -1 if self.actor.is_enemy else 1
        self.move = Move(kind, self.actor, home, target, (there[0] + side * 104, there[1] + side * 18))
        self.msg_time = self.move.length + 0.45
        if kind == "melee":
            self.fx.dust(*home, self.snowy)

    def land(self):
        """The blow arrives: numbers, recoil, sparks."""
        kind, element = self.intent or (None, None)
        for who, txt, effect in self.held:
            self.popups.append([who, txt, effect, 1.0])
            x, y = self.middle(who)
            if effect == "heal":
                self.fx.burst(x, y, "heal")
                continue
            self.flash[who] = 0.12
            self.hurt[who] = HURT_TIME
            if effect == "cost":
                continue
            if kind in ("melee", "bow"):
                if kind == "melee":
                    style = CUTS.get(self.actor.sprite) or self.actor.look.get("sword", "steel")
                    self.fx.slash(x, y, 1 if self.actor.is_enemy else -1, style)
                self.fx.hit(x, y, who.guarding, "critical" in self.messages[0][0])
                self.stop = HIT_STOP
            elif element and who is not self.actor:
                self.fx.burst(x, y, element)
            if who.is_enemy and not who.alive and who not in self.still_to_hit():
                self.dying[who] = DIE_TIME
        self.held = []

    def still_to_hit(self):
        """Whoever has a blow coming in a later message, such as the second of two arrows."""
        return {who for _, popups in list(self.messages)[1:] for who, _, _ in popups}

    def middle(self, c):
        x, y = self.position(c)
        return x, y - (54 if c.is_enemy else 74)

    def next_turn(self):
        # Whoever pays a toll may fall with the last foe: then someone else must be left to win.
        if not any(e.alive for e in self.enemies) and any(m.alive for m in self.party):
            return self.reinforce() if self.losing else self.victory()
        joined = self.fill_fallen_places()
        if joined:
            return self.say(joined)
        if not any(m.alive for m in self.party):
            return self.defeat()
        while True:
            if not self.queue:
                everyone = [c for c in self.party + self.enemies if c.alive]
                self.queue = sorted(everyone, key=lambda c: rules.now(c, "spd") + random.random(), reverse=True)
            self.actor = self.queue.pop(0)
            if self.actor.alive and (self.actor.is_enemy or self.actor in self.party):
                break
        results, able = rules.begin_turn(self.actor)
        self.after_messages = self.take_turn if able else self.next_turn
        if results:
            self.say(results)
        else:
            self.after_messages()

    def take_turn(self):
        if self.actor.is_enemy:
            self.after_messages = self.next_turn
            self.say(rules.enemy_turn(self.actor, self.party, self.enemies), intent=("melee", None))
        else:
            self.open_commands()

    def reserve(self):
        return [m for m in self.state.party if m not in self.party and m.alive and "who" not in self.step]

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
        if all(e.down for e in self.enemies if e.alive):
            options = {"Rush": True, **options}
        if self.actor.skills:
            options["Skills"] = True
        if not self.sparring and rules.bonds(self.actor, self.party):
            options["Bond"] = True
        if self.actor.spells:
            options["Eldera"] = True
        options["Item"] = bool(self.state.items)
        if self.reserve():
            options["Swap"] = True
        options["Flee"] = not self.step
        if self.lessons:
            options = {o: o == self.lessons[0]["do"] for o in options}
        self.menu = ui.Menu(list(options), list(options.values()), rows=3)
        self.menu.index = list(options.values()).index(True)
        self.mode = "command"

    def act(self, results, intent=None):
        if self.lessons:
            self.lessons.pop(0)
            self.taught = False
        self.after_messages = self.after_act
        self.cast = False
        self.say(results, intent=intent)

    def after_act(self):
        """Whoever knocks a foe down acts again at once."""
        again, self.actor.again = self.actor.again, False
        if again and self.actor.alive and not self.sparring and any(e.alive for e in self.enemies):
            self.after_messages = self.open_commands
            return self.say([(f"{self.actor.name} has an opening!", [])])
        self.next_turn()

    def reinforce(self):
        self.face(self.losing["then"])
        self.queue = []
        self.gone.clear()
        self.popups.clear()
        self.hurt.clear()
        self.move = None
        self.after_messages = self.next_turn
        self.say([(self.losing["more"], [])])

    def victory(self):
        if self.on_win:
            self.on_win()
        taught = {rules.xp_for(m, self.enemies) for m in self.party if m.alive}  # less to whoever is further ahead
        italos = sum(e.italos_reward for e in self.enemies)
        if not any(taught) and not italos:  # a death the story tells, and nothing to cheer
            return self.end()
        self.state.italos += italos
        xp = " to ".join(str(n) for n in sorted({min(taught), max(taught)}))
        results = [("Victory!", []), (f"Gained {xp} XP" + (f" and {italos} Italos." if italos else "."), [])]
        for m in self.party:
            if m.alive:
                results += [(msg, []) for msg in gain_xp(m, rules.xp_for(m, self.enemies))]
        for m in self.reserve():  # they learn by watching, without a fuss
            gain_xp(m, rules.xp_for(m, self.enemies))
        self.after_messages = self.end
        self.say(results)

    def defeat(self):
        self.after_messages = self.end_defeat
        self.say([(self.step.get("defeat", "The party has fallen..."), [])])

    def end(self):
        self.state.party = self.formation
        self.app.pop()

    def end_defeat(self):
        if self.step:
            self.state.items = self.bag
        self.state.party = self.formation
        self.app.pop()
        if self.on_defeat:
            self.on_defeat()

    # ---------------------------------------------------------- update
    def update(self, dt):
        self.t += dt
        music.play("battle")
        self.fx.update(dt)
        self.stop = max(0.0, self.stop - dt)
        if self.move and not self.stop:
            self.advance_move(dt)
        for who in list(self.hurt):
            self.hurt[who] -= dt
            if self.hurt[who] <= 0:
                del self.hurt[who]
        waiting = {who for who, _, _ in self.held} | self.still_to_hit()
        for c in self.party + self.enemies:
            shown = self.shown.setdefault(c, c.hp)
            if c not in waiting:
                step = c.max_hp * dt * 1.4
                self.shown[c] = max(c.hp, shown - step) if shown > c.hp else min(c.hp, shown + step)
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

    def advance_move(self, dt):
        move = self.move
        before, move.t = move.t, move.t + dt
        if move.kind == "speak" and move.t < move.impact:
            x, y = self.position(move.actor)
            self.fx.gather(x + 22, y - 128)
        if move.kind == "bow" and before < 0.55 <= move.t:
            x, y = self.position(move.actor)
            self.fx.shots.append([(x - 46, y - 78), self.middle(move.target), 0.0, move.impact - 0.55])
        if move.t >= move.impact and not move.landed:
            move.landed = True
            self.land()
        if move.done:
            self.move = None

    def update_messages(self, dt):
        if not self.messages:
            self.after_messages()
            return
        if self.move and self.input.pressed("confirm"):  # hurry it along
            if not self.move.landed:
                self.move.landed = True
                self.land()
            self.move = None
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
        elif choice == "Rush":
            self.act(rules.rush(self.party, self.enemies), self.blow())
        elif choice == "Bond":
            pairs = rules.bonds(self.actor, self.party)
            known = [data.load("bonds")[b] for b, _ in pairs]
            able = [data.load("bonds")[b]["cost"] <= min(self.actor.mp, partner.mp) for b, partner in pairs]
            self.sub = ("bond", pairs, ui.Menu([f"{b['name']}  {b['cost']} MP" for b in known], able))
            self.mode = "submenu"
        elif choice == "Defend":
            self.act(rules.defend(self.actor))
        elif choice == "Skills":
            skills = [data.skills()[s] for s in self.actor.skills]
            labels = [f"{s['name']}  {s['cost']} MP" for s in skills]
            self.sub = ("skill", self.actor.skills, ui.Menu(labels, [s["cost"] <= self.actor.mp for s in skills]))
            self.mode = "submenu"
        elif choice == "Eldera":
            spells = [data.eldera()[s] for s in self.actor.spells]
            labels = [f"{s['name']}  {self.price(s['cost'])}" for s in spells]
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
            if kind == "toll":  # back to choosing the move, with nothing spent
                self.sub = self.before_toll
            else:
                self.mode = "command"
            return
        chosen = ids[choice]
        if kind == "swap":
            out = self.actor
            self.swap_in(out, chosen)
            self.act([(f"{out.name} falls back, and {chosen.name} steps in!", [])])
        elif kind == "eldera":
            self.aim(data.eldera()[chosen], (kind, chosen))
        elif kind == "skill":
            self.aim(data.skills()[chosen], (kind, chosen))
        elif kind == "toll":
            self.carry_out(*self.great, *chosen)
        elif kind == "bond":
            self.aim(data.load("bonds")[chosen[0]], (kind, chosen))
        else:
            self.choose_target("ally", ("item", chosen))

    def aim(self, move, pending):
        """Moves for everyone on a side go off at once; the rest need someone chosen."""
        everyone = {"all_enemies": self.enemies, "all_allies": self.party}.get(move["target"])
        if everyone:
            self.ready(pending, [c for c in everyone if c.alive])
        else:
            self.choose_target(move["target"], pending)

    def price(self, cost):
        """What a word will take from whoever is acting: MP, then HP."""
        mp, hp = rules.price(self.actor, cost)
        return " + ".join([f"{mp} MP"] * bool(mp or not hp) + [f"{hp} HP"] * bool(hp))

    def ready(self, pending, targets):
        """A great move asks who carries its toll. Anything else goes ahead."""
        kind, what = pending
        move = {"skill": data.skills(), "eldera": data.eldera()}.get(kind, {}).get(what, {})
        if not move.get("toll") or self.sparring:
            return self.carry_out(pending, targets)
        ways = rules.tolls(self.actor, self.party, word=kind == "eldera")
        names = [data.load("tolls")["choices"][c]["name"].format(name=who[0].name if who else "") for c, who in ways]
        self.great, self.before_toll = (pending, targets), self.sub
        self.sub = ("toll", ways, ui.Menu(names))
        self.mode = "submenu"

    def toll_line(self, choice, bearers):
        """What a way of paying will cost, told before it is chosen."""
        words, user = data.load("tolls"), self.actor
        (kind, what), _ = self.great
        own = rules.toll(user, choice)
        prices = [f"{m.name}: {rules.price_words(rules.share(m))}" for m in bearers]
        payer, price = (bearers[0], rules.share(bearers[0])) if bearers else (user, {"hp": own})
        line = words["choices"][choice]["desc"].format(
            user=user.name, name=payer.name, prices=". ".join(prices),
            share=rules.price_words({"hp": own}), price=rules.price_words(price))
        first = 0
        if kind == "eldera":
            cost = data.eldera()[what]["cost"]
            first = rules.price(user, cost)[1]
            line += words["word"].format(price=self.price(cost))
        if first >= user.hp or own + first >= user.hp and not rules.held_up(user, self.state.flags):
            line += words["falls"].format(name=user.name)
        return line

    def carry_out(self, pending, targets, choice="hold", bearers=()):
        kind, what = pending
        power = 1 if choice == "hold" else data.load("tolls")["power"]
        if kind == "skill":
            blow = "power" in data.skills()[what]
            results = rules.use_skill(self.actor, what, targets, power)
            results += rules.pay_toll(self.actor, choice, bearers, self.state.flags)
            self.act(results, self.blow() if blow else ("aid", None))
        elif kind == "bond":
            bond, partner = what
            self.act(rules.use_bond(self.actor, partner, bond, targets), self.blow())
        else:
            results = rules.speak(self.actor, what, targets, power)
            self.act(results + rules.pay_toll(self.actor, choice, bearers, self.state.flags), self.word(what))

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
            self.act(rules.attack(self.actor, target), self.blow())
        elif kind == "item":
            self.act(rules.use_item(self.actor, what, target, self.state.items), ("aid", None))
        else:
            self.ready(self.pending, [target])

    def blow(self):
        return "bow" if self.actor.look.get("bow") else "melee", None

    def word(self, spell_id):
        return "speak", data.eldera()[spell_id].get("element")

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
        """The sprite for this moment, feet at the middle of its bottom edge."""
        striking = self.move and self.move.actor is c
        pose = self.move.pose() if striking else "hurt" if c in self.hurt or c in self.dying else "idle"
        if c.is_enemy:
            if pose == "idle" and c.down:
                pose = "hurt"
            elif pose == "idle" and math.sin(self.t * 2.6 + self.enemies.index(c) * 2) > 0.2:
                pose = "breathe"
            return art.enemy(c.sprite, {"ready": "windup", "follow": "strike", "cast": "windup"}.get(pose, pose))
        if not c.alive and c not in self.hurt and c in self.shown and self.shown[c] <= 0:
            return art.battler(c.look, "fall")
        if pose in ("idle", "hurt") and c.guarding:
            pose = "guard"
        beat = self.t + self.party.index(c) * 0.7
        return art.battler(c.look, "breathe" if pose == "idle" and int(beat * 1.6) % 2 else pose)

    def height(self, c):
        return 96 if c.is_enemy else 128

    def draw(self, surf):
        shake = self.fx.offset()
        surf.blit(art.backdrop(self.backdrop, W, H), (0, 0))
        for pad, pos in self.pads:
            surf.blit(pad, pos)
        for e in sorted(self.enemies, key=lambda e: self.position(e)[1]):
            if not (self.move and self.move.actor is e):
                self.draw_enemy(surf, e)
        for m in sorted(self.party, key=lambda m: self.position(m)[1]):
            self.draw_member(surf, m)
        if self.move and self.move.actor.is_enemy:  # it has come to our side
            self.draw_enemy(surf, self.move.actor)
        self.fx.draw(surf)
        if any(shake):
            surf.blit(surf.copy(), shake)

        if self.mode == "target":
            target = self.targets[self.target_index]
            x, y = self.position(target)
            ui.cursor(surf, x - 58, max(y - self.height(target) // 2, 40))

        for who, txt, kind, left in self.popups:
            x, y = self.position(who)
            top = max(y - self.height(who), 30)
            age = 1 - left
            hop = int(abs(math.sin(min(age, 0.5) * 2 * math.pi)) * 10 * max(0, 1 - age * 2))
            color = (150, 210, 130) if kind == "heal" else (255, 255, 255)
            ui.text(surf, txt, (x, top - 4 - hop), color, scale=2, align="center", outline=(24, 18, 34))

        self.draw_plates(surf)
        self.draw_text_box(surf)

    def draw_enemy(self, surf, e):
        if e in self.gone:
            return
        img = self.image(e)
        x, y, lift = self.stand(e)
        if e in self.dying:  # sinks to the ground and comes apart into ash
            left = self.dying[e] / DIE_TIME
            img = img.copy()
            img.fill((*(int(120 + 135 * left),) * 3, 255), special_flags=pygame.BLEND_RGBA_MULT)
            sink = int((1 - left) * 46)
            img = img.subsurface((0, 0, img.get_width(), img.get_height() - sink))
            img.set_alpha(int(255 * min(1, left * 1.8)))
            if random.random() < 0.7:
                self.fx.spray(x, y - 30, 2, 20, ((120, 112, 118), (76, 70, 80), (40, 36, 46)), -60, 10, 0.8, 2, 26)
        surf.blit(self.shadow, (x - self.shadow.get_width() // 2, y - 6))
        rect = img.get_rect(midbottom=(x, y - lift))
        surf.blit(img, rect)
        if e in self.flash:
            surf.blit(pixel.silhouette(img, (255, 255, 255, 220)), rect)

    def stand(self, c):
        """Where a combatant is right now: feet, and height off the ground."""
        if self.move and self.move.actor is c:
            return self.move.place()
        x, y = self.position(c)
        if c in self.hurt:  # knocked back, away from the other side
            push = (4 if c.guarding else 14) * (-1 if c.is_enemy else 1)
            x += round(math.sin(math.pi * self.hurt[c] / HURT_TIME) * push)
        return x, y, 0

    def draw_member(self, surf, m):
        x, y, lift = self.stand(m)
        img = self.image(m)
        if not m.alive and m not in self.hurt:  # down on the ground, greyed
            img = img.copy()
            img.fill((150, 140, 180, 255), special_flags=pygame.BLEND_RGBA_MULT)
        rect = img.get_rect(midbottom=(x, y - lift))
        surf.blit(img, rect)
        if m in self.flash:
            surf.blit(pixel.silhouette(img, (255, 255, 255, 160)), rect)

    def draw_plates(self, surf):
        """The enemies' names and HP top left; the party's, with MP, top right."""
        foes = [e for e in self.enemies if e not in self.gone]
        if foes:
            r = ui.box(surf, (8, 8, 214, 14 + 26 * len(foes)))
            for i, e in enumerate(foes):
                y = r.y + 8 + i * 26
                ui.text(surf, e.name, (r.x + 12, y))
                self.draw_tags(surf, e, r.right - 10, y + 6, "right")
                ui.bar(surf, (r.x + 12, y + 17, 190, 6), self.shown.get(e, e.hp) / e.max_hp, settings.COLOR_HP)
        panel = ui.box(surf, (W - 322, 8, 314, 14 + 26 * len(self.party)))
        for i, m in enumerate(self.party):
            y = panel.y + 8 + i * 26
            color = settings.COLOR_TEXT if m.alive else settings.COLOR_BAD
            if m is self.actor:
                color = settings.COLOR_HILITE
            ui.text(surf, m.name, (panel.x + 12, y), color)
            self.draw_tags(surf, m, panel.x + 12, y + 16)
            hp = self.shown.get(m, m.hp)
            self.gauge(surf, panel.x + 112, y, "HP", hp, m.max_hp, settings.COLOR_HP)
            if m.max_mp:
                self.gauge(surf, panel.x + 212, y, "MP", m.mp, m.max_mp, settings.COLOR_MP)

    def draw_weaknesses(self, surf, e, x, y):
        """Only what the party has found out by trying."""
        kinds = data.load("conditions")["kinds"]
        weak = [kinds[k] for k in e.seen if k in e.weak]
        resist = [kinds[k] for k in e.seen if k in e.resist]
        if weak:
            ui.text(surf, "Weak: " + ", ".join(weak), (x, y), settings.COLOR_HILITE)
        if resist:
            ui.text(surf, "Resists: " + ", ".join(resist), (x, y + 20), settings.COLOR_DIM)
        if not weak and not resist:
            ui.text(surf, "No weakness found yet.", (x, y), settings.COLOR_DIM)

    def draw_tags(self, surf, c, x, y, align="left"):
        """What ails or helps someone, in small letters."""
        words = data.load("conditions")
        tags = [("DOWN", settings.COLOR_HILITE)] if c.down else []
        tags += [(words["ailments"][a]["tag"], settings.COLOR_BAD) for a in c.ailments]
        tags += [(words["boosts"][s][1] + ("+" if by > 0 else "-"), settings.COLOR_HP if by > 0 else settings.COLOR_BAD)
                 for s, (by, _) in c.boosts.items()]
        if align == "right":
            x -= sum(ui.text_width(t, 1) + 5 for t, _ in tags)
        for tag, color in tags:
            x += ui.text(surf, tag, (x, y), color, scale=1) + 5

    def gauge(self, surf, x, y, label, left, most, color):
        """A number over its bar, with its name in front."""
        ui.text(surf, label, (x, y + 15), color, scale=1)
        ui.text(surf, f"{round(left)}/{most}", (x + 92, y), align="right")
        ui.bar(surf, (x + 16, y + 17, 76, 6), left / most, color)

    def draw_text_box(self, surf):
        """Messages and prompts along the bottom; menus pop up at its right."""
        r = ui.box(surf, (8, TEXT_Y, W - 16, H - TEXT_Y - 8))
        if self.mode == "messages":
            line = self.messages[0][0] if self.messages else ""
        elif self.mode == "target":
            line = f"Target: {self.targets[self.target_index].name}"
        elif self.mode == "submenu" and self.sub[0] in ("skill", "eldera", "bond"):
            kind, ids, menu = self.sub
            chosen = ids[menu.index]
            line = (data.load("bonds")[chosen[0]] if kind == "bond" else
                    {"skill": data.skills, "eldera": data.eldera}[kind]()[chosen])["desc"]
        elif self.mode == "submenu" and self.sub[0] == "toll":
            line = self.toll_line(*self.sub[1][self.sub[2].index])
        else:
            line = f"What will {self.actor.name} do?"
        menu = self.menu if self.mode == "command" else self.sub[2] if self.mode == "submenu" else None
        width, height = menu.size() if menu else (0, 0)
        ui.mark(surf, line, (r.x + 4, r.y - 10))
        for i, part in enumerate(ui.wrap(line, r.w - 40 - width)[:3]):
            ui.text(surf, part, (r.x + 18, r.y + 12 + i * 20))
        if self.mode == "target" and self.targets[self.target_index].is_enemy:
            self.draw_weaknesses(surf, self.targets[self.target_index], r.x + 18, r.y + 32)
        if self.mode == "command" and self.actor.weapon:
            ui.text(surf, data.weapons()[self.actor.weapon]["name"], (r.x + 18, r.y + 40), settings.COLOR_HILITE)
        if menu:
            m = ui.box(surf, (W - 16 - width, H - 8 - height, width, height))
            menu.draw(surf, m.x + 12, m.y + 10)
