"""Army bar at the bottom of the battle screen: one slot per card, located by the saturated header band; a card is 'empty' once its
header turns grey (x0). The xN badge is NOT read: stylised glyphs made OCR unreliable (measured 4/10), and the bot only needs 'deploy until grey'.
Only the visible part of the bar: it scrolls (arrow at the right edge)."""
import cv2
import numpy as np

from vision import match

HEAD = (932, 946)  # y band of the coloured card header
TAP_Y = 990


def _sat(frame, x0, x1):
    return cv2.cvtColor(frame[HEAD[0]:HEAD[1], max(x0, 0):x1], cv2.COLOR_BGR2HSV)[:, :, 1].mean(axis=0)


def slots(frame):
    """Card centres (x) left to right for every card that still has units."""
    sat = _sat(frame, 0, 1920) > 90
    runs, s = [], None
    for x, v in enumerate(np.append(sat, False)):
        if v and s is None:
            s = x
        elif not v and s is not None:
            if 55 <= x - s <= 140:
                runs.append((s, x))
            s = None
    cs = []
    for a, b in runs:
        if b - a > 85:  # wide run = card + its arrow badge: anchor on the right edge
            cs.append(b - 52)
        elif a < 1130:  # troop block: header starts ~2 px inside the card
            cs.append(a + 50)
        else:  # heroes: the header band starts ~40 px inside the card (measured: run starts 1374/1491/1607, centres 1385/1500/1617)
            cs.append(a + 10)
    return [_snap(c) for c in cs]


def _snap(c):
    """The first block of cards sits on a fixed grid (first card centre 74, pitch 116); header detection jitters +-35 px between captures,
    so snap to the grid there. Past x=1130 the groups (siege, heroes, spells) have gaps and keep their detected centre."""
    g = 74 + 116 * round((c - 74) / 116)
    if c <= 1130:
        return g if abs(c - g) <= 45 else c
    h = 1385 + 116.7 * round((c - 1385) / 116.7)  # heroes sit on their own grid (first centre 1385)
    return int(h) if c >= 1330 and abs(c - h) <= 50 else c


def empty(frame, cx):
    """True when the card at cx has turned grey (all deployed). Relies on the header band being coloured while units remain."""
    return float(_sat(frame, cx - 30, cx + 30).mean()) < 60


HERO_GRID = (1385, 1501, 1618, 1735)


def heroes(xs):
    """Hero card centres from the detected slots: the ones on the hero grid, plus the grid positions the header band missed
    (the 4th hero's header is not always saturated enough). shortcut: assumes 4 hero cards when at least 2 are seen."""
    seen = [x for x in xs if 1330 <= x <= 1790]
    return list(HERO_GRID) if len(seen) >= 2 else seen


def cards(frame):
    """Card centres left to right for a bar that fits on screen (<= ~13 cards, centred): the top-edge band y=930 gives the bright cards;
    dark cards (heroes) are missing there, so a gap that is a multiple of the card pitch is filled evenly. Measured on the electro-dragon
    army: 11 cards, filled positions within 11 px of the real centres."""
    hsv = cv2.cvtColor(frame[930:931], cv2.COLOR_BGR2HSV)[0]
    m = (hsv[:, 1] > 70) & (hsv[:, 2] > 140)
    cs, s = [], None
    for x, v in enumerate(np.append(m, False)):
        if v and s is None:
            s = x
        elif not v and s is not None:
            if x - s >= 55:
                cs.append(x - 49 if x - s < 90 else (s + x) // 2)  # a partial run (the clan-castle shield covers the card's left corner) is anchored on its right edge; cards are ~98 wide
            s = None
    out = []
    for i, c in enumerate(cs):
        if i:
            d = c - cs[i - 1]
            n = round(d / 118)
            out.extend(int(cs[i - 1] + d * k / n) for k in range(1, n)) if n > 1 else None
        out.append(c)
    return out


_CC = []


def is_cc(frame, cx):
    """True when the card carries the clan-castle shield: top-left on spell cards (cc_badge), lower left on the siege card (cc_shield)."""
    if not _CC:
        from pathlib import Path
        d = Path(__file__).resolve().parent.parent / "templates" / "battle"
        _CC.extend(match.load(str(d / n)) for n in ("cc_badge.png", "cc_shield.png"))
    g = match.prep(frame)
    return any(match.find(g, tpl, (cx - 62, 915, cx - 8, 1040), 0.8) for tpl in _CC)


def has_count(frame, cx):
    """True when the card shows an 'xN' count (white text, top-right); false for heroes and single siege machines."""
    return int((frame[922:946, cx + 8:cx + 48].min(axis=2) > 225).sum()) > 80


def siege_empty(frame, cx):
    """True when the siege card shows the big white '!'. NOT 'empty': the clan castle machine shows it before it is deployed and then deploys fine
    (live, 2026-12-19); the real 'Your <machine> is empty!' is only a toast after selecting a machine that is not built. Kept as a card marker only."""
    return int((frame[945:1015, cx - 14:cx + 14].min(axis=2) > 235).sum()) > 400


def layout(frame, n_troops, n_spells):
    """The bar as [(cx, kind)] with kind in troop / siege / hero / spell / cc_spell. The bar is centred, so positions are found by cards().
    Order in the bar is fixed: troops, siege, heroes, spells, clan-castle spells; n_troops/n_spells = our own troop/spell card counts
    (what modules/army.py set). Cards without a count form the hero run: its last 4 are heroes, anything before it is a single siege machine.
    shortcut: assumes 4 hero cards (an hero in upgrade would shift the split) and that clan-castle troops/siege are not counted in n_troops."""
    xs = cards(frame)
    cc = {x: is_cc(frame, x) for x in xs}
    cnt = {x: has_count(frame, x) for x in xs}
    i = next((k for k, x in enumerate(xs) if not cnt[x]), len(xs))  # first count-less card
    j = i
    while j < len(xs) and not cnt[xs[j]]:
        j += 1
    run = xs[i:j]
    heroes = run[-4:]
    out = []
    mine = 0
    for x in xs[:i]:  # count cards before the hero run: our troops, then siege with a count (x2), clan-castle cards are siege/troops of the castle
        if cc[x]:
            out.append((x, "siege"))
        else:
            out.append((x, "troop" if mine < n_troops else "siege"))
            mine += 1
    out += [(x, "siege") for x in run[:-4]]
    out += [(x, "hero") for x in heroes]
    sp = 0
    for x in xs[j:]:
        out.append((x, "cc_spell" if cc[x] or sp >= n_spells else "spell"))
        sp += 0 if cc[x] else 1
    return sorted(out)
