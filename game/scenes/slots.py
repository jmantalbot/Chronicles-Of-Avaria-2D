"""The save slots: saving from the pause menu, and continuing from the title screen."""
from datetime import datetime

from game import data, save, settings
from game.engine import ui
from game.engine.app import Scene

ROW = 62


class Slots(Scene):
    transparent = True

    def __init__(self, app, saving=False):
        super().__init__(app)
        self.saving = saving
        self.menu = ui.Menu(range(save.SLOTS))
        self.asking = None  # the menu that asks before writing over a save
        self.note = ""
        self.look()

    def look(self):
        """Read every slot: a state, None if it is empty, or "damaged". And when each was saved."""
        self.states = []
        self.times = [datetime.fromtimestamp(p.stat().st_mtime) if p.exists() else None
                      for p in map(save.path, range(save.SLOTS))]
        for slot in range(save.SLOTS):
            try:
                self.states.append(save.read(slot))
            except ValueError:
                self.states.append("damaged")

    def update(self, dt):
        slot = self.menu.index
        if self.asking:
            choice = self.asking.update(self.input)
            if choice is not None:
                self.asking = None
            if choice == 1:
                self.write(slot)
            return
        choice = self.menu.update(self.input)
        if choice == -1:
            self.app.pop()
        elif choice is None:
            return
        elif self.saving and self.states[slot] is None:
            self.write(slot)
        elif self.saving:
            self.asking = ui.Menu(["Keep it", "Save over it"])
        elif self.states[slot] not in (None, "damaged"):
            from game.scenes.overworld import Overworld  # avoid an import cycle
            self.app.state = self.states[slot]
            self.app.replace_all(Overworld(self.app))

    def write(self, slot):
        try:
            save.write(slot, self.app.state)
            self.note = "Saved."
        except OSError:
            self.note = "That could not be saved."
        self.look()

    def draw(self, surf):
        box = ui.box(surf, (60, 40, settings.VIEW_W - 120, 58 + ROW * save.SLOTS))
        ui.text(surf, "Save" if self.saving else "Continue", (box.x + 18, box.y + 12), settings.COLOR_HILITE)
        ui.text(surf, self.note, (box.right - 18, box.y + 12), align="right")
        for slot, state in enumerate(self.states):
            x, y = box.x + 40, box.y + 42 + slot * ROW
            if slot == self.menu.index:
                ui.cursor(surf, x - 20, y)
            if state is None:
                ui.text(surf, "Empty", (x, y), settings.COLOR_DIM)
            elif state == "damaged":
                ui.text(surf, "This save can't be read.", (x, y), settings.COLOR_BAD)
            else:
                ui.text(surf, data.map_data(state.map_id)["name"], (x, y))
                ui.text(surf, f"Lv {state.party[0].level}", (x + 236, y))
                when = f"{self.times[slot]:%d %b, %H:%M}"
                ui.text(surf, when, (box.right - 18, y), settings.COLOR_DIM, align="right")
                ui.text(surf, state.goal, (x, y + 22), settings.COLOR_DIM)
        if self.asking:
            ask = ui.box(surf, (box.right - 190, box.bottom - 72, 182, 64))
            self.asking.draw(surf, ask.x + 14, ask.y + 14)
