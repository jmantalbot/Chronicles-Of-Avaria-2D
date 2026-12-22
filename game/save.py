"""Save files: one JSON file per slot in saves/. What goes in one is GameState.to_dict."""
import json
import os

from game import data, settings
from game.state import GameState

SLOTS = 3


def path(slot):
    return settings.SAVES / f"slot_{slot + 1}.json"


def write(slot, state):
    """Written beside the old file and then swapped in, so a crash can't leave half a save."""
    target = path(slot)
    target.parent.mkdir(exist_ok=True)
    draft = target.with_suffix(".tmp")
    draft.write_text(json.dumps(state.to_dict(), ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(draft, target)


def read(slot):
    """The saved state, or None if the slot is empty. Raises ValueError if the file can't be used."""
    if not path(slot).exists():
        return None
    try:
        state = GameState.from_dict(json.loads(path(slot).read_text(encoding="utf-8")))
        # these raise if something the save mentions is gone from data/
        data.map_data(state.map_id)
        [data.items()[i] for i in state.items]
        [state.party[0], *(c.look for c in state.companions)]
        return state
    except (LookupError, TypeError, AttributeError, OSError) as e:
        raise ValueError(f"{path(slot)} can't be read") from e
