"""JSON save slots stored in the saves/ folder."""
import json, os, shutil, threading, time
DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "saves")
SLOTS = 3


class Damaged(ValueError):
    """The save file exists but cannot be read."""


def _path(slot):
    if slot not in range(SLOTS):
        raise ValueError("bad slot")
    return os.path.join(DIR, f"slot{slot}.json")


def load(slot):
    try:
        with open(_path(slot), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return None
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise Damaged(f"Save slot {slot + 1} is damaged and cannot be opened. Start a new career in it: "
                      "the damaged file is kept next to it as a backup.")


def save(slot, player):
    os.makedirs(DIR, exist_ok=True)
    path = _path(slot)
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                json.load(f)
        except (json.JSONDecodeError, UnicodeDecodeError):      # never silently overwrite a damaged file
            shutil.copy2(path, path.replace(".json", f".damaged-{int(time.time())}.json"))
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"   # a unique name per writer
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(player, f, indent=1)
        os.replace(tmp, path)                                   # atomic write, no half-saved files
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def delete(slot):
    try:
        os.remove(_path(slot))
    except FileNotFoundError:
        pass
