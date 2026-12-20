"""Upgrade walls in bulk. Walls upgrade instantly, need no builder, and cost the same in gold or elixir (checked live 2026-12-19: Wall L19->20 = 10M each).
Flow (all from the Build panel): filter Gold + Cost Min so the wall rows sit near the top -> tap the 'Wall x N' row (selects N walls of that level)
-> Upgrade More -> Add Wall (+10 / +1) until the count is what we can pay -> pay button -> 'Upgrade Walls ... for X Gold?' -> Okay.
Never taps the third pay button (event Rocks). Every step is read back (title count, button cost, dialog text, resource drop) before the next."""
import json
import re
import time
from pathlib import Path

import cv2

from engine import nav
from modules import settings, upgrade
from vision import build_list, ocr, screens

FILTER_BTN = (1462, 33)
F_BTN = {"gold": (805, 258), "elixir": (1080, 258), "cost_max": (805, 700), "cost_min": (1080, 700)}
MORE = (906, 742)  # 'Upgrade More' on the selection bar while the build panel is open
ADD10, ADD1 = (700, 805), (906, 805)
PAY = {"gold": (492, 945), "elixir": (700, 945)}  # the 3rd button (906,945) pays with event Rocks: never tapped
OKAY = (1167, 693)
TITLE_BOX = (420, 590, 1000, 650)  # 'Wall (Level 19)x 2'
DIALOG_BOX = (520, 420, 1400, 540)
_WALL = re.compile(r"^w[a-z]ll\b", re.I)


def _num(text):
    d = re.sub(r"\D", "", text)
    return int(d) if d else None


def _active(frame, xy):
    x, y = xy
    return frame[y - 30:y + 30, x - 110:x - 70].reshape(-1, 3).mean(0)[1] > 140  # lit buttons are yellow (G channel ~170), idle ones brown (~92)


POPUP_TITLE = (680, 145, 900, 200)  # 'Resource' heading of the filter popup
SORT_TITLE = (680, 600, 880, 640)  # its 'Sorting' heading


def _popup_open(dev):
    f = dev.frame()  # both headings: nothing else has them in these two places
    return all(word in " ".join(t for t, c, _, _ in ocr.read_text(f[y0:y1, x0:x1])).lower() for word, (x0, y0, x1, y1) in (("resourc", POPUP_TITLE), ("sorting", SORT_TITLE)))


def _toggle_popup(dev, want_open):
    for _ in range(2):
        if _popup_open(dev) == want_open:
            return True
        dev.tap(*FILTER_BTN)
        for _ in range(8):  # wait for it rather than tap again: a second tap would undo a slow first one
            time.sleep(0.6)
            if _popup_open(dev) == want_open:
                return True
    return False


def _filter_tap(dev, key):
    """Tap a filter button only while the popup is verifiably open: the same spots are the gems "+" and Shop cards without it.
    (The popup dims the screen, so it does not classify as build_menu: its own headings are the evidence.)"""
    if not _popup_open(dev):
        return False
    dev.tap(*F_BTN[key])
    time.sleep(0.6)
    return True


def set_filter(dev, want):
    """Make the build panel's filter match `want` = {'gold': bool, 'elixir': bool, 'cost_min': bool} (cost_max is the opposite of cost_min).
    Taps only when the build panel is the screen and the filter popup is verifiably open; returns False (popup closed again) otherwise."""
    if not _popup_open(dev) and screens.classify(dev.frame()) != "build_menu":
        return False
    try:
        if not _toggle_popup(dev, True):
            return False
        for _ in range(2):  # tap what differs, read the buttons back, repeat once
            f = dev.frame()
            for key in ("gold", "elixir"):
                if _active(f, F_BTN[key]) != want[key] and not _filter_tap(dev, key):
                    return False
            f = dev.frame()
            if _active(f, F_BTN["cost_min"]) != want["cost_min"] and not _filter_tap(dev, "cost_min" if want["cost_min"] else "cost_max"):
                return False
            f = dev.frame()
            if all(_active(f, F_BTN[k]) == want[k] for k in ("gold", "elixir")) and _active(f, F_BTN["cost_min"]) == want["cost_min"]:
                return True
        return False
    finally:
        _toggle_popup(dev, False)  # a popup left open blocks every later screen


