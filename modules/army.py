"""Change the CURRENT army (Edit Army, never Saved Recipes) to a requested composition.
  set_army(dev, troops={"Electro Dragon": 11, "Minion": 11}, spells={"Rage Spell": 5, "Freeze Spell": 1}, siege={"Stone Slammer": 2, "Battle Blimp": 1})
Per kind: leave edit mode, trash the block (confirm Okay), open its drawer, scroll to each unit's icon (templates/units/index.json, built by
tools/unit_library), tap the card once per unit. Result is verified with the home counters (vision.ocr.read_army). Names are fuzzy-matched."""
import difflib
import json
import time
from pathlib import Path

from engine import nav
from vision import match, ocr, screens

UNITS = Path(__file__).resolve().parent.parent / "templates" / "units"
STATE = Path(__file__).resolve().parent.parent / "state" / "army.json"  # what we last built: names in drawer order (the attack reads it to name the bar's cards)
DRAWER = (0, 630, 1920, 1075)  # siege icons are 372 px tall
# default (unscrolled) My Army layout, full-res
BLOCK = {"troops": (1350, 363), "spells": (1160, 630), "siege": (1698, 633)}
TRASH = {"troops": (1855, 252), "spells": (1467, 520), "siege": (1854, 520)}
OKAY, EDIT_ARMY, BATTLE_BTN, EXIT_EDIT = (1167, 693), (150, 1020), (125, 965), (1854, 97)


def current():
    """{'troops': [...], 'spells': [...], 'siege': [...]} as last set by set_army ({} if never set)."""
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def index():
    return json.loads((UNITS / "index.json").read_text())


def resolve(kind, text):
    """Closest known unit name of `kind` for free text ('e drag' is not guessed: only close spellings match); None if nothing is close."""
    names = {v["name"].lower(): v for k, v in index().items() if v["kind"] == kind}
    alias = {"electro dragon": ["edrag", "e-drag", "e drag", "electro"], "stone slammer": ["stone siammer", "slammer"], "battle blimp": ["blimp"]}
    t = text.strip().lower()
    for real, al in alias.items():
        if t in al and real in names:
            t = real
    if kind == "spells" and t + " spell" in names:
        t += " spell"
    hit = difflib.get_close_matches(t, list(names), n=1, cutoff=0.75)
    return names[hit[0]] if hit else None


def open_army(dev):
    if not nav.settle_home(dev):
        return False
    if nav.go(dev, BATTLE_BTN, {"battle_menu"}, src={"home"}) != "battle_menu":
        return False
    return nav.go(dev, EDIT_ARMY, {"army_review"}, src={"battle_menu"}) == "army_review"


def _exit_edit(dev):
    """Back to the plain My Army view. The edit layout scrolls the panel (the tab row leaves the screen), so it classifies as army_edit or
    None; one tap at the panel's X position leaves edit mode there, but on the plain view it would CLOSE the panel: hence the state check."""
    s = screens.classify(dev.frame())
    if s == "army_review":
        return True
    if s not in (None, "army_edit"):
        return False
    dev.tap(*EXIT_EDIT)
    return nav.wait_for(dev, {"army_review"}, 4) == "army_review"


def removing(frame):
    """True while the "Remove troops/spells/...?" confirmation is open: the only dialog the army editor may answer Okay to."""
    return any("remove" in s.lower() for s, _, _, _ in ocr.read_text(frame[290:370, 640:1280]))



def clear(dev, kind):
    """Trash the whole block of `kind` (troops / spells / siege) and confirm."""
    if not _exit_edit(dev):
        return False
    dev.tap(*TRASH[kind])
    time.sleep(1.0)
    if not removing(dev.frame()):  # an empty block shows no dialog; anything else there gets no Okay
        return True
    dev.tap(*OKAY)
    time.sleep(1.2)
    return True


def open_drawer(dev, kind):
    if not _exit_edit(dev):
        return False
    dev.tap(*BLOCK[kind])
    time.sleep(1.5)
    return True


def _locate(dev, entry, thr=0.75):
    tpl = match.load(str(UNITS / entry["icon"]))
    h = match.find(match.prep(dev.frame()), tpl, DRAWER, thr)
    if not h:
        return None
    h = (h[0], h[1])
    return h[1]  # find() returns (score, template centre)


def add(dev, kind, entry, n):
    """Scroll the open drawer from its start until the unit's icon is visible, then tap it n times. Returns taps sent."""
    for _ in range(4):
        dev.swipe(500, 870, 1700, 870, 500)
        time.sleep(0.5)
    for _page in range(10):
        pos = _locate(dev, entry)
        if pos:
            for _ in range(n):
                dev.tap(*pos)
                time.sleep(0.25)
            return n
        before = dev.frame()[DRAWER[1]:, :].astype(int)
        dev.swipe(1500, 870, 500, 870, 700)
        time.sleep(1.0)
        if abs(dev.frame()[DRAWER[1]:, :].astype(int) - before).mean() < 3:
            break
    return 0


def set_army(dev, troops=None, spells=None, siege=None, log=print):
    """Rebuild the requested blocks (a block that is None is left alone). Returns {'ok', 'counters', 'problems'}."""
    problems = []
    if not open_army(dev):
        return {"ok": False, "problems": ["could not open Edit Army"]}
    for kind, want in (("troops", troops), ("spells", spells), ("siege", siege)):
        if want is None:
            continue
        resolved = {}
        for text, n in want.items():
            e = resolve(kind, text)
            if e is None:
                problems.append(f"unknown {kind[:-1]} {text!r}")
            else:
                resolved[e["name"]] = (e, n)
        if problems:
            return {"ok": False, "problems": problems}  # nothing is changed for a block whose names we do not know
        log(f"{kind}: clearing, then {[(k, v[1]) for k, v in resolved.items()]}")
        if not (clear(dev, kind) and open_drawer(dev, kind)):
            return {"ok": False, "problems": problems + [f"could not edit {kind}: unexpected screen {screens.classify(dev.frame())}"]}
        for name, (e, n) in resolved.items():
            sent = add(dev, kind, e, n)
            log(f"  {name} x{n}: {'tapped' if sent else 'NOT FOUND in the drawer'}")
            if not sent:
                problems.append(f"{name} not found")
        _exit_edit(dev)
    nav.settle_home(dev)
    from modules import home
    c = home.army_status(dev)
    if not problems:
        STATE.parent.mkdir(exist_ok=True)
        state = current()
        for kind, want in (("troops", troops), ("spells", spells), ("siege", siege)):
            if want is not None:
                named = {resolve(kind, n)["name"]: c for n, c in want.items()}
                state[kind] = list(named)
                state.setdefault("want", {})[kind] = named  # with counts: the farm loads this again at the start of a run
        STATE.write_text(json.dumps(state))
    return {"ok": not problems and bool(c), "counters": c, "problems": problems}
