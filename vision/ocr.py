"""OCR: Apple Vision on macOS, RapidOCR (ONNX) on Windows and Linux; GOBLIN_OCR=apple|rapid forces one. Pure functions of a frame."""
import os
import re
import sys
import unicodedata
from pathlib import Path

import cv2
import numpy as np

BARS = (1480, 20, 1920, 300)  # x0,y0,x1,y1: gold, elixir, dark elixir, gems, shield rows
_ZERO = cv2.imread(str(Path(__file__).parents[1] / "templates" / "hud_zero.png"), cv2.IMREAD_GRAYSCALE)  # white-pixel mask of the digit


ENGINE = os.environ.get("GOBLIN_OCR") or ("apple" if sys.platform == "darwin" else "rapid")
_RAPID = []


def read_text(img, line=0):
    """[(text, confidence, centre_y_fraction_from_top, centre_x_fraction)] for every text line in a BGR image.
    line=N: the crop is ONE line of text; RapidOCR then skips its detector (far more exact) with N px of padding. Apple Vision ignores it."""
    return _apple(img) if ENGINE == "apple" else _rapid(img, line)


def _rapid(img, line=0):
    if not _RAPID:
        import logging
        from rapidocr import RapidOCR
        logging.getLogger("RapidOCR").setLevel(logging.ERROR)
        _RAPID.append(RapidOCR(params={"Global.log_level": "error"}))
    pad, k = line or 24, 2 if max(img.shape[:2]) < 1300 else 1  # small crops read better enlarged; the detector misses lines touching an edge
    big = cv2.resize(cv2.copyMakeBorder(img, pad, pad, pad, pad, cv2.BORDER_REPLICATE), None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    r = _RAPID[0](big, use_det=not line, use_cls=not line, use_rec=True)  # always all three: the library remembers the last call's
    if r.txts is None:
        return []
    h, w = img.shape[:2]
    if line:
        return [(_as_vision(t), float(c), 0.5, 0.5) for t, c in zip(r.txts, r.scores) if t]
    return [(_as_vision(t), float(c), (float(b[:, 1].mean()) / k - pad) / h, (float(b[:, 0].mean()) / k - pad) / w) for b, t, c in zip(r.boxes, r.txts, r.scores)]


def _as_vision(t):
    """RapidOCR's text the way the callers' patterns expect it: the game's "1" comes out as I or l ("11" as n), thousands gaps are dropped."""
    t = "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))
    if re.fullmatch(r"(?i)u+p+g*de", t):  # the outlined "Upgrade" button label loses its middle
        t = "Upgrade"
    if re.fullmatch(r"\s*[\dIl|nu]+\s*/\s*[\dIl|nu]+\s*", t):  # a counter such as 11/11
        t = re.sub(r"[nu]", "11", re.sub(r"[Il|]", "1", t.strip()))
    return f"{int(t):,}".replace(",", " ") if re.fullmatch(r"[1-9]\d{3,}", t) else t


def _apple(img):  # accurate mode: 28 ms, fast mode misreads digits
    import Foundation, Vision  # lazy: macOS only
    png = cv2.imencode(".png", img)[1]
    h = Vision.VNImageRequestHandler.alloc().initWithData_options_(Foundation.NSData.dataWithBytes_length_(png.tobytes(), len(png)), None)
    r = Vision.VNRecognizeTextRequest.alloc().init()
    r.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    r.setUsesLanguageCorrection_(False)
    h.performRequests_error_([r], None)
    out = []
    for o in r.results() or []:
        c = o.topCandidates_(1)[0]
        bb = o.boundingBox()  # normalised, origin bottom-left
        out.append((c.string(), c.confidence(), 1 - (bb.origin.y + bb.size.height / 2), bb.origin.x + bb.size.width / 2))
    return out


_RES_ROWS = {"gold": 0.14, "elixir": 0.40, "dark": 0.66, "gems": 0.94}  # row centres as a fraction of the BARS box height


def _is_zero(frame, row):
    """An empty storage shows a lone "0", which Vision does not report at all: match its white glyph, with nothing written to its left."""
    y = BARS[1] + int(_RES_ROWS[row] * (BARS[3] - BARS[1]))
    white = (frame[y - 22:y + 22, 1740:1840].min(axis=2) > 225).astype(np.uint8) * 255
    _, score, _, (x, _y) = cv2.minMaxLoc(cv2.matchTemplate(white, _ZERO, cv2.TM_CCOEFF_NORMED))
    return bool(score > 0.8 and not white[:, max(x - 45, 0):x].any())


def _reread(frame, row):
    """One row alone, zoomed: the whole-bar pass now and then reads a digit as a letter ('11 909 S16' for 516)."""
    y = BARS[1] + int(_RES_ROWS[row] * (BARS[3] - BARS[1]))
    crop = cv2.resize(frame[y - 24:y + 24, 1590:1835], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    return _number(" ".join(t for t, c, _, x in sorted(read_text(crop), key=lambda r: r[3]) if c > 0.5))


def _number(text):
    text = text.strip(" -.,")  # the bar's fill edge reads as a leading '-'
    if re.fullmatch(r"\d{1,3}(?:[ .,-]?\d{3})*", text):  # a gap is sometimes not reported ('241735'); the gems '+' button is skipped
        return int(re.sub(r"\D", "", text))
    return None


def read_resources(frame):
    """{'gold','elixir','dark','gems'} ints from the home HUD, each assigned by its ROW POSITION. Gold, elixir and dark are required;
    gems is optional (its glyphs are sometimes unreadable over bright terrain: 'O5S'). Home village only. A row that does not parse is
    absent, never guessed. Fragments in one row are joined left to right: the bar's fill edge can split one number into two OCR lines
    ('9 715' + '445' read as 9,715 once: found live)."""
    x0, y0, x1, y1 = BARS
    rows = {}
    for text, conf, y, x in read_text(frame[y0:y1, x0:x1]):
        k = min(_RES_ROWS, key=lambda r: abs(_RES_ROWS[r] - y))
        if abs(_RES_ROWS[k] - y) < 0.1 and conf > 0.5:
            rows.setdefault(k, []).append((x, text.strip()))
    out = {k: v for k, frags in rows.items() if (v := _number(" ".join(t for _, t in sorted(frags)))) is not None}
    for k in ("gold", "elixir", "dark"):
        if k not in out:
            v = 0 if k not in rows and _is_zero(frame, k) else _reread(frame, k)
            if v is not None:
                out[k] = v
    return out if {"gold", "elixir", "dark"} <= set(out) else {}  # only meaningful on the home village (callers check `home` first)


BUILDERS = (1680, 790, 1920, 880)  # the "2/6  0/1" counters above the Build button: builders free/total, lab free/total


def read_builders(frame):
    """{'builders': (free, total), 'lab': (free, total)} from the home HUD, {} if not readable."""
    x0, y0, x1, y1 = BUILDERS
    text = " ".join(t for t, c, _, x in sorted(read_text(frame[y0:y1, x0:x1]), key=lambda r: r[3]) if c > 0.5)  # one line or two
    m = re.fullmatch(r"\s*(\d+)\s*/\s*(\d+)\s+(\d+)\s*/\s*(\d+)\s*", text)
    if not m:
        return {}
    a, b, c, d = map(int, m.groups())
    return {"builders": (a, b), "lab": (c, d)} if a <= b and c <= d else {}  # more free than there are = a misread


def warm_up():
    """The first Vision call loads its model (28 s measured); call once at start so the first real read is fast."""
    read_text(np.zeros((64, 256, 3), np.uint8))


# My Army screen (Battle -> Edit Army) capacity counters "cur/max"; boxes from nav_0015 (full-res)
ARMY = {"heroes": (30, 220, 160, 270), "troops": (820, 225, 1010, 275), "spells": (820, 495, 960, 545), "siege": (1560, 495, 1650, 545)}
ARMY_CC = (820, 780, 1320, 830)  # Clan Castle row: troops, spells, siege


def read_army(frame):
    """{'heroes','troops','spells','siege'}: (cur, max) from the My Army screen, plus 'cc': [(cur,max) x3 troops/spells/siege]; keys missing if unreadable."""
    out = {}
    for k, (x0, y0, x1, y1) in ARMY.items():
        for text, conf, _, _ in read_text(frame[y0:y1, x0:x1], line=16):
            m = re.fullmatch(r"\D*(\d+)\s*/\s*(\d+)", text.strip())  # the siege row's icon is read as a stray non-digit glyph before the number
            if m and conf > 0.5 and int(m[1]) <= int(m[2]):
                out[k] = (int(m[1]), int(m[2]))
                break
    x0, y0, x1, y1 = ARMY_CC
    cc = [(int(m[1]), int(m[2])) for t, c, _, _ in sorted(read_text(frame[y0:y1, x0:x1]), key=lambda r: r[3]) if c > 0.5 for m in [re.fullmatch(r"\D*(\d+)\s*/\s*(\d+)", t.strip())] if m and int(m[1]) <= int(m[2])]
    if len(cc) == 3:
        out["cc"] = cc
    return out


LOOT = (90, 130, 275, 310)  # scouting screen "Loot Available": gold, elixir, dark numbers (the 2x event icons sit to the right of this box)


_LOOT_ROWS = {"gold": 0.14, "elixir": 0.47, "dark": 0.81}  # row centres as a fraction of the LOOT box height (full-res y 155, 215, 275)
_NUM = r"\d{1,3}[ .,-]?\d{3}(?:[ .,-]\d{3})*|\d{1,3}"  # only the first thousands gap may be missing ("1088 806"); a dropped digit fails


def read_loot(frame):
    """{'gold','elixir','dark'?}: loot on offer on the scouting screen. Each number is assigned by its ROW POSITION (never by order), so a
    missing row cannot shift the others; gold and elixir are required, dark is absent on bases without it. {} if unreadable."""
    x0, y0, x1, y1 = LOOT
    out = {}
    for t, c, y, _ in read_text(frame[y0:y1, x0:x1]):
        t = t.strip()
        if c > 0.5 and re.fullmatch(_NUM, t):
            k = min(_LOOT_ROWS, key=lambda r: abs(_LOOT_ROWS[r] - y))
            if abs(_LOOT_ROWS[k] - y) < 0.12 and k not in out:
                out[k] = int(re.sub(r"\D", "", t))
    return out if "gold" in out and "elixir" in out else {}
