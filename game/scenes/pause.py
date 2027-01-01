"""The pause menu: party status, the bag, saving and quitting."""
from game import data, settings
from game.battle import rules
from game.battle.rules import BATTLE_PARTY_SIZE
from game.engine import art, music, ui
from game.engine.app import Scene
from game.scenes.chapters import Chapters
from game.scenes.slots import Slots
from game.state import point_choices, spend_point, xp_to_next


PAGES = {"Party": "party", "Line-Up": "party", "Skills": "skills", "Items": "items", "Weapons": "weapons",
         "Volumes": "party"}
MOVES_SHOWN = 10  # on one page of skills


class PauseMenu(Scene):
    transparent = True

    def __init__(self, app, saving=True):
        super().__init__(app)
        crowd = len(app.state.party) > BATTLE_PARTY_SIZE
        self.menu = ui.Menu(["Party"] + ["Line-Up"] * crowd + ["Skills", "Items", "Weapons"] + ["Save"] * saving
                            + ["Music"]
                            + (["Chapters", "Volumes"] if settings.DEV and saving else []) + ["Resume", "Quit"])
        self.page = "party"
        self.picker = None   # the menu for spending points, while it is open
        self.reading = 0     # whose skills are open
        self.spender = None  # who is spending; None while choosing who
        self.line_up = None  # the menu for choosing who fights, while it is open
        self.out = None      # who steps back; None while choosing
        self.volumes = None  # the menu for trying the party of a later volume, while it is open
        self.healing = None  # the menu for using something from the bag, or a healing move, while it is open
        self.remedy = None   # what will be used; None while choosing
        self.arming = None   # the menu for choosing whose weapon to change, while it is open

    def update(self, dt):
        if self.picker and (self.input.pressed("cancel") or not self.input.pressed("menu")):
            return self.update_points()  # Escape is both cancel and menu: here it backs out one step
        if self.line_up and (self.input.pressed("cancel") or not self.input.pressed("menu")):
            return self.update_line_up()
        if self.arming and (self.input.pressed("cancel") or not self.input.pressed("menu")):
            return self.update_arming()
        if self.healing and (self.input.pressed("cancel") or not self.input.pressed("menu")):
            return self.update_healing()
        if self.volumes and (self.input.pressed("cancel") or not self.input.pressed("menu")):
            return self.update_volumes()
        if self.input.pressed("menu") or self.input.pressed("cancel"):
            return self.app.pop()
        choice = self.menu.chosen(self.input)
        self.page = PAGES.get(self.menu.options[self.menu.index], self.page)
        if choice == "Party":
            self.choose_spender()
        elif choice == "Line-Up":
            self.ask_who()
        elif choice == "Skills":
            self.reading += 1
        elif choice == "Items":
            self.choose_remedy()
        elif choice == "Weapons":
            armed = self.with_weapons()
            if len(armed) == 1:
                self.change_weapon(armed[0])
            elif armed:
                self.arming = ui.Menu([m.name for m in armed])
        elif choice == "Save":
            self.app.push(Slots(self.app, saving=True))
        elif choice == "Music":
            music.toggle()
        elif choice == "Chapters":
            self.app.push(Chapters(self.app))
        elif choice == "Volumes":
            self.volumes = ui.Menu([v["name"] for v in data.load("volumes")])
        elif choice == "Resume":
            self.app.pop()
        elif choice == "Quit":
            self.app.quit()

    def with_points(self):
        return [m for m in self.app.state.party if m.points]

    def choose_spender(self):
        self.spender = None
        members = self.with_points()
        self.picker = ui.Menu([m.name for m in members]) if members else None

    def update_points(self):
        choice = self.picker.update(self.input)
        if choice is None:
            return
        if self.spender is None:
            if choice == -1:
                self.picker = None
                return
            self.spender = self.with_points()[choice]
            stats = [data.stat_points()[s] for s in point_choices(self.spender)]
            self.picker = ui.Menu([f"{s['name']} +{s['gain']}" for s in stats])
            return
        if choice >= 0:
            spend_point(self.spender, point_choices(self.spender)[choice])
        if choice == -1 or not self.spender.points:
            self.choose_spender()

    def remedies(self):
        """What can be used outside battle: (its name and price, who uses it, where it is listed, its id)."""
        party, out = self.app.state.living_party(), []
        for i, count in self.app.state.items.items():
            out.append((f"{data.items()[i]['name']} x{count}", party[0], "items", i))
        for m in party:
            for s in m.skills:
                if "heal" in data.skills()[s] and m.mp >= data.skills()[s]["cost"]:
                    out.append((f"{data.skills()[s]['name']} ({m.name})", m, "skills", s))
            for s in m.spells:
                # A word never draws on the body here: with no turn to lose, healing yourself that way would be free.
                if "heal" in data.eldera()[s] and m.mp >= data.eldera()[s]["cost"]:
                    out.append((f"{data.eldera()[s]['name']} ({m.name})", m, "eldera", s))
        return out

    def choose_remedy(self):
        self.remedy, ways = None, self.remedies()
        self.healing = ui.Menu([name for name, *_ in ways]) if ways else None

    def choose_patient(self, remedy):
        self.remedy = remedy
        stat = "mp" if "mp" in data.load(remedy[2])[remedy[3]] else "hp"
        names = [f"{m.name} {getattr(m, stat)}/{getattr(m, 'max_' + stat)}" for m in self.app.state.living_party()]
        everyone = data.load(remedy[2])[remedy[3]]["target"] == "all_allies"
        self.healing = ui.Menu(["Everyone"] if everyone else names)

    def update_healing(self):
        choice, party = self.healing.update(self.input), self.app.state.living_party()  # only rest raises the fallen
        if choice is None:
            return
        if self.remedy is None:
            if choice == -1:
                self.healing = None
            else:
                self.choose_patient(self.remedies()[choice])
            return
        if choice == -1:
            return self.choose_remedy()
        _, user, kind, what = self.remedy
        targets = party if self.healing.options == ["Everyone"] else [party[choice]]
        if kind == "items":
            rules.use_item(user, what, targets[0], self.app.state.items)
        else:
            (rules.use_skill if kind == "skills" else rules.speak)(user, what, targets)
        for m in party:
            rules.settle(m)
        again, index = next((r for r in self.remedies() if r[1:] == self.remedy[1:]), None), self.healing.index
        if again:
            self.choose_patient(again)
            self.healing.index = index
        else:
            self.choose_remedy()

    def ask_who(self, out=None):
        """First who steps back, and then who steps in. Whoever leads always fights."""
        self.out, party = out, self.app.state.party
        self.line_up = ui.Menu([m.name for m in (party[BATTLE_PARTY_SIZE:] if out else party[1:BATTLE_PARTY_SIZE])])

    def update_line_up(self):
        choice, party = self.line_up.update(self.input), self.app.state.party
        if choice is None:
            return
        if choice == -1:
            if self.out:
                return self.ask_who()
            self.line_up = None
        elif self.out:
            self.app.state.choose(self.out, party[BATTLE_PARTY_SIZE + choice])
            self.ask_who()
        else:
            self.ask_who(party[1 + choice])

    def update_volumes(self):
        """For testing: who travels together in a later volume, at the level it should begin at."""
        choice = self.volumes.update(self.input)
        if choice is None:
            return
        if choice >= 0:
            from game import jump  # avoid an import cycle
            jump.join_volume(self.app.state, data.load("volumes")[choice])
            self.app.pop()
        self.volumes = None

    def weapons_of(self, m):
        return [w for w in self.app.state.weapons if data.weapons()[w]["for"] == m.id]

    def with_weapons(self):
        """Whoever has more than one to choose from."""
        return [m for m in self.app.state.party if len(self.weapons_of(m)) > 1]

    def update_arming(self):
        choice = self.arming.update(self.input)
        if choice == -1:
            self.arming = None
        elif choice is not None:
            self.change_weapon(self.with_weapons()[choice])

    def change_weapon(self, m):
        """Each press hands them the next of their weapons."""
        mine = self.weapons_of(m)
        m.equip(mine[(mine.index(m.weapon) + 1) % len(mine)])
        ow = self.app.scenes[-2]
        ow.player.look = self.app.state.leader_look()
        for f in ow.followers:
            f.look = f.member.look

    def draw(self, surf):
        state = self.app.state
        W, H = settings.VIEW_W, settings.VIEW_H
        panel = ui.box(surf, (8, 8, W - 156, H - 16))
        ui.box(surf, (W - 144, 8, 136, 32 + ui.LINE_H * len(self.menu.options)))
        self.menu.draw(surf, W - 132, 22)
        tune_y = 22 + self.menu.options.index("Music") * ui.LINE_H
        ui.text(surf, "off" if music.muted else "on", (W - 24, tune_y), settings.COLOR_DIM, align="right")
        gold = ui.box(surf, (W - 144, H - 62, 136, 54))
        ui.text(surf, "Italos", (gold.x + 14, gold.y + 10), settings.COLOR_HILITE)
        ui.text(surf, f"{state.italos}", (gold.right - 14, gold.y + 30), align="right")

        x, y = panel.x + 16, panel.y + 14
        if self.page == "party":
            tight = len(state.party) > 3  # four sit closer together, without room for the XP they need
            line, stats_y, row = (16, 52, 75) if tight else (20, 80, 100)
            if len(state.party) > BATTLE_PARTY_SIZE:
                self.draw_crowd(surf, x, y)
            for m in state.party if len(state.party) <= BATTLE_PARTY_SIZE else ():
                surf.blit(art.person(m.look, "down", 0), (x, y))
                tx = x + 46
                ui.text(surf, m.name, (tx, y + 2), settings.COLOR_HILITE)
                ui.text(surf, f"Lv {m.level}", (tx + 120, y + 2))
                ui.text(surf, "HP", (tx, y + 4 + line), settings.COLOR_DIM)
                ui.text(surf, f"{m.hp}/{m.max_hp}", (tx + 120, y + 4 + line), align="right")
                ui.bar(surf, (tx + 128, y + 8 + line, 110, 8), m.hp / m.max_hp, settings.COLOR_HP)
                if m.max_mp:
                    ui.text(surf, "MP", (tx, y + 4 + 2 * line), settings.COLOR_DIM)
                    ui.text(surf, f"{m.mp}/{m.max_mp}", (tx + 120, y + 4 + 2 * line), align="right")
                    ui.bar(surf, (tx + 128, y + 8 + 2 * line, 110, 8), m.mp / m.max_mp, settings.COLOR_MP)
                stats = f"Atk {m.atk}  Def {m.defn}  Mag {m.mag}  MDef {m.mdef}  Spd {m.spd}"
                ui.text(surf, stats, (tx, y + stats_y), settings.COLOR_DIM)
                col = tx + 262
                if m.points:
                    ui.text(surf, f"+{m.points}", (tx + 200, y + 2), settings.COLOR_HILITE)
                if not tight:
                    ui.text(surf, "Next", (col, y + 2), settings.COLOR_DIM)
                    ui.text(surf, f"{xp_to_next(m.level) - m.xp}", (col + 120, y + 2), align="right")
                known = [data.skills()[s] for s in m.skills] + [data.eldera()[s] for s in m.spells]
                for i, move in enumerate(known[-3:]):  # the newest; the Skills page has them all
                    ui.text(surf, move["name"], (col, y + 2 + (i + (not tight)) * line))
                y += row
            hint = "Confirm to spend points." if self.with_points() else state.goal
            ui.text(surf, hint, (x, panel.bottom - 26), settings.COLOR_HILITE)
            if self.picker:
                self.ask(surf, panel, f"{self.spender.name}: {self.spender.points} to spend" if self.spender
                         else "Whose point?", self.picker)
            if self.line_up:
                self.ask(surf, panel, f"In {self.out.name}'s place:" if self.out else "Who steps back?", self.line_up)
            if self.volumes:
                self.ask(surf, panel, "Volume", self.volumes, 290)
        elif self.page == "skills":
            pages = [(m.name, f"{m.mp}/{m.max_mp} MP", [data.skills()[s] for s in m.skills]
                      + [data.eldera()[s] for s in m.spells]) for m in state.party]
            bonds = [b for b in data.load("bonds").values()
                     if {m.id for m in state.party if m.level >= b["level"]}.issuperset(b["with"])]
            pages += [("Together", "each pays", bonds)] if bonds else []
            pages = [(name, mp, moves[i:i + MOVES_SHOWN]) for name, mp, moves in pages
                     for i in range(0, max(1, len(moves)), MOVES_SHOWN)]
            name, mp, moves = pages[self.reading % len(pages)]
            ui.text(surf, name, (x, y), settings.COLOR_HILITE)
            ui.text(surf, mp, (panel.right - 16, y), settings.COLOR_MP, align="right")
            row = min(38, 272 // max(1, len(moves)))
            for move in moves:
                y += row if move is not moves[0] else 24
                ui.text(surf, move["name"], (x, y))
                ui.text(surf, f"{move['cost']} MP", (panel.right - 16, y), settings.COLOR_MP, align="right")
                ui.text(surf, move["desc"], (x, y + 18), settings.COLOR_DIM, scale=1)
                ui.dot(surf, move["desc"], (x - 8, y + 20))
            if not moves:
                ui.text(surf, "Nothing learned yet.", (x, y + 24), settings.COLOR_DIM)
            if len(pages) > 1:
                ui.text(surf, "Confirm to turn the page.", (x, panel.bottom - 26), settings.COLOR_HILITE)
        elif self.page == "weapons":
            gear = [(data.weapons()[w], next((m for m in state.party if m.weapon == w), None)) for w in state.weapons]
            gear += [(data.load("armour")[a], m) for m in state.party for a in (m.armour, m.shield) if a]
            tight = len(gear) > 5  # no room to describe so many
            for item, owner in gear:
                surf.blit(art.gear_icon(item["icon"]), (x, y))
                ui.text(surf, item["name"], (x + 28, y + 4), settings.COLOR_HILITE if owner else settings.COLOR_TEXT)
                if owner:
                    ui.text(surf, owner.name, (panel.right - 16, y + 4), align="right")
                if not tight:
                    ui.text(surf, item["desc"], (x + 28, y + 24), settings.COLOR_DIM)
                    ui.dot(surf, item["desc"], (x + 18, y + 28))
                ui.text(surf, item["effect"], (x + 28, y + (24 if tight else 44)))
                y += min(76, 300 // len(gear))
            if self.with_weapons():
                ui.text(surf, "Confirm to change weapons.", (x, panel.bottom - 26), settings.COLOR_HILITE)
            if self.arming:
                self.ask(surf, panel, "Whose weapon?", self.arming)
        else:
            if not state.items:
                ui.text(surf, "The bag is empty.", (x, y), settings.COLOR_DIM)
            for item_id, count in state.items.items():
                item = data.items()[item_id]
                ui.text(surf, item["name"], (x, y))
                ui.text(surf, f"x{count}", (x + 170, y), align="right")
                ui.text(surf, item["desc"], (x + 190, y), settings.COLOR_DIM)
                ui.dot(surf, item["desc"], (x + 180, y + 4))
                y += 24
            if self.healing:
                self.ask(surf, panel, "On whom?" if self.remedy else "Use what?", self.healing, 290)
            elif self.remedies():
                ui.text(surf, "Confirm to use something.", (x, panel.bottom - 26), settings.COLOR_HILITE)

    def ask(self, surf, panel, title, menu, width=208):
        height = 38 + ui.LINE_H * max(5, len(menu.options))
        box = ui.box(surf, (panel.right - 8 - width, panel.bottom - 8 - height, width, height))
        ui.text(surf, title, (box.x + 12, box.y + 10), settings.COLOR_HILITE)
        menu.draw(surf, box.x + 12, box.y + 32)

    def draw_crowd(self, surf, x, y):
        """More than can fight at once: two short columns, those who fight and those who wait."""
        party = self.app.state.party
        columns = (x, "Fighting", party[:BATTLE_PARTY_SIZE]), (x + 232, "Waiting", party[BATTLE_PARTY_SIZE:])
        for left, title, members in columns:
            ui.text(surf, title, (left, y), settings.COLOR_DIM)
            for i, m in enumerate(members):
                top = y + 20 + i * 68
                surf.blit(art.person(m.look, "down", 0), (left, top))
                tx = left + 48
                ui.text(surf, m.name, (tx, top), settings.COLOR_HILITE)
                ui.text(surf, f"Lv{m.level}" + "+" * bool(m.points), (left + 216, top), align="right")
                for j, (label, has, most, color) in enumerate((("HP", m.hp, m.max_hp, settings.COLOR_HP),
                                                                ("MP", m.mp, m.max_mp, settings.COLOR_MP))):
                    ui.text(surf, label, (tx, top + 18 + 18 * j), settings.COLOR_DIM)
                    ui.text(surf, f"{has}/{most}", (tx + 104, top + 18 + 18 * j), align="right")
                    ui.bar(surf, (tx + 110, top + 22 + 18 * j, 58, 8), has / most, color)