DEFAULT_FILTER = {"gold": False, "elixir": False, "cost_min": False}
WALL_FILTER = {"gold": True, "elixir": False, "cost_min": True}


def to_top(dev):
    for _ in range(4):
        upgrade.scroll(dev, 1650, 250, 1650, 800, 400)
    time.sleep(1.5)  # the list keeps gliding after a swipe: reading before it rests returns half-scrolled rows


def _read(dev, reads=3):
    """stable_rows once, then re-read: OCR drops a row now and then (seen live: 'Wall x 16' missing on one read); the union by (cost, y) is the page."""
    rows = {(r["cost"], round(r["y"] / 15)): r for r in upgrade.stable_rows(dev)}
    for _ in range(reads - 1):
        time.sleep(0.3)
        for r in upgrade.stable_rows(dev, tries=2):
            rows.setdefault((r["cost"], round(r["y"] / 15)), r)
    return list(rows.values())


def wall_rows(dev, pages=3):
    """Wall rows [{'count','cost','y'}] of the (already filtered) list, cheapest first. [] when none are left.
    self-check: `dev`-independent attribute wall_rows.seen = how many rows of any kind were read (0 = the list was not readable)."""
    try:
        last = min((r["cost"] for r in json.loads(PROGRESS.read_text())["rows"]), default=0)
    except (OSError, ValueError, KeyError):
        last = 0
    out = []
    wall_rows.seen = 0
    for _scan in range(2):
        to_top(dev)
        for _ in range(pages):
            frame = dev.frame()
            for r in _read(dev):
                wall_rows.seen += 1
                if _WALL.match(r["name"].strip()) and r["currency"]:
                    m = re.search(r"x\s*(\d+)", r["name"])
                    out.append({"count": int(m.group(1)) if m else 1, "cost": r["cost"], "y": r["y"], "level": _level(frame, r["y"])})
            upgrade.scroll(dev, *upgrade.LIST_SWIPE)
            time.sleep(1.0)
        # the cheapest level of last time is gone: used up, or the OCR dropped its row (seen live). Look once more before skipping it
        if not last or (out and min(r["cost"] for r in out) <= last):
            break
    seen, uniq = set(), []
    for r in sorted(out, key=lambda r: r["cost"]):
        if (r["count"], r["cost"]) not in seen:
            seen.add((r["count"], r["cost"])); uniq.append(r)
    top = settings.load()["wall_max_level"]
    # a target level above the limit is not ours to upgrade; dearer means higher, so a row cheaper than an allowed one is a misread badge
    allowed = max((r["cost"] for r in uniq if r["level"] and r["level"] <= top), default=0)
    return [r for r in uniq if r["level"] is None or r["level"] <= top or r["cost"] < allowed]


PROGRESS = Path(__file__).resolve().parent.parent / "state" / "walls.json"


