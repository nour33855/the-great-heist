"""The two small json files saved next to the game: sound on/off and the best scores."""
import json
import os

_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_PATH = os.path.join(_DIR, "heist_settings.json")
BEST_PATH = os.path.join(_DIR, "heist_best.json")


def load_sound_setting():
    """Remembers whether the player muted the game last time."""
    try:
        with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
            return bool(json.load(f).get("sound", True))
    except Exception:
        return True


def save_sound_setting(on):
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump({"sound": bool(on)}, f)
    except Exception:
        pass


def load_best():
    try:
        with open(BEST_PATH) as f:
            return json.load(f)
    except Exception:
        return {}


def save_best(best):
    try:
        with open(BEST_PATH, "w") as f:
            json.dump(best, f)
    except Exception:
        pass
