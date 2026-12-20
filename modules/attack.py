"""Deploying troops in a battle. Mechanics measured live: swipe = pans the map (never deploys); a press-and-hold at one point deploys ~6 units/s
until released; a card turns grey when empty. Heroes deploy with one tap on the card + one on the map."""
import re
import time

import cv2

from vision import armybar, match

TAP_Y = armybar.TAP_Y
CFG = None  # the settings in force for the current attack (attack_once reloads state/settings.json)


def cfg():
    global CFG
    if CFG is None:
        from modules import settings
        CFG = settings.load()
    return CFG


NOT_BATTLE = ("home", "battle_result_mp", "inactivity", "rate_dialog", "snack_pack", "snack_reveal", "builders_busy", "request_cooldown")


def over(dev):
    """True when the battle is positively gone (a black frame = the screen rotated, so the game left): deploy, ability and spell taps stop."""
    from vision import screens
    f = dev.frame()
    return not f.any() or screens.classify(f) in NOT_BATTLE


def deploy(dev, cx, pt, max_s=10.0, chunk_ms=600):
    """Select the card at x=cx, then hold at pt in short chunks until the card is grey. True if emptied within max_s."""
    dev.tap(cx, TAP_Y)
    time.sleep(0.25)
    t0 = time.time()
    while time.time() - t0 < max_s and not over(dev):
        dev.swipe(*pt, *pt, chunk_ms)  # same start and end point = a hold
        time.sleep(0.1)
        if armybar.empty(dev.frame(), cx):
            return True
    return False


# ---- full loop: home -> Find a Match -> scout -> (Next)* -> deploy -> result -> home -------------------------------------------------
from engine import nav  # noqa: E402
from vision import ocr, screens  # noqa: E402

BATTLE_BTN, MULTIPLAYER_TAB, FIND_MATCH, ATTACK_BTN, NEXT_BTN = (125, 965), (190, 85), (294, 795), (1695, 960), (1750, 780)
END_BATTLE_BTN = (135, 843)  # on the scout screen only (in battle the same spot is Surrender)
DEPLOY_PTS = [(240, 570), (1660, 500), (600, 230), (1320, 230)]  # tried in this order: left edge, right edge, top-left, top-right
DEPLOY_PT = DEPLOY_PTS[0]
MIN_LOOT = 600_000  # gold + elixir on the scout screen; shortcut: a flat threshold, no per-league tuning or dark elixir weighting
MAX_NEXT = 3  # every Next costs 1,800 gold


def start_search(dev):
    """home -> scout screen. Returns the final state name ('battle_scout' on success)."""
    if nav.go(dev, BATTLE_BTN, {"battle_menu"}, src={"home"}) != "battle_menu":
        return "no battle menu"
    dev.tap(*MULTIPLAYER_TAB)
    time.sleep(0.8)
    if nav.go(dev, FIND_MATCH, {"army_attack"}, src={"battle_menu"}) != "army_attack":  # lands on the Multiplayer tab by default
        return "no army review"
    return nav.go(dev, ATTACK_BTN, {"battle_scout"}, timeout=90, src={"army_attack"}) or "scout timeout"


def criteria(gold=0, elixir=0, dark=0, total=MIN_LOOT, max_next=MAX_NEXT):
    """What a base must offer to be attacked: at least `gold`, `elixir`, `dark` each, and gold+elixir >= `total`.
    For a dark-elixir run: criteria(dark=15_000, total=0, max_next=40)."""
    return {"gold": gold, "elixir": elixir, "dark": dark, "total": total, "max_next": max_next}


def loot_ok(loot, crit=None):
    c = crit or criteria()
    return bool(loot) and all(loot.get(k, 0) >= c[k] for k in ("gold", "elixir", "dark")) and loot.get("gold", 0) + loot.get("elixir", 0) >= c["total"]


RAGE_PATH = [(520, 560), (760, 560), (1000, 560), (1240, 560), (1480, 560)]  # shortcut: a fixed line across the middle from the left deploy edge; aim per base later
CENTRE = (960, 540)


REWARD_TITLE_ROI = (700, 140, 1220, 230)
REWARD_CARDS = (589, 961, 1345)  # x of the three 'Pick a Reward!' cards; labels at y 650-705, tap at y 560
_REWARD_TPL = []


