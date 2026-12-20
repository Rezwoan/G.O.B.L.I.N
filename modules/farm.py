"""Unattended farm loop: attack -> request troops -> spend on the goals, repeat. Goals (in order, comma separated on the CLI):
  walls            all walls to max: attack until a gold/elixir storage is ~full, bulk-upgrade walls (modules/walls.py), repeat until no wall row is left
  upgrade:<name>   attack until the named upgrade is affordable and a builder is free, start it, then go on to the next goal
  fill             just fill gold + elixir; stops when both stopped growing
Safety: never spends gems. A problem never ends the run by itself: it recovers (reconnect, start BlueStacks, restart the game, wait longer
each time) and stops only after `max_fails` problems in a row, at max_attacks / max_hours, or when the user says stop. State (largest resource ever seen = storage size estimate) lives in state/farm.json, a log line per attack in logs/farm.jsonl."""
import json
import time
import traceback
from pathlib import Path

import cv2

from device import emulator
from engine import nav
from modules import army, attack, clan, home, settings, upgrade, walls
from vision import ocr

ROOT = Path(__file__).resolve().parent.parent
STATE, LOG = ROOT / "state" / "farm.json", ROOT / "logs" / "farm.jsonl"
STOP, STATUS = ROOT / "state" / "stop", ROOT / "state" / "status.json"  # the UI creates STOP (finish the current attack, then stop); STATUS is what it shows


def load():
    s = json.loads(STATE.read_text()) if STATE.exists() else {}
    s.setdefault("cap", {"gold": 29_640_127, "elixir": 29_640_127, "dark": 0})  # gold seen at (nearly) full on 2026-12-19; elixir assumed the same size (storages are built in pairs)
    return s


def save(s):
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(s))


MIN_SEEN = {"gold": 300_000, "elixir": 300_000, "dark": 3_000}  # the base must have offered this much for "it did not rise" to mean "no room"


def is_full(r, key):
    """The last attack barely raised `key` although the base had plenty of it: the storage had no room. shortcut: a flat 15% rule."""
    loot, d = r.get("loot") or {}, r.get("delta")
    return d is not None and loot.get(key, 0) >= MIN_SEEN[key] and d.get(key, 0) < 0.15 * loot[key]  # no reading = no verdict


def chosen(cfg):
    return [k for k in ("gold", "elixir", "dark") if cfg[f"storage_{k}"]]


def storages_ready(cfg, res, cap, full=()):
    """Spend gate: the ticked storages are at least `spend_at` % of their size estimate, or the last attack found them full (any one, or all,
    per `storage_rule`)."""
    keys = chosen(cfg) or ["gold", "elixir"]
    hit = [res.get(k, 0) >= cap[k] * (min(cfg["spend_at"], 80) if k in full else cfg["spend_at"]) / 100 for k in keys if cap.get(k)]  # a weak attack also looks "full": only near the top
    return bool(hit) and (all(hit) if cfg["storage_rule"] == "all" else any(hit))


REST = 900  # s


def nothing_to_gain(cfg, res, cap, full):
    """Every chosen storage is at its largest seen size AND the last attack could not add to it: more attacks would only throw loot away."""
    return all(k in full and res.get(k, 0) >= 0.95 * cap.get(k, 0) for k in (chosen(cfg) or ["gold", "elixir"]))


def criteria(cfg):
    return attack.criteria(cfg["min_gold"], cfg["min_elixir"], cfg["min_dark"], cfg["min_total"], cfg["max_next"])


def sleep_checking_stop(seconds, status, log, why):
    """Wait in 20 s steps so 'Stop' still works; True if the user asked to stop meanwhile."""
    end = time.time() + seconds
    status["msg"] = why
    log(why)
    while time.time() < end:
        if STOP.exists():
            return True
        time.sleep(min(20, max(0, end - time.time())))
    return False


def parse_goals(text):
    out = []
    for g in text.split(","):
        g = g.strip()
        if g in ("walls", "fill") or g.startswith("upgrade:"):
            out.append(g)
        elif g:
            raise ValueError(f"unknown goal {g!r} (walls, fill, upgrade:<name>)")
    return out


def _jlog(rec):
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a") as f:
        f.write(json.dumps(rec, default=str) + "\n")


MISS_LIMIT, MISS_PAUSE = 15, 600  # searches cycles in a row without a base worth attacking, then a pause: every search costs gold
BACKOFF = (5, 60, 180, 600, 900)  # seconds before recovery try 1, 2, ...: a personal break or short maintenance ends on its own
SHOTS = ROOT / "logs" / "problems"  # the screen at each problem (local only), so an unknown popup can be turned into a known state


def keep_shot(dev):
    try:
        SHOTS.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(SHOTS / f"{int(time.time())}.png"), dev.frame())
        for old in sorted(SHOTS.glob("*.png"))[:-20]:
            old.unlink()
    except (OSError, cv2.error):
        pass


