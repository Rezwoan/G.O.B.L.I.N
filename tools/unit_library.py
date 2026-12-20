"""Build templates/units/index.json: every unit/spell/siege card in the Edit Army drawer with its name (read from the card's info dialog)
and an icon crop. Run with the Edit Army drawer of the wanted kind OPEN (tap a card of that kind first):
  python -m tools.unit_library troops|spells|siege
Safety: only the blue info badge and the dialog's close X are tapped (never the dialog's Upgrade buttons); stops if a screen is not army_edit."""
import json
import re
import sys
import time
from pathlib import Path

import cv2

from device.scrcpy import Scrcpy
from vision import match, ocr, screens

ROOT = Path(__file__).resolve().parent.parent / "templates" / "units"
INFO = match.load(str(Path(__file__).resolve().parent.parent / "templates" / "screens" / "drawer_info_btn.png"))
TITLE_BOX = (420, 35, 1500, 115)
CLOSE_X = (1695, 82)
DRAWER = (0, 640, 1920, 1010)


INFO_SIEGE = match.load(str(Path(__file__).resolve().parent.parent / "templates" / "screens" / "drawer_info_btn_siege.png"))


def info_buttons(frame, kind="troops"):
    g = match.prep(frame)
    return sorted((c for _, c in match.find_all(g, INFO_SIEGE if kind == "siege" else INFO, DRAWER, 0.7)), key=lambda c: (c[0], c[1]))


def read_info(sc):
    """(name, level, text lines) from the open info dialog."""
    f = sc.frame()
    x0, y0, x1, y1 = TITLE_BOX
    title = " ".join(t for t, c, _, _ in ocr.read_text(f[y0:y1, x0:x1]))
    title = re.sub(r"^\s*Upgrading\s+", "", title, flags=re.I)  # a unit being researched reads "Upgrading X to Level N"
    title = re.sub(r"\s+to\s+Level", " Level", title, flags=re.I)
    m = re.search(r"(.+?)\s+Level\s*(\d+)", title, re.I)
    lines = [t for t, c, y, x in ocr.read_text(f[120:480, 880:1740]) if c > 0.5]
    # the title font mixes cases ("LigHtNing"), so normalise
    fix = {"Siammer": "Slammer", "Cione": "Clone"}  # recurring OCR typos of the title font
    name = " ".join(fix.get(w, w) for w in m.group(1).strip().lower().title().split()) if m else None
    return (name, int(m.group(2)), lines) if m else (None, None, lines)


def scan(sc, kind):
    ROOT.mkdir(parents=True, exist_ok=True)
    idx_path = ROOT / "index.json"
    index = json.loads(idx_path.read_text()) if idx_path.exists() else {}
    for _ in range(4):
        sc.swipe(500, 870, 1700, 870, 500)
        time.sleep(0.6)
    while True:
        f = sc.frame()
        found = 0
        btns = info_buttons(f, kind)
        print("page buttons:", btns, flush=True)
        for (x, y) in btns:
            card = f[max(y - 30, 0):y + (342 if kind == 'siege' else 142), max(x - (279 if kind == 'siege' else 152), 0):x + 30]  # siege cards are larger
            sc.tap(x, y)
            time.sleep(1.3)
            name, level, lines = read_info(sc)
            sc.tap(*CLOSE_X)
            time.sleep(0.9)
            back = sc.frame()[DRAWER[1]:, :].astype(int)  # the drawer must look like before the dialog (it is not classifiable while the panel is scrolled)
            if abs(back - f[DRAWER[1]:, :].astype(int)).mean() > 12:
                print("dialog did not close, stopping"); return index
            if not name:
                print("unreadable/locked info at", (x, y), lines[:1]); continue
            key = f"{kind}/{name}"
            print("   read", name, level, "(known)" if key in index else "", flush=True)
            if key in index:  # known name: refresh its icon (coloured cards match better than the greyed ones cut while the army was full)
                cv2.imwrite(str(ROOT / index[key]["icon"]), card)
                continue
            found += 1
            icon = f"{kind}_{re.sub(r'[^a-z0-9]+', '_', name.lower())}.png"
            cv2.imwrite(str(ROOT / icon), card)
            index[key] = {"kind": kind, "name": name, "level": level, "icon": icon, "info": lines[:12]}
            print(f"  {key} L{level}", flush=True)
            idx_path.write_text(json.dumps(index, indent=1))
        pre = sc.frame()[DRAWER[1]:, :].astype(int)  # taken right before the swipe (the card animations of the dialogs above made `f` unreliable)
        sc.swipe(1500, 870, 500, 870, 700)
        time.sleep(1.0)
        if abs(sc.frame()[DRAWER[1]:, :].astype(int) - pre).mean() < 6:  # the drawer did not move: end of the list
            break
    return index


if __name__ == "__main__":
    sc = Scrcpy().start(control=True)
    time.sleep(0.4)
    ocr.warm_up()
    idx = scan(sc, sys.argv[1])
    print(len(idx), "entries")
    sc.stop()
