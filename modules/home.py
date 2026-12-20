"""Home village actions. Every action checks the screen is `home` first and again after every tap or pinch
(unknown or other screen -> stop and report, never keep tapping old coordinates)."""
import time

from vision import home as vhome
from vision import ocr, screens


def collect_all(dev, settle=1.0):
    """One tap on one bubble per resource type collects every bubble of that type (verified live). Each kind's spot is taken from a
    fresh frame. Returns {'ok', 'collected': {kind: (before, after)}, 'resources'}; ok=False (and `why`) when not on `home`, the
    screen left home after a tap, or a tapped kind did not clear."""
    out = {"ok": False, "collected": {}, "resources": {}}
    frame = dev.frame()
    if screens.classify(frame) != "home":
        return {**out, "why": "not home"}
    ok = True
    for kind in vhome.KINDS:
        spots = vhome.bubbles(frame)[kind]
        if not spots:
            continue
        dev.tap(*spots[0])
        time.sleep(settle)
        frame = dev.frame()
        if screens.classify(frame) != "home":
            return {**out, "why": f"left home after tapping {kind}"}
        after = len(vhome.bubbles(frame)[kind])
        out["collected"][kind] = (len(spots), after)
        ok &= after == 0
    return {"ok": ok, "collected": out["collected"], "resources": ocr.read_resources(frame)}


def zoom_out(dev, max_pinches=5, settle=0.9, same=3.0):
    """Pinch out until TWO pinches in a row change nothing (= the game's minimum zoom, the canonical camera the bubble templates were
    cut at; one unchanged pinch could be a dropped gesture). Re-checks `home` after every pinch. Returns pinches used, or None if not
    on home / never settled."""
    prev, still = dev.frame(), 0
    if screens.classify(prev) != "home":
        return None
    for i in range(1, max_pinches + 1):
        dev.pinch(960, 540, 450, 120)
        time.sleep(settle)
        cur = dev.frame()
        if screens.classify(cur) != "home":
            return None
        still = still + 1 if abs(vhome.thumb(cur) - vhome.thumb(prev)).mean() < same else 0
        if still == 2:
            return i
        prev = cur
    return None


BATTLE_BTN, EDIT_ARMY = (125, 965), (150, 1020)


def army_status(dev):
    """Open Battle -> Edit Army, read the capacity counters, then ALWAYS close back to `home` (nav.to_home). Returns the read_army dict,
    or None if a screen was not the expected one (the caller logs; the game is still brought home when it can be)."""
    from engine import nav
    st = None
    if screens.classify(dev.frame()) == "home" and nav.go(dev, BATTLE_BTN, {"battle_menu"}, src={"home"}) == "battle_menu" \
            and nav.go(dev, EDIT_ARMY, {"army_review"}, src={"battle_menu"}) == "army_review":
        for _ in range(4):  # the panel is still animating the moment it is classified: retry until all 5 counters are read
            time.sleep(0.4)
            st = ocr.read_army(dev.frame())
            if len(st) == 5:
                break
    nav.to_home(dev)  # army X -> battle menu -> outside tap -> home, via the verified CLOSE table
    return st


def tick(dev, army=False):
    """One pass over the home village: zoom to the canonical camera, collect, read resources/builders (and the army when asked).
    Never raises on an unexpected screen: returns {'ok': False, 'why': ...} so the caller can stop and log."""
    from engine import nav
    t0 = time.time()
    if screens.classify(dev.frame()) != "home" and not nav.to_home(dev):
        return {"ok": False, "why": "not on home and could not close to home (unknown or battle screen)"}
    z = zoom_out(dev)
    if z is None:
        return {"ok": False, "why": "zoom_out failed (not home or never settled)"}
    c = collect_all(dev)
    f = dev.frame()
    rep = {"ok": c["ok"], "zoom_pinches": z, "collected": c["collected"], "resources": ocr.read_resources(f), "builders": ocr.read_builders(f)}
    if "why" in c:
        rep["why"] = c["why"]
    if army:
        rep["army"] = army_status(dev)
        rep["ok"] = bool(rep["ok"] and rep["army"] and screens.classify(dev.frame()) == "home")
    rep["seconds"] = round(time.time() - t0, 1)
    return rep
