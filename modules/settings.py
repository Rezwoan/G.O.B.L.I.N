"""All user-tunable options in one file, state/settings.json. The control panel writes it, the bot re-reads it every cycle (changes apply live).
Unknown keys are dropped, values are coerced to the default's type and clamped, so a hand-edited or old file can never crash the bot."""
import json
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "state" / "settings.json"

DEFAULTS = {
    # what to do
    "goal": "walls",            # walls | fill | upgrade
    "upgrade_name": "",         # for goal=upgrade
    "then_walls": True,         # after an upgrade/fill goal, go on with walls
    # which bases to attack
    "min_gold": 0, "min_elixir": 0, "min_dark": 0, "min_total": 600_000, "max_next": 3,
    # which storages count (spend/stop decisions) and when
    "storage_gold": True, "storage_elixir": True, "storage_dark": False,
    "storage_rule": "any",      # any | all of the ticked storages
    "spend_at": 85,             # % of the storage estimate at which walls are upgraded
    "min_reserve": 0,           # gold the walls/upgrades must leave untouched (searches cost gold)
    # clan
    "request_cc": True,         # request Clan Castle troops after each attack
    # village
    "collect": False,           # tap the collectors' bubbles before each attack
    "wall_max_level": 20,       # walls are upgraded up to this level and no further
    # battle
    "speed4x": True, "hero_abilities": True, "hero_delay": 3, "use_spells": True, "use_siege": True,
    "reward_first": "dark",     # dark | elixir | gold | none (the mid-battle 'Pick a Reward!' banner)
    # runtime
    "max_attacks": 1000, "max_hours": 12, "max_fails": 6,
    "break_every": 0, "break_minutes": 5,           # a pause after every N attacks (0 = never)
    "active_from": "", "active_to": "",             # HH:MM window; both empty = always
}
CHOICES = {"goal": ("walls", "fill", "upgrade"), "storage_rule": ("any", "all"), "reward_first": ("dark", "elixir", "gold", "none")}
RANGES = {"spend_at": (10, 100), "max_next": (0, 200), "hero_delay": (0, 30), "max_attacks": (1, 100_000), "max_hours": (0, 720),
          "max_fails": (1, 20), "wall_max_level": (1, 40), "break_every": (0, 1000), "break_minutes": (1, 240), "min_reserve": (0, 10**9)}


def _hhmm(s):
    try:
        h, m = str(s).split(":")
        return f"{int(h) % 24:02d}:{int(m) % 60:02d}"
    except ValueError:
        return ""


def clean(d):
    out = dict(DEFAULTS)
    for k, default in DEFAULTS.items():
        if k not in d:
            continue
        v = d[k]
        try:
            if isinstance(default, bool):
                v = v if isinstance(v, bool) else str(v).lower() in ("1", "true", "yes", "on")
            elif isinstance(default, int):
                v = int(float(v))
            else:
                v = str(v).strip()
        except (TypeError, ValueError):
            continue
        if k in CHOICES and v not in CHOICES[k]:
            continue
        if k in RANGES:
            v = min(max(v, RANGES[k][0]), RANGES[k][1])
        elif isinstance(default, int) and not isinstance(default, bool):
            v = max(v, 0)
        if k in ("active_from", "active_to"):
            v = _hhmm(v) if v else ""
        out[k] = v
    return out


def load():
    try:
        return clean(json.loads(PATH.read_text()))
    except (OSError, ValueError):
        return dict(DEFAULTS)


def save(d):
    PATH.parent.mkdir(exist_ok=True)
    PATH.write_text(json.dumps(clean(d), indent=1))
    return load()


def goals(s):
    """The goal list the farm loop runs, from the settings: [] when the settings ask for nothing."""
    if s["goal"] == "upgrade":
        if not s["upgrade_name"]:
            return []
        g = ["upgrade:" + s["upgrade_name"]]
    else:
        g = [s["goal"]]
    return g + (["walls"] if s["then_walls"] and s["goal"] != "walls" else [])


def in_active_hours(s, now):
    """True when `now` (a time.struct_time or datetime) is inside the HH:MM window (midnight-crossing windows work); empty window = always."""
    a, b = s["active_from"], s["active_to"]
    if not a or not b:
        return True
    cur = f"{now.hour:02d}:{now.minute:02d}"
    return a <= cur < b if a <= b else (cur >= a or cur < b)
