"""The pause menu: party status, the bag, and quitting."""
from game import data, settings
from game.engine import art, ui
from game.engine.app import Scene
from game.state import xp_to_next


class PauseMenu(Scene):
    transparent = True

    def __init__(self, app):
        super().__init__(app)
        self.menu = ui.Menu(["Party", "Items", "Resume", "Quit"])
        self.page = "party"

    def update(self, dt):
        if self.input.pressed("menu"):
            return self.app.pop()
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
        W, H = settings.VIEW_W, settings.VIEW_H
        panel = ui.box(surf, (8, 8, W - 156, H - 16))
        ui.box(surf, (W - 144, 8, 136, 108))
        self.menu.draw(surf, W - 132, 22)
        gold = ui.box(surf, (W - 144, H - 62, 136, 54))
        ui.text(surf, "Italos", (gold.x + 14, gold.y + 10), settings.COLOR_HILITE)
        ui.text(surf, f"{state.italos}", (gold.right - 14, gold.y + 30), align="right")

        x, y = panel.x + 16, panel.y + 14
        if self.page == "party":
            for m in state.party:
                surf.blit(art.person(m.look, "down", 0), (x, y))
                tx = x + 46
                ui.text(surf, m.name, (tx, y + 2), settings.COLOR_HILITE)
                ui.text(surf, f"Lv {m.level}", (tx + 120, y + 2))
                ui.text(surf, "HP", (tx, y + 24), settings.COLOR_DIM)
                ui.text(surf, f"{m.hp}/{m.max_hp}", (tx + 120, y + 24), align="right")
                ui.bar(surf, (tx + 128, y + 28, 110, 8), m.hp / m.max_hp, settings.COLOR_HP)
                if m.max_vg:
                    ui.text(surf, "VG", (tx, y + 44), settings.COLOR_DIM)
                    ui.text(surf, f"{m.vg}/{m.max_vg}", (tx + 120, y + 44), align="right")
                    ui.bar(surf, (tx + 128, y + 48, 110, 8), m.vg / m.max_vg, settings.COLOR_VG)
                ui.text(surf, f"Atk {m.atk}  Def {m.defn}  Mag {m.mag}  Spd {m.spd}", (tx, y + 66), settings.COLOR_DIM)
                col = tx + 262
                ui.text(surf, "Next", (col, y + 2), settings.COLOR_DIM)
                ui.text(surf, f"{xp_to_next(m.level) - m.xp}", (col + 120, y + 2), align="right")
                for i, spell in enumerate(m.spells[:3]):
                    ui.text(surf, data.eldera()[spell]["name"], (col, y + 24 + i * 20))
                y += 100
            if state.goal:
                ui.text(surf, state.goal, (x, panel.bottom - 26), settings.COLOR_HILITE)
        else:
            if not state.items:
                ui.text(surf, "The bag is empty.", (x, y), settings.COLOR_DIM)
            for item_id, count in state.items.items():
                item = data.items()[item_id]
                ui.text(surf, item["name"], (x, y))
                ui.text(surf, f"x{count}", (x + 170, y), align="right")
                ui.text(surf, item["desc"], (x + 190, y), settings.COLOR_DIM)
                y += 24
