"""Home-village vision: ready-to-collect bubbles."""
from pathlib import Path

import cv2
import numpy as np

from . import match

_T = Path(__file__).resolve().parent.parent / "templates" / "home"
VILLAGE = (175, 175, 1700, 940)  # bubbles float over buildings; the HUD around it is not collectable
KINDS = ("gold", "elixir", "dark")
NO_TAP = ((1560, 175, 1700, 400), (175, 780, 260, 940))  # gems/shield "+" buttons and the Battle button's corner: a bubble tap must never land there
_cache = {}


def _tpl(kind):
    if kind not in _cache:
        c = cv2.imread(str(_T / f"bubble_{kind}.png"))
        _cache[kind] = (cv2.cvtColor(c, cv2.COLOR_BGR2GRAY), c.reshape(-1, 3).mean(0))
    return _cache[kind]


def bubbles(frame, thr=0.8, colour_tol=35):
    """{'gold'|'elixir'|'dark': [(x, y), ...]} centres of collect bubbles. Gray shape match, then the patch's mean colour must match the
    template's, because the pink and black drops look alike in gray (elixir template alone fired on dark bubbles at 0.82)."""
    g = match.prep(frame)
    out = {}
    for k in KINDS:
        gray, mean = _tpl(k)
        h, w = gray.shape
        hits = []
        for _, (cx, cy) in match.find_all(g, gray, VILLAGE, thr):
            patch = frame[cy - h // 2:cy - h // 2 + h, cx - w // 2:cx - w // 2 + w]
            if np.abs(patch.reshape(-1, 3).mean(0) - mean).max() <= colour_tol and not any(a <= cx <= c and b <= cy <= d for a, b, c, d in NO_TAP):
                hits.append((cx, cy))
        out[k] = hits
    return out


GROUND = (200, 200, 1550, 700)  # where tapping empty grass is safe: inside the village, above the selection bar, clear of the HUD


def empty_ground(frame, win=41, max_std=10.0, ground=None):
    """Centre (x, y) of the most uniform all-grass window (tapping it deselects a building without selecting anything), or None.
    Looks at the village only; a hit area can still extend past a sprite, so the caller re-checks the screen after the tap."""
    x0, y0, x1, y1 = ground or GROUND
    v = frame[y0:y1, x0:x1]
    hsv = cv2.cvtColor(v, cv2.COLOR_BGR2HSV)
    # grass measured: hue 35-36, saturation ~155. A green BUTTON is lighter and less saturated (the 216-gem one: hue 44, sat 110)
    grass = ((hsv[..., 0] > 30) & (hsv[..., 0] < 42) & (hsv[..., 1] > 125) & (hsv[..., 2] > 110)).astype(np.float32)
    g = cv2.cvtColor(v, cv2.COLOR_BGR2GRAY).astype(np.float32)
    k = (win, win)
    mean, sq = cv2.boxFilter(g, -1, k), cv2.boxFilter(g * g, -1, k)
    std = np.sqrt(np.maximum(sq - mean * mean, 0))
    std[cv2.boxFilter(grass, -1, k) < 0.98] = 1e9  # the whole window must be grass colour
    # and grass is grainy (mean |Laplacian| 10-20 measured) while buttons and panels are smooth (the gem button's best window: 0.6)
    std[cv2.boxFilter(np.abs(cv2.Laplacian(g, cv2.CV_32F)), -1, k) < 4.0] = 1e9
    y, x = np.unravel_index(np.argmin(std), std.shape)
    return (x0 + int(x), y0 + int(y)) if std[y, x] <= max_std else None


def thumb(frame):
    """96x54 gray thumbnail for cheap 'did the picture change' checks (idle village animation ~1.2, a pan/zoom is far above 3)."""
    return cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (96, 54), interpolation=cv2.INTER_AREA).astype("float32")
