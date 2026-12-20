"""Start building/hero upgrades from the Build panel. Spends only resources (gold/elixir/dark), never gems, never the Hammer of Building.
Guards: a builder must be free, the cost must be affordable in that currency (an unaffordable row opens a 'buy with gems' dialog),
the dialog's pay button must show exactly the row's cost, and the resource must have dropped afterwards."""
import re
import time

from engine import nav
from vision import build_list, ocr, screens
from vision import home as vhome

BUILD_BTN = (1795, 965)
ROW_X = 1568  # any x on the row's name area opens that row's upgrade dialog
PAY_BTN = (1345, 937)  # the RIGHT confirm button (resource). The LEFT one (1042,937) is the Hammer of Building magic item: never tapped
PAY_BOX = (1195, 877, 1495, 1012)  # where the pay button's cost is printed
LIST_SWIPE = (1650, 800, 1650, 250)
TITLE_BOX = (420, 35, 1500, 115)  # "Upgrade <name> to Level N?"
PAY_COIN = (945, 975, 1440, 1476)  # y0,y1,x0,x1: the resource icon on the pay button


def affordable(rows, res):
    """Rows whose currency is known and covered by the current resources (single upgrades only: ' x N' rows are group upgrades)."""
    return [r for r in rows if r["currency"] and not re.search(r"\bx\s*\d+", r["name"]) and r["cost"] <= res.get({"gold": "gold", "elixir": "elixir", "dark": "dark"}[r["currency"]], 0)]


def scroll(dev, x1, y1, x2, y2, ms=500):
    """One list swipe. A swipe on a still-gliding list can register as a tap and open a row's upgrade dialog (found live): close it (its X, never a
    confirm button) so the next read and tap are on the list again."""
    dev.swipe(x1, y1, x2, y2, ms)
    time.sleep(0.6)
    if screens.classify(dev.frame()) == "upgrade_dialog":
        dev.tap(*nav.CLOSE["upgrade_dialog"])
        time.sleep(1.0)


def stable_rows(dev, tries=8):
    """Read the list only once the panel stopped scrolling (two consecutive panel crops nearly identical)."""
    x0, y0, x1, y1 = build_list.PANEL
    prev = dev.frame()[y0:y1, x0:x1].astype(int)
    for _ in range(tries):
        time.sleep(0.35)
        f = dev.frame()
        cur = f[y0:y1, x0:x1].astype(int)
        if abs(cur - prev).mean() < 1.0:
            return build_list.read_rows(f)
        prev = cur
    return []


def open_build(dev):
    return nav.go(dev, BUILD_BTN, {"build_menu"}, src={"home"}) == "build_menu"


def scan(dev, pages=8):
    """Read every row of the list top to bottom (swipes up between pages); returns rows with 'page' (swipes needed to reach them)."""
    seen, out = set(), []
    for p in range(pages):
        time.sleep(0.8)
        rows = build_list.read_rows(dev.frame())
        new = [r for r in rows if (r["name"], r["cost"]) not in seen]
        if not new and p:
            break
        for r in new:
            seen.add((r["name"], r["cost"])); out.append({**r, "page": p})
        scroll(dev, *LIST_SWIPE)
    return out


def cost_of(dev, name_part):
    """(cost, currency) of the first single row matching `name_part` in the build list, or None. Reads only; ends on home."""
    if screens.classify(dev.frame()) != "home" or not open_build(dev):
        return None
    for _ in range(8):
        scroll(dev, 1650, 250, 1650, 800, 400)
    hit = None
    for _ in range(10):
        time.sleep(0.8)
        for r in stable_rows(dev):
            if r["currency"] and name_part.lower() in r["name"].lower() and not re.search(r"\bx\s*\d+", r["name"]):
                hit = (r["cost"], r["currency"])
                break
        if hit:
            break
        scroll(dev, *LIST_SWIPE)
    nav.to_home(dev)
    return hit


def start(dev, name_part, builders_needed=1):
    """Upgrade the first affordable single row whose name contains `name_part` (case-insensitive). Returns {'ok','why'?,'name','cost'}.
    Always ends back on home when it can."""
    def done(ok, why=None, **kw):
        nav.to_home(dev)
        return {"ok": ok, **({"why": why} if why else {}), **kw}

    f = dev.frame()
    if screens.classify(f) != "home":
        return {"ok": False, "why": "not home"}
    b = ocr.read_builders(f).get("builders")
    if not b or b[0] < builders_needed:
        return {"ok": False, "why": f"no free builder ({b})"}
    res = ocr.read_resources(f)
    if not res or not open_build(dev):
        return {"ok": False, "why": "could not read resources or open the build panel"}
    # scroll to the top, then walk down until the row is on screen
    for _ in range(8):
        scroll(dev, 1650, 250, 1650, 800, 400)
    for _ in range(10):
        rows = affordable(stable_rows(dev), res)
        hit = [r for r in rows if name_part.lower() in r["name"].lower()]
        if hit:
            break
        scroll(dev, *LIST_SWIPE)
    else:
        return done(False, f"no affordable single row matching {name_part!r}")
    r = hit[0]
    before = res[r["currency"]]
    if nav.go(dev, (ROW_X, r["y"] + 20), {"upgrade_dialog"}, timeout=4, src={"build_menu"}) != "upgrade_dialog":
        return done(False, "row tap did not open the upgrade dialog", **r)
    time.sleep(0.8)
    f = dev.frame()
    tx0, ty0, tx1, ty1 = TITLE_BOX
    title = " ".join(t for t, c, _, _ in ocr.read_text(f[ty0:ty1, tx0:tx1])).lower()
    key = re.sub(r"[^a-z]", "", name_part.lower())
    if key not in re.sub(r"[^a-z]", "", title):
        return done(False, f"dialog title {title!r} does not match {name_part!r}", **r)
    y0c, y1c, x0c, x1c = PAY_COIN
    if build_list.currency_of(f[y0c:y1c, x0c:x1c]) != r["currency"]:
        return done(False, "pay button currency does not match the row", **r)
    x0, y0, x1, y1 = PAY_BOX
    shown = [int(re.sub(r"\D", "", t)) for t, c, _, _ in ocr.read_text(f[y0:y1, x0:x1]) if re.fullmatch(r"\d{1,3}(?:[ .,-]\d{3})+|\d{4,}", t.strip())]
    if r["cost"] not in shown:
        return done(False, f"pay button shows {shown}, expected {r['cost']}", **r)
    dev.tap(*PAY_BTN)
    time.sleep(3)
    if not nav.to_home(dev, max_steps=8):  # the camera zooms to the building: get back to the canonical home view before reading numbers
        return {"ok": False, "why": "could not return home after paying", **r}
    time.sleep(0.5)
    after = ocr.read_resources(dev.frame()).get(r["currency"])
    ok = after is not None and before - after >= r["cost"] * 0.9
    return {"ok": ok, **({} if ok else {"why": f"{r['currency']} {before} -> {after}, cost {r['cost']}"}), **r}
