"""Interrupt/recovery table, checked every tick before any module acts. Unknown screen -> not handled here (stop+log)."""
from collections import namedtuple
from pathlib import Path
from vision import match

# roi: where the template may appear (frame pixels). tap: offset from the matched template's centre, so the tap follows the match.
Rule = namedtuple("Rule", "name template roi tap")
_TPL = Path(__file__).resolve().parent.parent / "templates" / "errors"
RULES = [
    # "Anyone there? You have been disconnected due to inactivity." -> RELOAD GAME (title centre (639,449), button (607,642))
    Rule("inactivity", _TPL / "inactivity_title.png", (485, 402, 795, 496), (-33, 193)),  # roi = template box + 20 px margin
]
_loaded = {}


def check(frame):
    """(rule, (tap_x, tap_y)) for the first interrupt on screen, else None."""
    gray = match.prep(frame)
    for r in RULES:
        if r.template not in _loaded:
            _loaded[r.template] = match.load(str(r.template))
        hit = match.find(gray, _loaded[r.template], r.roi)
        if hit:
            (cx, cy) = hit[1]
            return r, (cx + r.tap[0], cy + r.tap[1])
    return None


def recover(dev, frame):
    """Tap the fix for a known interrupt. True if one was handled."""
    hit = check(frame)
    if hit:
        dev.tap(*hit[1])
    return hit is not None