def reward_up(frame):
    """True while the mid-battle 'Pick a Reward!' banner covers the map (it blocks spell/hero taps until a card is picked or it times out)."""
    if not _REWARD_TPL:
        from pathlib import Path
        _REWARD_TPL.append(match.load(str(Path(__file__).resolve().parent.parent / "templates" / "battle" / "reward_title.png")))
    return bool(match.find(match.prep(frame), _REWARD_TPL[0], REWARD_TITLE_ROI, 0.85))


def pick_reward(dev, log=print):
    """Pick the best free card: Dark Elixir > Elixir > Gold > anything not marked Full. Returns the label tapped (or None)."""
    for _ in range(4):  # the cards fade in: an unread label is blank, so wait and read again rather than guess
        f = dev.frame()
        labels = [" ".join(t for t, c, _, _ in ocr.read_text(f[640:715, x - 170:x + 170])).lower() for x in REWARD_CARDS]
        if sum(bool(s) for s in labels) >= 2:
            break
        time.sleep(0.8)
    first = cfg()["reward_first"]
    if first == "none":
        return None
    order = {"dark": ["dark", "elixir", "gold"], "elixir": ["elixir", "dark", "gold"], "gold": ["gold", "elixir", "dark"]}[first]

    def rank(s):
        for i, w in enumerate(order):
            if w in s and not (w == "elixir" and "dark" in s):  # 'dark elixir' is not the plain elixir card
                return i
        return 9 if any(w in s for w in ("rock", "clay", "full", "currency", "event")) else 5  # event currency cards are the useless ones
    i = min(range(3), key=lambda k: rank(labels[k]))
    log(f"reward banner: {labels} -> card {i}")
    dev.tap(REWARD_CARDS[i], 560)
    for _ in range(8):  # the banner takes a few seconds to leave; picking again during that time would tap the map
        time.sleep(0.5)
        if not reward_up(dev.frame()):
            break
    return labels[i]


def cast(dev, cx, points, log=print):
    """Cast the spell on card cx at each point in turn until the card turns grey (or the points run out); returns casts sent."""
    sent = 0
    for pt in points:
        if reward_up(dev.frame()):
            pick_reward(dev, log)
        if over(dev) or armybar.empty(dev.frame(), cx):
            break
        dev.tap(cx, TAP_Y)
        time.sleep(0.25)
        dev.tap(*pt)
        time.sleep(1.2)
        sent += 1
    return sent


def own_siege(dev, cx, log=print):
    """The siege card starts on the clan castle's machine (shield badge); its swap button (bottom-right) opens 'Change Troops' with
    [castle machine, ours]: pick ours (2nd option, 145 px to the right of the 1st, which sits at cx+14). Returns True when the shield is gone."""
    if not armybar.is_cc(dev.frame(), cx):
        return True
    dev.tap(cx + 24, 1050)
    time.sleep(1.0)
    dev.tap(cx + 159, 768)
    time.sleep(1.0)
    ok = not armybar.is_cc(dev.frame(), cx)
    log(f"siege swap at {cx}: {'ours' if ok else 'STILL the clan castle machine'}")
    return ok


def fight(dev, point=DEPLOY_PT, log=print):
    """Scout screen -> troops by hold, siege + heroes by tap, hero abilities (second tap), then the spells; returns the number of cards used.
    Card kinds come from armybar.layout, using the army modules/army.py last set (names in bar order)."""
    from modules import army
    spec = army.current()
    names = spec.get("spells", [])
    bar = armybar.layout(dev.frame(), len(spec.get("troops", [])), len(names))
    of = lambda kind: [x for x, k in bar if k == kind]
    log(f"bar: {bar}")
    done, points = 0, [point] + [p for p in DEPLOY_PTS if p != point]
    for x in of("troop"):
        for k, p in enumerate(points):  # a card that stays full means the point is inside the red zone: try the next side
            if deploy(dev, x, p, max_s=10 if k == 0 else 6):
                point, points = p, [p] + [q for q in points if q != p]
                done += 1
                break
            log(f"could not empty card {x} at {p}")
    heroes = of("hero")
    siege = of("siege") if cfg()["use_siege"] else []  # whatever machine is on top: the clan castle's one deploys fine (live); our own is not built yet, so no swap
    for x in [] if over(dev) else siege + heroes:  # select, one tap on the map (never the card's green arrow badge: it sits in the card's bottom-right corner)
        dev.tap(x, TAP_Y)
        time.sleep(0.3)
        dev.tap(*point)
        time.sleep(0.5)
        done += 1
    time.sleep(cfg()["hero_delay"])  # let the dragons get going, then the abilities (a second tap on a deployed hero card)
    for x in heroes if cfg()["hero_abilities"] and not over(dev) else []:
        dev.tap(x, TAP_Y)
        time.sleep(0.4)
    for i, x in enumerate(of("spell") if cfg()["use_spells"] else []):  # spells in the order we built them: rage along the path, freeze in the middle, anything else in the middle
        name = names[i] if i < len(names) else ""
        pts = RAGE_PATH if name.startswith(("Rage", "Haste", "Invisibility", "Healing")) else [CENTRE] * 3
        log(f"spell {name or '?'}: {cast(dev, x, pts, log)} casts")
        done += 1
    return done


