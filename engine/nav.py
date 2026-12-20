"""Navigation primitives: act, then wait for a RECOGNISED screen (never a fixed sleep; transitions can take >4 s)."""
import time

from device import emulator
from vision import screens


def wait_for(dev, states, timeout=10.0, poll=0.15):
    """Poll frames until classify() is in `states`; returns the state, or None on timeout (caller stops and logs)."""
    end = time.time() + timeout
    while time.time() < end:
        s = screens.classify(dev.frame())
        if s in states:
            return s
        time.sleep(poll)
    return None


def go(dev, xy, states, timeout=10.0, src=None):
    """Tap xy, wait for one of `states`, never counting the screen we tapped from (it is still showing for a moment after the tap).
    `src`: the screen(s) this tap is meant for; on any other screen nothing is tapped and None is returned (a close tap on a stale or
    wrong screen would hit live home controls)."""
    before = screens.classify(dev.frame())
    if src is not None and before not in src:
        return None
    dev.tap(*xy)
    return wait_for(dev, set(states) - {before}, timeout)


# state -> how to leave it towards home (all verified live on the real game); a tuple is a tap, "back" is Android BACK (only ever sent on these known popups:
# BACK on the bare village may open the exit prompt). Battle states are NOT here on purpose: leaving a fight is a decision for the attack module.
CLOSE = {
    "star_bonus": (960, 847),  # Claim (free)
    "snack_pack": (960, 500),  # tap the pack
    "snack_reveal": (940, 918),  # Continue
    "rate_dialog": (1215, 642),  # NEVER: the dialog never comes back (LATER at (555,642) only postponed it)
    "battle_result_mp": (960, 937),  # Return Home

    "shop": "back", "magic_items": "back", "magic_snacks": "back",
    "events": (1583, 78), "upgrade_dialog": (1695, 82), "season_calendar": (1820, 65), "build_menu": (1885, 33),
    "profile": (1678, 87), "profile_settings": (1678, 87), "profile_more_settings": (1678, 87), "profile_my_clan": (1678, 87),
    "battle_menu": (1885, 85),  # no X: a tap on the dimmed area outside the panel closes it
    "army_review": (1854, 97), "army_attack": (1854, 97),
    "chat": (787, 487), "war_card": "back", "request_dialog": (745, 742),  # Cancel
    "request_cooldown": (1350, 327),  # the red X ONLY; the green button is a gem purchase
    "builders_busy": (1350, 322),  # the red X ONLY; the green button spends gems to finish a building
    "war_map": (123, 960), "bb_start_attack": (1630, 198),
    "army_edit": (1854, 97),  # leaves edit mode; the next pass closes the panel
    "confirm_exit": (747, 693),  # Cancel (the Okay next to it QUITS the game)
}


def reload_after_disconnect(dev, timeout=90.0):
    """The 'Anyone there?' dialog: tap RELOAD GAME (engine.recovery), then wait for the game to load back to a recognised screen
    (loading screens classify as None for a while; the first recognised screen is returned). None if it never arrives."""
    from engine import recovery
    if not recovery.recover(dev, dev.frame()):
        return None
    time.sleep(3)  # the dialog is still classified for a moment after the tap
    return wait_for(dev, {"home", "builder_base_home"} | set(CLOSE), timeout, poll=1.0)


def to_home(dev, max_steps=6, timeout=6.0):
    """Close known popups until `home`. Returns True on home, False when a screen is unknown, a battle screen, or still not home after
    max_steps (caller stops and logs; never guess-taps)."""
    acted = False
    steps, packs, waits = max_steps, 0, 0
    while steps > 0:
        steps -= 1
        frame = dev.frame()
        s = screens.classify(frame)
        if s is None and packs and waits < 10:  # the pack -> reveal transition is an unclassified animation: give it a few seconds
            waits += 1
            steps += 1
            time.sleep(1.0)
            continue
        if s == "snack_pack":  # the pack opens after 1-4 taps and the scene stays the same state in between: tap, pause, look again (own budget)
            packs += 1
            if packs > 8:
                return False
            dev.tap(*CLOSE["snack_pack"])
            acted = True
            steps += 1
            time.sleep(1.5)
            continue
        if s == "home":
            if not acted:
                return True
            time.sleep(0.8)  # right after a tap the old bar is gone and a new one may not have appeared yet (a stray tap can select a trap): look again
            if screens.classify(dev.frame()) == "home":
                return True
            continue
        if s == "inactivity":
            if reload_after_disconnect(dev) is None:
                return False
            continue
        how = CLOSE.get(s)
        if s == "building_selected":  # deselect by tapping uniform empty grass (never a guessed spot: hit areas extend past sprites)
            from vision import home as vhome
            # "empty grass" is only trustworthy at the canonical zoom (zoomed in, a window of grass can hold a trap: found live), so pinch out
            # first; a pinch selects nothing. Two unchanged pinches in a row = minimum zoom.
            time.sleep(1.2)  # the camera is still gliding to the building right after a dialog closes: pinching now would read "unchanged"
            still, prev = 0, dev.frame()
            for _ in range(5):
                dev.pinch(960, 540, 450, 120)
                time.sleep(0.9)
                cur = dev.frame()
                still = still + 1 if abs(vhome.thumb(cur) - vhome.thumb(prev)).mean() < 3.0 else 0
                prev = cur
                if still == 2:
                    break
            if screens.classify(prev) != "building_selected":  # something popped up while the camera moved: look again, tap nothing
                continue
            how = vhome.empty_ground(prev)
            if how is None:  # still zoomed in or no uniform grass: try again next step
                continue
        if how is None:
            return False
        acted = True
        dev.key(4) if how == "back" else dev.tap(*how)
        if wait_for(dev, (set(CLOSE) | {"home"}) - {s}, timeout) is None:
            return False
    return screens.classify(dev.frame()) == "home"


def settle_home(dev, rounds=4, gap=2.5):
    """to_home until the village stays home for `gap` seconds: reward scenes (Snack Pack, Star Bonus) pop up a moment after Return Home."""
    for _ in range(rounds):
        if not to_home(dev, max_steps=10):
            return False
        time.sleep(gap)
        if screens.classify(dev.frame()) == "home":
            return True
    return False


def ensure_game(dev, log=print, wait=150.0):
    """Relaunch the game if its process is gone or the launcher is in front, then settle on the home village. Returns True on home."""
    if not emulator.game_in_front():
        log("game is not in front: relaunching")
        emulator.launch_game()
        end = time.time() + wait
        while time.time() < end:
            time.sleep(5)
            if screens.classify(dev.frame()) is not None:
                break
    return settle_home(dev)