def _level(frame, y):
    """Target level printed on the row's icon (bottom-left badge), or None when unreadable."""
    c = cv2.resize(frame[y + 10:y + 60, 1405:1475], None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    for t, _, _, _ in ocr.read_text(c):
        if t.strip().isdigit():
            return int(t.strip())
    return None


def save_progress(rows):
    """What is left to upgrade, for the panel: state/walls.json = {'t', 'rows': [{'count','cost','level'}]} (empty rows = all walls maxed)."""
    PROGRESS.parent.mkdir(exist_ok=True)
    PROGRESS.write_text(json.dumps({"t": time.time(), "rows": [{k: r.get(k) for k in ("count", "cost", "level")} for r in rows]}))


def tap_row(dev, count, cost, pages=3, log=print):
    """Scroll to the top and walk down until the wall row of this cost is on screen, then tap it (the y of an earlier read is stale after
    scrolling). The cost names the level; the 'x N' count only breaks a tie, because OCR reads it less reliably."""
    seen = []
    for attempt in range(2):
        to_top(dev)
        for _ in range(pages):
            rows = [r for r in _read(dev, 2) if _WALL.match(r["name"].strip()) and r["cost"] == cost]
            seen += [r["name"] for r in rows]
            if rows:
                best = next((r for r in rows if re.search(rf"x\s*{count}\b", r["name"])), rows[0])
                dev.tap(upgrade.ROW_X, best["y"] + 20)
                return True
            upgrade.scroll(dev, *upgrade.LIST_SWIPE)
            time.sleep(1.0)
    log(f"wall row for {cost:,} not found again (seen {seen})")
    return False


def escape_selection(dev):
    """Leave wall (multi-)selection when nothing else knows the screen (the 'Add Wall' bar is not a classified state): pinch out, tap uniform
    grass ABOVE the action bar (y < 560; the bar's pay buttons sit lower and a stray tap there would spend), then the normal way home."""
    from vision import home as vhome
    _close_busy(dev)
    if _dialog_up(dev):  # a confirm dialog is open: Cancel it first (Okay would pay)
        dev.tap(*CANCEL)
        time.sleep(1.0)
    for _ in range(3):
        dev.pinch(960, 540, 450, 120)
        time.sleep(0.9)
    f = dev.frame()
    if screens.classify(f) not in ("build_menu", "building_selected", "home"):  # an unknown popup may be a gem offer: tap nothing on it
        return nav.to_home(dev, max_steps=8)
    pt = vhome.empty_ground(f, ground=(200, 200, 1550, 560))
    if pt:
        dev.tap(*pt)
        time.sleep(1.0)
    return nav.to_home(dev, max_steps=8)


BAR = (150, 640, 1400, 1080)  # where the selection bar's buttons are (it is centred in the space left of the build panel)


def bar_buttons(dev):
    """Centres of the selection bar's buttons, found by their labels (the layout changes with the wall count):
    more (Upgrade More), remove, add10 / add1 (Add Wall, left one is +10 when two), gold / elixir / rocks (the three 'Upgrade' pay buttons in
    reading order: gold, elixir, event rocks - rocks is never returned)."""
    f = dev.frame()
    x0, y0, x1, y1 = BAR
    items = [(t.lower().strip(), x0 + cx * (x1 - x0), y0 + cy * (y1 - y0)) for t, _, cy, cx in ocr.read_text(f[y0:y1, x0:x1])]
    out = {}
    more = [i for i in items if "more" in i[0]]
    if more:
        out["more"] = (int(more[0][1]), int(more[0][2]) - 60)
    rem = [i for i in items if i[0].startswith("remove")]
    if rem:
        out["remove"] = (int(rem[0][1]), int(rem[0][2]))
    adds = sorted((i for i in items if i[0].startswith("add")), key=lambda i: i[1])
    if len(adds) == 1:
        out["add1"] = (int(adds[0][1]), int(adds[0][2]) - 40)
    elif len(adds) >= 2:
        out["add10"], out["add1"] = [(int(i[1]), int(i[2]) - 40) for i in adds[:2]]
    ups = sorted((i for i in items if i[0].startswith("upgrad") and "more" not in i[0]), key=lambda i: (round(i[2] / 60), i[1]))
    if "more" in out:  # normal bar: the 'Upgrade' of 'Upgrade More' is one of the lines found above
        ups = [i for i in ups if abs(i[1] - out["more"][0]) > 40 or i[2] > out["more"][1] + 100]
    if len(ups) >= 3:
        out["gold"] = (int(ups[-3][1]), int(ups[-3][2]) - 45)
        out["elixir"] = (int(ups[-2][1]), int(ups[-2][2]) - 45)
    return out


def _text(dev, box, scale=1, line=0):
    x0, y0, x1, y1 = box
    img = dev.frame()[y0:y1, x0:x1]
    if scale != 1:
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    return " ".join(t for t, c, _, _ in ocr.read_text(img, line))


def _dialog_up(dev):
    """True while the 'Upgrade Walls' confirm dialog is open: the only screen where Cancel/Okay mean what we think."""
    return "upgrade walls" in _text(dev, (560, 300, 1360, 380), line=8).lower()


def _close_busy(dev):
    """Close the 'All builders are busy!' gem offer by its red X (never its button). True when it was open."""
    if screens.classify(dev.frame()) != "builders_busy":
        return False
    dev.tap(*nav.CLOSE["builders_busy"])
    time.sleep(1.0)
    return True


CANCEL = (747, 693)  # the confirm dialog's Cancel (Okay is the button next to it)


def _price_box(xy):
    """Where a pay button prints its cost, relative to the button (the buttons move with the number of walls)."""
    x, y = xy
    return x - 85, y - 82, x + 75, y - 44


def price_white(frame, xy):
    """True only when the price is printed white. The game prints it RED when the resources do not cover it, and tapping such a button opens
    a GEM offer; this needs no digit reading."""
    x0, y0, x1, y1 = _price_box(xy)
    hsv = cv2.cvtColor(frame[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    red = (((h < 8) | (h > 170)) & (s > 80) & (v > 150)).sum()
    return int(red) < 100 and int(((s < 40) & (v > 225)).sum()) > 400


def _pay_total(dev, xy):
    """The total printed on the pay button at xy, read up to 4 times (small text: the OCR misses it now and then); None if it never reads."""
    for k in range(4):
        v = _num(_text(dev, _price_box(xy), scale=3 if k % 2 == 0 else 2, line=8))
        if v:
            return v
        time.sleep(0.4)
    return None


def refuse_to_pay(dev, xy, total, have):
    """Why the pay button at xy must NOT be tapped for `total` with `have` resources, or None when it is safe to."""
    if not price_white(dev.frame(), xy):
        return "not paying: the price on the button is not white (not affordable)"
    shown = _pay_total(dev, xy)
    if shown != total:
        return f"not paying: the button shows {shown}, wanted {total}"
    if have < total:
        return f"not paying: {total} is more than the {have} we have"
    return None


# the one-wall confirm screen: title, the price on its Confirm button, the resource icon beside it, the button itself
ONE_TITLE, ONE_PRICE, ONE_ICON, ONE_CONFIRM = (600, 45, 1400, 105), (1205, 938, 1420, 982), (1450, 953, 1470, 973), (1345, 940)


def refuse_single(frame, total, cur):
    """Why 'Upgrade Wall to Level N?' (a single wall gets this screen, not 'Upgrade Walls') must NOT be confirmed, or None."""
    read = lambda box: " ".join(t for t, c, _, _ in ocr.read_text(frame[box[1]:box[3], box[0]:box[2]], line=8))
    m = re.search(r"upgrade\s+w\w{2,3}\s+to\s+le\w{2,3}\s*(\d+)", read(ONE_TITLE).lower())
    if not m or int(m[1]) > settings.load()["wall_max_level"]:
        return f"not confirming: the title is {read(ONE_TITLE)!r}"
    if _num(read(ONE_PRICE)) != total:
        return f"not confirming: the button shows {read(ONE_PRICE)!r}, wanted {total}"
    x0, y0, x1, y1 = ONE_ICON
    if build_list.currency_of(frame[y0:y1, x0:x1]) != cur:
        return f"not confirming: the price is not in {cur}"
    x0, y0, x1, y1 = ONE_PRICE
    hsv = cv2.cvtColor(frame[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    if (((h < 8) | (h > 170)) & (s > 80) & (v > 150)).sum() >= 100:
        return "not confirming: the price is red (not affordable)"
    return None


# the selection bar's title, "Wall (Level 18)"; OCR reads 'Wali' and 'Lever' now and then. \b keeps "Wizard Tower (Level" out
SELECTED_WALL = re.compile(r"\bw\w{2,3}\s*\(\s*le\w{2,3}")


def upgrade_batch(dev, log=print, reserve=0, only=None):
    """One batch: the cheapest wall row `only` (a currency; None = either) can pay for, as many walls of it as that resource allows. Starts and ends on `home`.
    Returns {'ok', 'done'?, 'upgraded', 'spent', 'need'?, 'why'?}; done=True means no wall row is left (all walls maxed)."""
    f = dev.frame()
    res = ocr.read_resources(f)
    if not res:
        return {"ok": False, "upgraded": 0, "why": "could not read resources"}
    res["gold"] = max(res["gold"] - reserve, 0)  # `reserve` gold stays untouched (searches cost gold)
    if not upgrade.open_build(dev):
        return {"ok": False, "upgraded": 0, "why": "could not open the build panel"}
    try:
        if not set_filter(dev, WALL_FILTER):
            return {"ok": False, "upgraded": 0, "why": "could not set the build-panel filter"}
        rows = wall_rows(dev)
        if not rows:
            # 'all walls maxed' needs positive evidence: a readable list (other rows seen) on two scans, never just an empty read
            again = wall_rows(dev)
            if not again and wall_rows.seen >= 3:
                save_progress([])
                return {"ok": True, "done": True, "upgraded": 0, "spent": 0}
            return {"ok": False, "upgraded": 0, "why": f"no wall rows read ({wall_rows.seen} other rows seen): not concluding that walls are maxed"}
        save_progress(rows)
        log(f"wall rows: {rows}; gold {res['gold']:,} elixir {res['elixir']:,}")
        best = None  # (walls, row, currency): the cheapest row first, the currency with the most walls payable
        for r in rows:
            n, cur = max(((min(r["count"], res[c] // r["cost"]), c) for c in ((only,) if only else ("gold", "elixir"))), key=lambda t: t[0])
            if n >= 1:
                best = (n, r, cur)
                break
        if not best:
            return {"ok": True, "upgraded": 0, "spent": 0, "need": rows[0]["cost"]}
        n, r, cur = best
        before = res[cur]
        found = tap_row(dev, r["count"], r["cost"], log=log)  # (the selection bar is not a classified state while the panel is open, so read its title instead)
        time.sleep(2.0)
        title = _text(dev, TITLE_BOX, line=8).strip().lower()
        if not found or not SELECTED_WALL.search(title):
            escape_selection(dev)
            return {"ok": False, "upgraded": 0, "why": f"row tap did not select walls (row found: {found}, title {title!r})"}
        b = bar_buttons(dev)
        if "more" not in b:
            escape_selection(dev)
            return {"ok": False, "upgraded": 0, "why": f"no 'Upgrade More' button found ({sorted(b)})"}
        dev.tap(*b["more"])
        time.sleep(1.2)
        count = 1  # the selection starts at one wall
        for _ in range(40):
            if count >= n:
                break
            b = bar_buttons(dev)  # the bar changes shape with the number of walls left to add (no +10 below 11, pay buttons move): look again every tap
            if n - count >= 10 and "add10" in b:
                dev.tap(*b["add10"]); count += 10
            elif "add1" in b:
                dev.tap(*b["add1"]); count += 1
            else:
                break
            time.sleep(0.4)
        b = bar_buttons(dev)
        if count != n or cur not in b:
            escape_selection(dev)
            return {"ok": False, "upgraded": 0, "why": f"could not set {n} walls (reached {count}); buttons {sorted(b)}"}
        # the pay tap is the dangerous one (an unaffordable price opens a gem offer): white price, the exact total, and resources that cover it.
        # `before` is the home-screen reading (reserve already taken off): with the build panel open the HUD bars move and cannot be read
        why = refuse_to_pay(dev, b[cur], n * r["cost"], before)
        if why:
            escape_selection(dev)
            return {"ok": False, "upgraded": 0, "why": why}
        dev.tap(*b[cur])
        time.sleep(1.5)
        if n == 1 and screens.classify(dev.frame()) == "upgrade_dialog":
            why = refuse_single(dev.frame(), r["cost"], cur)
            if why:
                escape_selection(dev)
                return {"ok": False, "upgraded": 0, "why": why}
            dev.tap(*ONE_CONFIRM)
        else:
            text = _text(dev, DIALOG_BOX)
            if not _dialog_up(dev) or _num(text) != n * r["cost"] or cur not in text.lower():
                if _dialog_up(dev):
                    dev.tap(*CANCEL)
                    time.sleep(0.8)
                escape_selection(dev)
                return {"ok": False, "upgraded": 0, "why": f"confirm dialog says {text!r}"}
            dev.tap(*OKAY)
        time.sleep(3.0)
        if _close_busy(dev):
            escape_selection(dev)
            return {"ok": True, "upgraded": 0, "spent": 0, "blocked": BLOCKED}
    finally:
        nav.to_home(dev, max_steps=8)
    # back on the build panel's filter default so upgrade.start (which scrolls the whole list) sees every row again
    if upgrade.open_build(dev):
        set_filter(dev, DEFAULT_FILTER)
        nav.to_home(dev, max_steps=8)
    for _ in range(5):  # the numbers count down for a moment after a purchase
        after = ocr.read_resources(dev.frame()).get(cur)
        if after is not None and before - after >= n * r["cost"] * 0.9:
            break
        time.sleep(1.0)
    ok = after is not None and before - after >= n * r["cost"] * 0.9
    if ok:  # said only once the resources really dropped
        log(f"upgraded {n} walls for {n * r['cost']:,} {cur}")
    return {"ok": ok, "upgraded": n if ok else 0, "cost": r["cost"], "spent": before - after if after is not None else None, **({} if ok else {"why": f"{cur} {before} -> {after}"})}


BLOCKED = "no free builder (wall upgrades need one)"


def builders_free(dev):
    """Free builders from the home HUD, or None when unreadable."""
    for _ in range(3):
        b = ocr.read_builders(dev.frame()).get("builders")
        if b:
            return b[0]
        time.sleep(0.8)
    return None


def upgrade_round(dev, log=print, reserve=0):
    """The user's rule: take ONE wall level and upgrade as many of it as one resource can pay for, then do the same with the other resource
    (the richer one first). Returns the summed result: {'ok', 'done'?, 'upgraded', 'spent', 'need'?, 'why'?}."""
    res = ocr.read_resources(dev.frame())
    if not res:
        return {"ok": False, "upgraded": 0, "why": "could not read resources"}
    free = builders_free(dev)
    if free is None:
        return {"ok": False, "upgraded": 0, "why": "could not read the builder counter"}
    if free < 1:  # with none free the game answers a wall upgrade with a GEM offer: do not even open the list
        return {"ok": True, "upgraded": 0, "spent": 0, "blocked": BLOCKED}
    out = {"ok": True, "upgraded": 0, "spent": 0}
    for cur in sorted(("gold", "elixir"), key=lambda c: -res[c]):
        left = res[cur] - (reserve if cur == "gold" else 0)
        while left >= 1_000_000:  # the cheapest wall level costs more than this only when almost done: the batch reports 'need'
            r = upgrade_batch(dev, log, reserve, only=cur)
            out["upgraded"] += r.get("upgraded", 0)
            out["spent"] += r.get("spent") or 0
            if r.get("done"):
                return {**out, "done": True}
            if r.get("blocked"):
                return {**out, "blocked": r["blocked"]}
            if not r.get("ok"):
                return {**out, "ok": False, "why": r.get("why")}
            if "need" in r:
                out["need"] = min(out.get("need", r["need"]), r["need"])
            if not r.get("upgraded"):
                break
            left -= r["spent"]  # a level ran out with money left: the next level up takes it (never dearer than what is left)
            if left < r["cost"]:
                break
    return out
