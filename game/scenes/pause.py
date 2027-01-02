"""The pause menu: party status, the bag, saving and quitting."""
from game import data, settings
from game.engine import art, music, ui
from game.engine.app import Scene
from game.scenes.chapters import Chapters
from game.scenes.slots import Slots
from game.state import point_choices, spend_point, xp_to_next


class PauseMenu(Scene):
    transparent = True

    def __init__(self, app, saving=True):
        super().__init__(app)
        self.menu = ui.Menu(["Party", "Skills", "Items", "Weapons"] + ["Save"] * saving + ["Music"]
                            + ["Chapters"] * (settings.DEV and saving) + ["Resume", "Quit"])
        self.page = "party"
        self.picker = None   # the menu for spending points, while it is open
        self.reading = 0     # whose skills are open
        self.spender = None  # who is spending; None while choosing who

    def update(self, dt):
        if self.picker and (self.input.pressed("cancel") or not self.input.pressed("menu")):
            return self.update_points()  # Escape is both cancel and menu: here it backs out one step
        if self.input.pressed("menu") or self.input.pressed("cancel"):
            return self.app.pop()
        choice = self.menu.chosen(self.input)
        if self.menu.index < 4:
            self.page = ("party", "skills", "items", "weapons")[self.menu.index]
        if choice == "Party":
            self.choose_spender()
        elif choice == "Skills":
            self.reading += 1
        elif choice == "Weapons":
            self.change_weapon()
        elif choice == "Save":
            self.app.push(Slots(self.app, saving=True))
        elif choice == "Music":
            music.toggle()
        elif choice == "Chapters":
            self.app.push(Chapters(self.app))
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

    def change_weapon(self):
        """Each press hands the next weapon to whoever it belongs to."""
        for m in self.app.state.party:
            mine = [w for w in self.app.state.weapons if data.weapons()[w]["for"] == m.id]
            if len(mine) > 1:
                m.equip(mine[(mine.index(m.weapon) + 1) % len(mine)])
                self.app.scenes[-2].player.look = self.app.state.party[0].look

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
            for m in state.party:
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
                box = ui.box(surf, (panel.right - 216, panel.bottom - 146, 208, 138))
                title = f"{self.spender.name}: {self.spender.points} to spend" if self.spender else "Whose point?"
                ui.text(surf, title, (box.x + 12, box.y + 10), settings.COLOR_HILITE)
                self.picker.draw(surf, box.x + 12, box.y + 32)
        elif self.page == "skills":
            pages = [(m.name, f"{m.mp}/{m.max_mp} MP", [data.skills()[s] for s in m.skills]
                      + [data.eldera()[s] for s in m.spells]) for m in state.party]
            bonds = [b for b in data.load("bonds").values()
                     if {m.id for m in state.party if m.level >= b["level"]}.issuperset(b["with"])]
            pages += [("Together", "each pays", bonds)] if bonds else []
            name, mp, moves = pages[self.reading % len(pages)]
            ui.text(surf, name, (x, y), settings.COLOR_HILITE)
            ui.text(surf, mp, (panel.right - 16, y), settings.COLOR_MP, align="right")
            row = min(38, 272 // max(1, len(moves)))
            for move in moves:
                y += row if move is not moves[0] else 24
                ui.text(surf, move["name"], (x, y))
                ui.text(surf, f"{move['cost']} MP", (panel.right - 16, y), settings.COLOR_MP, align="right")
                ui.text(surf, move["desc"], (x, y + 18), settings.COLOR_DIM, scale=1)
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
                ui.text(surf, item["effect"], (x + 28, y + (24 if tight else 44)))
                y += min(76, 300 // len(gear))
            if len(state.weapons) > 1:
                ui.text(surf, "Confirm to change swords.", (x, panel.bottom - 26), settings.COLOR_HILITE)
        else:
            if not state.items:
                ui.text(surf, "The bag is empty.", (x, y), settings.COLOR_DIM)
            for item_id, count in state.items.items():
                item = data.items()[item_id]
                ui.text(surf, item["name"], (x, y))
                ui.text(surf, f"x{count}", (x + 170, y), align="right")
                ui.text(surf, item["desc"], (x + 190, y), settings.COLOR_DIM)
                y += 24