def recover(dev, fails, status, log):
    """Tap-free recovery, harsher each time: wait, reconnect the capture (which starts BlueStacks again if it closed) and, from the second
    failure in a row, force-stop the game so the next cycle relaunches it."""
    if sleep_checking_stop(BACKOFF[min(fails, len(BACKOFF)) - 1], status, log, f"recovering (try {fails})"):
        return
    try:
        dev.reconnect()
        if fails >= 2:
            log("restarting the game")
            emulator.stop_game()
            time.sleep(8)  # the capture only sends a frame when the screen changes: do not act on the one from before the stop
    except Exception as e:  # still gone: the next cycle fails and waits longer
        log(f"reconnect failed: {e}")


def run(dev, goals=None, max_attacks=None, max_hours=None, log=print, crit=None):
    """goals/max_attacks/max_hours/crit default to the settings (modules/settings.py); everything else is re-read from the settings every
    cycle, so a change made in the control panel applies to the next attack. One failed cycle never ends the run: see failed()."""
    cfg0 = settings.load()
    goals = list(goals if goals is not None else settings.goals(cfg0))
    st, t0 = load(), time.time()
    STOP.unlink(missing_ok=True)
    status = {"started": t0, "goals": list(goals), "attacks": 0, "res": None, "gained": {"gold": 0, "elixir": 0, "dark": 0}, "per_hour": None, "msg": "starting", "running": True}
    raw_log = log

    def log(m):
        status["msg"] = str(m)[-300:]
        status["t"] = time.time()
        STATUS.parent.mkdir(exist_ok=True)
        STATUS.write_text(json.dumps(status, default=str))
        raw_log(m)

    fails, full_streak, gained = 0, 0, status["gained"]
    walls_need, walls_skip, full = 0, 0, set()
    n, misses, walls_fails = 0, 0, 0
    army_set = False

    def failed(why):
        """Count a failure and recover; returns the reason to stop once `max_fails` happen in a row."""
        nonlocal fails
        fails += 1
        limit = settings.load()["max_fails"]
        log(f"problem ({fails}/{limit}): {why}")
        _jlog({"t": time.time(), "problem": str(why)})
        keep_shot(dev)
        if fails >= limit:
            return f"{limit} problems in a row, last: {why}"
        recover(dev, fails, status, log)
        return None

    def cycle(cfg):
        """Spend on the current goal, then one attack. Returns a reason to stop the whole run, or None."""
        nonlocal fails, full_streak, walls_need, walls_skip, full, n, misses, walls_fails, army_set
        attack.resume(dev, log)  # a crash or a hard stop can leave the game mid-battle
        if not nav.ensure_game(dev, log):
            return failed("cannot reach the home village")
        if not army_set:  # the player attacks with their own army between runs. shortcut: not rechecked during a run
            want = army.current().get("want")
            if want:
                log("loading the army")
                r = army.set_army(dev, log=log, **want)
                if not r["ok"]:
                    return failed(f"could not load the army: {r['problems']}")
            army_set = True
        home.zoom_out(dev)
        if cfg["collect"]:
            log(f"collect: {home.collect_all(dev).get('collected')}")
        res = attack.resources(dev)  # retries: the numbers may still be counting
        if not res:
            return failed("cannot read the resources")
        for k in st["cap"]:
            seen = res.get(k, 0)
            if not st["cap"][k] or seen <= st["cap"][k] * 1.15:  # one misread digit must not raise the storage size for good
                st["cap"][k] = max(st["cap"][k], seen)
        save(st)
        status.update(res=res, goals=list(goals), attacks=n, crit=crit or criteria(cfg))
        log(f"resources {res}")
        spendable = {**res, "gold": max(res["gold"] - cfg["min_reserve"], 0)}  # the reserve is never spent on walls/upgrades
        # ---- spend on the first goal
        goal = goals[0]
        builds = goal == "walls" or goal.startswith("upgrade:")  # both need a free builder
        busy = builds and ocr.read_builders(dev.frame()).get("builders", (1, 0))[0] < 1  # unreadable counts as free: the module checks again
        stuck = goal == "walls" and walls_fails >= 3
        status["note"] = None
        if busy:
            status["note"] = "Waiting for a free builder. The bot keeps looting and checks again."
        if stuck:
            status["note"] = "Wall upgrades keep failing: see the problems list on the Statistics page. The bot keeps looting and retries."
        if (busy or stuck) and nothing_to_gain(cfg, res, st["cap"], full):
            status["note"] = f"Resting: the storages are full and {'all builders are busy' if busy else 'wall upgrades keep failing'}. Checking again every {REST // 60} minutes."
            sleep_checking_stop(REST, status, log, "storages full and nothing to spend them on: resting")
            return None
        if goal == "walls":
            best = max(spendable["gold"], spendable["elixir"])
            ready = storages_ready(cfg, res, st["cap"], full) or (walls_need and best >= walls_need)
            if ready and not busy and not walls_skip and best >= max(walls_need, 2_000_000):
                r = walls.upgrade_round(dev, log, reserve=cfg["min_reserve"])
                _jlog({"t": time.time(), "walls": r})
                log(f"walls: {r}")
                if r.get("blocked"):
                    walls_skip, full = 3, set()
                    log(f"walls wait: {r['blocked']}; looting on and checking again after 3 attacks")
                if r.get("done"):
                    goals.pop(0)
                    log("all walls are maxed")
                    return None
                walls_need = r.get("need", 0) if r.get("ok") and not r.get("upgraded") else 0
                full = set()
                walls_fails = 0 if r.get("ok") else walls_fails + 1
                if not r.get("ok"):  # keep farming; the storages lose nothing but loot while we wait
                    _jlog({"t": time.time(), "problem": f"wall round failed: {r.get('why')}"})
                    keep_shot(dev)
                    walls_skip = 3
                    log(f"wall round failed ({r.get('why')}): trying again after 3 attacks")
                    nav.to_home(dev)
        elif goal.startswith("upgrade:"):
            name = goal.split(":", 1)[1]
            c = st.setdefault("cost", {}).get(name)
            if c is None:
                c = upgrade.cost_of(dev, name)
                if c is None:
                    return f"no upgrade row matches {name!r}"
                st["cost"][name] = c
                save(st)
                log(f"{name}: costs {c[0]:,} {c[1]}")
            if spendable.get(c[1], 0) >= c[0]:
                r = upgrade.start(dev, name)
                _jlog({"t": time.time(), "upgrade": name, **{k: r.get(k) for k in ("ok", "why", "cost")}})
                log(f"upgrade {name}: {r}")
                if r.get("ok"):
                    goals.pop(0)
                    st["cost"].pop(name, None)
                    save(st)
                    return None
                if "no free builder" not in str(r.get("why")):
                    return failed(f"upgrade failed: {r.get('why')}")
        # ---- attack
        r = attack.attack_once(dev, log, crit or criteria(cfg))
        rec = {"t": time.time(), "i": n + 1, "ok": r.get("ok"), "loot": r.get("loot"), "delta": r.get("delta"), "why": r.get("why")}
        if not r.get("ok"):
            if str(r.get("why", "")).startswith("no base above") and r.get("loot"):  # a readable miss is not a failure, but it is not free
                misses += 1
                _jlog({"t": time.time(), "miss": r["loot"]})
                log(f"{r['why']} ({misses} in a row)")
                if misses >= MISS_LIMIT:
                    misses = 0
                    sleep_checking_stop(MISS_PAUSE, status, log, f"no base passed your loot filter {MISS_LIMIT} times: pausing to save gold")
                return None
            if not r.get("loot") and str(r.get("why", "")).startswith("no base above"):
                r["why"] = "could not read the loot on the scout screen"
                rec["why"] = r["why"]
            _jlog(rec)
            return failed(f"attack failed: {r.get('why')}")
        n += 1
        fails, misses, walls_skip = 0, 0, max(walls_skip - 1, 0)
        for k, v in (r.get("delta") or {}).items():
            gained[k] += max(v, 0)
        keys = chosen(cfg) or ["gold", "elixir"]
        full = {k for k in keys if is_full(r, k)}
        full_streak = full_streak + 1 if (len(full) == len(keys) if cfg["storage_rule"] == "all" else full) else 0
        if cfg["request_cc"]:
            rec["request"] = clan.request_troops(dev).get("sent")
        if goal == "fill" and full_streak >= 2:
            goals.pop(0)
            log("the chosen storages are full")
        hrs = (time.time() - t0) / 3600
        rec["per_hour"] = {k: int(v / hrs) for k, v in gained.items()} if hrs > 0.02 else None
        _jlog(rec)
        status.update(attacks=n, per_hour=rec["per_hour"])
        log(f"attack {n}: {rec['ok']} gained so far {gained}, per hour {rec['per_hour']}")
        return None

    while goals:
        cfg = settings.load()
        if n >= (max_attacks or cfg["max_attacks"]):
            break
        if cfg["max_hours"] and time.time() - t0 >= (max_hours or cfg["max_hours"]) * 3600:
            break
        if STOP.exists():
            STOP.unlink(missing_ok=True)
            return _end(status, log, "stopped by the user", n, goals, gained)
        if not settings.in_active_hours(cfg, time.localtime()):
            sleep_checking_stop(300, status, log, f"outside active hours ({cfg['active_from']}-{cfg['active_to']}): waiting")
            continue
        if cfg["break_every"] and n and n % cfg["break_every"] == 0 and status.get("break_done") != n:
            status["break_done"] = n
            sleep_checking_stop(cfg["break_minutes"] * 60, status, log, f"break for {cfg['break_minutes']} min after {n} attacks")
            continue
        try:
            why = cycle(cfg)
        except Exception as e:  # nothing inside a cycle may end the run
            traceback.print_exc()
            why = failed(f"{type(e).__name__}: {e}")
        if why:
            return _end(status, log, why, n, goals, gained)
    why = "all goals done" if not goals else "attack limit" if n >= (max_attacks or settings.load()["max_attacks"]) else "time limit"
    return _end(status, log, why, n, goals, gained)


def _end(status, log, why, n, goals, gained):
    status.update(running=False, goals=list(goals), attacks=n)
    log(f"stopped: {why}")
    return {"stopped": why, "attacks": n, "goals_left": goals, "gained": gained}
