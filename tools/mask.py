"""Black out private text in frames BEFORE they are committed: python -m tools.mask <frame>... (rewrites in place).
 - top-left account block (player/clan name) x<470,y<175, skipped for files named battle_menu*/army_review* (their anchors live there, the panel already covers it)
 - the clan-name label floating over a Clan Castle (own and opponent's), found by its white glyph shape at several zooms
 - fixed boxes in OPPONENT_LABEL for the scouting screen
Needs captures/clan_label.png (git-ignored: it contains the name itself). Cut it once: python -m tools.mask --cut <frame> x0 y0 x1 y1"""
import sys
from pathlib import Path
import cv2
import numpy as np

LABEL = Path("captures/clan_label.png")


def _glyphs(img):
    return (cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) > 225).astype(np.float32)


VILLAGE = (175, 175, 1700, 940)  # labels float over buildings; the HUD around it is full of other white text


def find_labels(frame, thr=0.8):
    """Boxes (x0,y0,x1,y1) of clan-name labels, any zoom 0.6x-1.6x, best hit per location."""
    t0 = _glyphs(cv2.imread(str(LABEL)))
    vx0, vy0, vx1, vy1 = VILLAGE
    g = _glyphs(frame)[vy0:vy1, vx0:vx1]
    boxes = []
    for s in np.arange(0.6, 1.65, 0.1):
        t = cv2.resize(t0, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        if t.shape[0] < 8 or t.shape[1] < 20 or t.sum() < 20:
            continue
        r = cv2.matchTemplate(g, t, cv2.TM_CCORR_NORMED)
        for y, x in zip(*np.where(r > thr)):
            boxes.append((r[y, x], x + vx0, y + vy0, x + vx0 + t.shape[1], y + vy0 + t.shape[0]))
    out = []
    for sc, x0, y0, x1, y1 in sorted(boxes, reverse=True):  # non-max suppression
        if all(abs(x0 - a) > 30 or abs(y0 - b) > 15 for _, a, b, _, _ in out):
            out.append((sc, x0, y0, x1, y1))
    return [(x0 - 6, y0 - 6, x1 + 6, y1 + 6) for _, x0, y0, x1, y1 in out]


OPPONENT_LABEL = (790, 565, 870, 600)  # battle_scout: the opponent's castle label at the usual scouting camera


def mask(frame, name=""):
    f = frame.copy()
    if name.startswith(("battle_scout", "nav_0021", "nav_0022")):
        f[:98, :470] = 0  # opponent name + clan only; the loot panel below (y>=100) is what the OCR test needs
    elif not name.startswith(("battle_menu", "army_review", "army_attack")):
        f[:175, :470] = 0
    for x0, y0, x1, y1 in find_labels(f):
        f[max(y0, 0):y1, max(x0, 0):x1] = 0
    if name.startswith(("inactivity", "build_menu")):  # dimmed/panelled frames: label too faint for the glyph match, same camera spot
        f[535:575, 385:470] = 0
    if name.startswith(("battle_scout", "nav_0021", "nav_0022")):
        x0, y0, x1, y1 = OPPONENT_LABEL; f[y0:y1, x0:x1] = 0
    return f


if __name__ == "__main__":
    if sys.argv[1] == "--cut":
        p, x0, y0, x1, y1 = sys.argv[2], *map(int, sys.argv[3:7])
        LABEL.parent.mkdir(exist_ok=True); cv2.imwrite(str(LABEL), cv2.imread(p)[y0:y1, x0:x1]); sys.exit()
    for p in sys.argv[1:]:
        im = cv2.imread(p)
        n = len(find_labels(im))
        cv2.imwrite(p, mask(im, Path(p).name), [cv2.IMWRITE_JPEG_QUALITY, 92] if p.endswith(".jpg") else [])
        print(p, "clan labels masked:", n)
