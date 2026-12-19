"""The pause menu: party status, the bag, and quitting."""
from game import data, settings
from game.engine import ui
from game.engine.app import Scene
from game.state import xp_to_next


class PauseMenu(Scene):
    transparent = True

    def __init__(self, app):
        super().__init__(app)
        self.menu = ui.Menu(["Party", "Items", "Resume", "Quit Game"])
        self.page = "party"

    def update(self, dt):
        choice = self.menu.update(self.input)
        if choice is None:
            if self.menu.index in (0, 1):
                self.page = ("party", "items")[self.menu.index]
            return
        if choice == -1 or choice == 2:
            self.app.pop()
        elif choice == 3:
            self.app.quit()

    def draw(self, surf):
        state = self.app.state
        ui.box(surf, (8, 8, 130, 104))
        self.menu.draw(surf, 18, 20)
        ui.box(surf, (8, 118, 130, 34))
        ui.text(surf, f"{state.italos} Italos", (18, 128), settings.COLOR_HILITE)

        panel = ui.box(surf, (146, 8, settings.VIEW_W - 154, settings.VIEW_H - 16))
        x, y = panel.x + 14, panel.y + 12
        if self.page == "party":
            for m in state.party:
                ui.text(surf, f"{m.name}   Lv {m.level}", (x, y), settings.COLOR_HILITE)
                ui.text(surf, f"HP {m.hp}/{m.max_hp}", (x, y + 20))
                ui.bar(surf, (x + 110, y + 24, 120, 8), m.hp / m.max_hp, settings.COLOR_HP)
                if m.max_vg:
                    ui.text(surf, f"Vigor {m.vg}/{m.max_vg}", (x, y + 38))
                    ui.bar(surf, (x + 110, y + 42, 120, 8), m.vg / m.max_vg, settings.COLOR_VG)
                ui.text(surf, f"ATK {m.atk}  DEF {m.defn}  MAG {m.mag}  SPD {m.spd}", (x, y + 56), size=14)
                ui.text(surf, f"XP {m.xp}/{xp_to_next(m.level)}", (x + 260, y + 20), size=14)
                if m.spells:
                    words = ", ".join(data.eldera()[s]["name"] for s in m.spells)
                    ui.text(surf, f"Eldera: {words}", (x + 260, y + 38), size=14)
                y += 84
        else:
            if not state.items:
                ui.text(surf, "The bag is empty.", (x, y), settings.COLOR_DIM)
            for item_id, count in state.items.items():
                item = data.items()[item_id]
                ui.text(surf, f"{item['name']}  x{count}", (x, y))
                ui.text(surf, item["desc"], (x + 170, y), settings.COLOR_DIM, size=14)
                y += 22
