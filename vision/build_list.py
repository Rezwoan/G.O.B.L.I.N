"""Build panel ("Buildings & Heroes") list reader: rows = name, upgrade time, cost, currency. OCR + the colour of the cost icon.
Conservative: a row whose cost does not parse strictly is dropped (never guessed)."""
import re

import cv2
import numpy as np

from vision import ocr

PANEL = (1410, 60, 1920, 960)  # x0,y0,x1,y1 of the scrolling list
_NUM = re.compile(ocr._NUM)
_TIME = re.compile(r"(\d+d)?\s*(\d+[hн]|\d+m)?", re.I)


def currency_of(patch):
    """gold / elixir / dark / None from a BGR patch of a coin-drop icon; median BGR measured live: gold (45,185,235), elixir (205,60,170), dark (80,60,77)."""
    b, g, r = np.median(patch.reshape(-1, 3).astype(int), axis=0)
    if r > 190 and g > 150 and b < 110:
        return "gold"
    if b > 150 and r > 140 and g < 110:
        return "elixir"
    if max(b, g, r) < 110:
        return "dark"
    return None


def _currency(frame, cy):
    """Currency of the cost line at full-res y=cy (icon at the right edge of the row)."""
    return currency_of(frame[max(cy - 8, 0):cy + 8, 1892:1908])


def read_rows(frame):
    """[{'name','cost','currency','y'}] for every readable upgrade row, y = full-res tap row (between name and cost lines)."""
    x0, y0, x1, y1 = PANEL
    h = y1 - y0
    lines = [(t.strip(), y0 + y * h, x) for t, c, y, x in ocr.read_text(frame[y0:y1, x0:x1]) if c > 0.5]
    out = []
    for t, y, x in lines:
        t2 = re.sub(r"\s*[€•(©g@0$]\s*$", "", t) if not _NUM.fullmatch(t) else t  # the coin icon after a cost is read as a stray glyph
        if x < 0.7 or not _NUM.fullmatch(t2) or len(re.sub(r"\D", "", t2)) < 5:
            continue
        names = [(abs(y - ny), n) for n, ny, nx in lines if nx < 0.7 and 0 < y - ny < 70 and re.search(r"[A-Za-z]{3}", n) and not _NUM.fullmatch(n)]
        if not names:
            continue
        cy = int(y)
        out.append({"name": min(names)[1], "cost": int(re.sub(r"\D", "", t2)), "currency": _currency(frame, cy), "y": cy - 20})
    return out