def _leave_scout(dev, info):
    """End Battle from the scout screen (checked: only tapped on battle_scout) and get home. Returns the failure dict `info`."""
    nav.go(dev, END_BATTLE_BTN, {"home"}, timeout=20, src={"battle_scout"})
    nav.to_home(dev)
    return {"ok": False, **info}


SPEED_BOX = (1700, 470, 1920, 680)  # the green battle-speed button on the right edge (appears a while into a battle); one tap on 1x = 4x, a second tap = back to 1x
SPEED_TAP = (1840, 560)


_SPEED_TPL = {}  # n -> template, loaded lazily from templates/battle/speed_<n>x.png (only the ones cut so far)


def _speed_templates():
    from pathlib import Path
    if not _SPEED_TPL:
        for n in (1, 2, 3, 4):
            p = Path(__file__).resolve().parent.parent / "templates" / "battle" / f"speed_{n}x.png"
            if p.exists():
                _SPEED_TPL[n] = match.load(str(p))
    return _SPEED_TPL


def speed_label(frame):
    """Current speed (1-4) when the green speed button is on screen, else None; 0 = button present but the label matches no known template.
    The button is the only large green block in SPEED_BOX."""
    x0, y0, x1, y1 = SPEED_BOX
    hsv = cv2.cvtColor(frame[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
    green = (hsv[:, :, 0] > 35) & (hsv[:, :, 0] < 75) & (hsv[:, :, 1] > 120) & (hsv[:, :, 2] > 150)
    if green.sum() < 6000:
        return None
    g = match.prep(frame)
    best = max(((match.find(g, tpl, SPEED_BOX, 0.0) or (0, 0))[0], n) for n, tpl in _speed_templates().items()) if _speed_templates() else (0, 0)
    return best[1] if best[0] >= 0.85 else 0


def speed_up(dev, log=print):
    """ONE tap on the speed button when it reads 1x (one tap = 4x; a second tap would drop back to 1x: user + measured live).
    Returns True once the button reads 4x (or the single tap was sent), False if the button is not there / not 1x yet.
    Taps only while the screen is a battle screen; an unreadable label is never tapped."""
    f = dev.frame()
    if screens.classify(f) not in ("battle_mp", "battle"):  # the button appears late, when the corner already says End Battle
        return False
    v = speed_label(f)
    if v == 4:
        return True
    if v != 1:
        return False
    dev.tap(*SPEED_TAP)
    log("speed 1x -> tapped once")
    time.sleep(0.8)
    log(f"speed now {speed_label(dev.frame())}")
    return True


SPEED_RETRY = 5.0  # s after the speed tap before a button that still reads 1x is believed


def wait_result(dev, timeout=200, log=print):
    t0 = time.time()
    fast, last, tapped, taps = False, "?", 0.0, 0
    while time.time() - t0 < timeout:
        f = dev.frame()
        if reward_up(f):
            pick_reward(dev, log)
            continue
        s = screens.classify(f)
        if s != last:
            log(f"  t+{time.time() - t0:.0f}s {s}, speed button {speed_label(f)}")
            last = s
        if s in ("battle_mp", "battle") and not fast and cfg()["speed4x"]:
            fast = speed_up(dev, log)  # True after the single tap
            tapped, taps = time.time(), taps + fast
        elif s in ("battle_mp", "battle") and fast and taps == 1 and time.time() - tapped > SPEED_RETRY and speed_label(dev.frame()) == 1:
            log("speed still 1x: the tap was swallowed")  # seen live; one retry, never more
            fast = False
        if s in ("battle_result_mp", "rate_dialog", "home", "snack_pack", "snack_reveal"):
            return s
        time.sleep(1)
    return None


def resources(dev, tries=4):
    """The HUD numbers, read again when one is missed (numbers still counting up, a toast over them): the gain per attack depends on it."""
    for i in range(tries):
        r = ocr.read_resources(dev.frame())
        if r:
            return r
        if i < tries - 1:
            time.sleep(1.0)
    return {}


def resume(dev, log=print):
    """A search or battle left over from a crash, a hard stop or a missed scout screen: leave the search, or finish the battle (deploying the
    army if it is still unused: the search is already paid), then go home. Returns True when there was one."""
    s = screens.classify(dev.frame())
    if s is None:  # an animation or the reward banner can hide a battle for a moment: give the screen time to become something
        if reward_up(dev.frame()):
            s = "battle"
        else:
            s = nav.wait_for(dev, {"home", "battle", "battle_mp", "battle_scout", "searching", "end_battle_dialog"}, timeout=8)
    if s == "end_battle_dialog":
        dev.tap(750, 692)  # Cancel
        time.sleep(1.0)
        s = screens.classify(dev.frame())
    if s == "searching":
        s = nav.wait_for(dev, {"battle_scout"}, timeout=60)
    if s == "battle_scout":
        log("the game was left on a scout screen: leaving it")
        nav.go(dev, END_BATTLE_BTN, {"home"}, timeout=20, src={"battle_scout"})
    elif s in ("battle", "battle_mp"):
        log("the game was left in a battle: finishing it")
        f = dev.frame()
        xs = armybar.cards(f)
        if xs and armybar.has_count(f, xs[0]) and not armybar.is_cc(f, xs[0]) and not armybar.empty(f, xs[0]):  # the army is still there: use the paid search
            cfg()
            fight(dev, log=log)
        wait_result(dev, timeout=240, log=log)
    else:
        return False
    nav.settle_home(dev)
    return True


def attack_once(dev, log=print, crit=None):
    """One full attack. Returns {'ok', 'why'?, 'loot'?, 'gold_delta'?...}. Ends on home when it can; never taps on unknown screens."""
    global CFG
    from modules import settings
    CFG = settings.load()
    if not nav.settle_home(dev):
        return {"ok": False, "why": "could not reach home"}
    before = resources(dev)
    s = start_search(dev)
    if s != "battle_scout":
        nav.to_home(dev)
        return {"ok": False, "why": f"search failed: {s}"}
    crit = crit or criteria()
    for i in range(crit["max_next"] + 1):
        time.sleep(1.0)
        loot = ocr.read_loot(dev.frame())
        log(f"scout {i}: {loot}")
        if loot_ok(loot, crit):
            break
        if i == crit["max_next"]:  # out of searches: leave without fighting
            return _leave_scout(dev, {"why": "no base above the loot threshold", "loot": loot})
        # the tap is refused unless the screen is a scout screen; the result must be 'searching' (the old base is gone), else leave
        if nav.go(dev, NEXT_BTN, {"searching"}, timeout=8, src={"battle_scout"}) == "searching":
            found = nav.wait_for(dev, {"battle_scout"}, timeout=60) == "battle_scout"
        else:  # a quick search can get past the 'searching' screen unseen: a scout screen with different loot is the next base
            new = screens.classify(dev.frame()) == "battle_scout" and ocr.read_loot(dev.frame())
            found = bool(new) and new != loot
        if not found:
            return _leave_scout(dev, {"why": "Next did not reach a scout screen"})
    cards = fight(dev)
    s = wait_result(dev, log=log)
    log(f"result screen: {s}")
    nav.settle_home(dev)
    after = resources(dev)
    d = {k: after.get(k, 0) - before.get(k, 0) for k in ("gold", "elixir", "dark")} if before and after else None
    return {"ok": s is not None, "cards": cards, "loot": loot, "delta": d, **({} if s else {"why": "battle never ended"})}
