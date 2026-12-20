"""The unattended loop must survive problems: a lost device, an unknown screen, a crash inside an attack."""
import numpy as np
import pytest

from device.scrcpy import DeviceLost, Scrcpy
from modules import attack, farm, settings


def test_a_rotated_screen_reads_as_black_and_a_dead_stream_raises():
    s = Scrcpy()
    with pytest.raises(DeviceLost):
        s.frame()  # nothing decoded yet
    s.latest = np.full((1920, 1080, 3), 200, np.uint8)  # portrait: the launcher, or BlueStacks closing
    f = s.frame()
    assert f.shape == (1080, 1920, 3) and not f.any()


@pytest.fixture
def quiet(monkeypatch, tmp_path):
    for name in ("STATE", "LOG", "STOP", "STATUS"):
        monkeypatch.setattr(farm, name, tmp_path / name)
    monkeypatch.setattr(farm, "SHOTS", tmp_path / "shots")
    monkeypatch.setattr(farm.time, "sleep", lambda s: None)
    monkeypatch.setattr(farm.army, "current", lambda: {})  # never this machine's saved army
    monkeypatch.setattr(farm, "BACKOFF", (0,))
    monkeypatch.setattr(farm.settings, "load", lambda: {**settings.DEFAULTS, "max_fails": 3})
    stopped = []
    monkeypatch.setattr(farm.emulator, "stop_game", lambda: stopped.append(1))
    return stopped


class Dev:
    reconnects = 0

    def frame(self):
        return np.zeros((1080, 1920, 3), np.uint8)

    def reconnect(self):
        self.reconnects += 1


def test_a_crash_inside_a_cycle_is_recovered_and_only_repeated_crashes_stop_the_run(quiet, monkeypatch):
    def boom(dev, log):
        raise DeviceLost("gone")

    monkeypatch.setattr(farm.attack, "resume", boom)
    d = Dev()
    r = farm.run(d, ["walls"], log=lambda m: None)
    assert "3 problems in a row" in r["stopped"] and "gone" in r["stopped"]
    assert d.reconnects == 2 and len(quiet) == 1  # try 1 reconnects, try 2 also restarts the game, the 3rd stops


class Screen:  # a device that shows one saved frame and records taps
    def __init__(self, path=None):
        import cv2
        self.f = cv2.imread(path) if path else np.zeros((1080, 1920, 3), np.uint8)
        self.taps = []

    def frame(self):
        return self.f

    def tap(self, x, y):
        self.taps.append((x, y))


def test_resume_leaves_a_scout_screen_with_end_battle_only(monkeypatch):
    d = Screen("tests/frames/screens/battle_scout__03.jpg")
    monkeypatch.setattr(attack.nav, "wait_for", lambda *a, **k: "home")
    monkeypatch.setattr(attack.nav, "settle_home", lambda *a, **k: True)
    assert attack.resume(d, lambda m: None)
    assert d.taps == [attack.END_BATTLE_BTN]


def test_resume_never_taps_an_unknown_screen(monkeypatch):
    monkeypatch.setattr(attack.nav, "wait_for", lambda *a, **k: None)
    d = Screen()
    assert not attack.resume(d, lambda m: None) and d.taps == []


def test_resume_cancels_an_end_battle_dialog(monkeypatch):
    d = Screen("tests/frames/screens/end_battle_dialog__01.jpg")
    monkeypatch.setattr(attack.time, "sleep", lambda s: None)
    attack.resume(d, lambda m: None)  # the fake frame stays, so nothing else is tapped
    assert d.taps == [(750, 692)]


def test_searches_with_no_good_base_pause_instead_of_burning_gold(quiet, monkeypatch):
    monkeypatch.setattr(farm.attack, "resume", lambda dev, log: False)
    monkeypatch.setattr(farm.nav, "ensure_game", lambda dev, log: True)
    monkeypatch.setattr(farm.home, "zoom_out", lambda dev: None)
    monkeypatch.setattr(farm.home, "collect_all", lambda dev: {})
    monkeypatch.setattr(farm.ocr, "read_resources", lambda f: {"gold": 1, "elixir": 1, "dark": 1})
    monkeypatch.setattr(farm, "MISS_LIMIT", 3)
    pauses, searches = [], []

    def miss(dev, log, crit):
        searches.append(1)
        return {"ok": False, "why": "no base above the loot threshold", "loot": {"gold": 1}}

    def pause(seconds, status, log, why):
        pauses.append(why)
        farm.STOP.write_text("1")

    monkeypatch.setattr(farm.attack, "attack_once", miss)
    monkeypatch.setattr(farm, "sleep_checking_stop", pause)
    r = farm.run(Dev(), ["walls"], log=lambda m: None)
    assert r["stopped"] == "stopped by the user" and len(searches) == 3 and len(pauses) == 1


def test_taps_stop_once_the_screen_has_rotated_away_from_the_game():
    assert attack.over(Screen())
    assert not attack.over(Screen("tests/frames/screens/battle__02.jpg"))


def test_resume_waits_for_a_battle_hidden_by_an_animation(monkeypatch):
    seen = []
    monkeypatch.setattr(attack.nav, "wait_for", lambda dev, states, timeout=10, poll=0.15: "battle")
    monkeypatch.setattr(attack.nav, "settle_home", lambda *a, **k: True)
    monkeypatch.setattr(attack, "wait_result", lambda dev, **k: seen.append("waited"))
    assert attack.resume(Screen(), lambda m: None) and seen == ["waited"]


def test_full_and_blocked_rests_without_attacking_then_buys_walls_as_soon_as_a_builder_is_free(quiet, monkeypatch):
    busy, attacks, rounds, rests = {"v": True}, [], [], []
    full = {"gold": 31_500_000, "elixir": 32_000_000, "dark": 200_000}
    monkeypatch.setattr(farm.attack, "resume", lambda dev, log: False)
    monkeypatch.setattr(farm.nav, "ensure_game", lambda dev, log: True)
    monkeypatch.setattr(farm.home, "zoom_out", lambda dev: None)
    monkeypatch.setattr(farm.home, "collect_all", lambda dev: {})
    monkeypatch.setattr(farm.clan, "request_troops", lambda dev: {})
    monkeypatch.setattr(farm.ocr, "read_resources", lambda f: full)
    monkeypatch.setattr(farm.ocr, "read_builders", lambda f: {"builders": (0 if busy["v"] else 1, 6)})

    def attack_once(dev, log, crit):
        attacks.append(1)
        return {"ok": True, "loot": {"gold": 900_000, "elixir": 900_000}, "delta": {"gold": 0, "elixir": 0, "dark": 0}}

    def rest(seconds, status, log, why):
        rests.append(why)
        busy["v"] = len(rests) < 3  # a builder frees up during the third rest

    def walls_round(dev, log, reserve=0):
        rounds.append(len(attacks))
        farm.STOP.write_text("1")
        return {"ok": True, "upgraded": 3, "spent": 30_000_000}

    monkeypatch.setattr(farm.attack, "attack_once", attack_once)
    monkeypatch.setattr(farm, "sleep_checking_stop", rest)
    monkeypatch.setattr(farm.walls, "upgrade_round", walls_round)
    farm.run(Dev(), ["walls"], log=lambda m: None)
    assert len(rests) == 3 and rounds == [1] and len(attacks) == 2  # one found them full, none while resting, walls bought first, then on


def test_the_army_is_loaded_once_per_run_before_the_first_attack(quiet, monkeypatch):
    want, order = {"troops": {"Electro Dragon": 11}}, []
    monkeypatch.setattr(farm.army, "current", lambda: {"want": want})
    monkeypatch.setattr(farm.army, "set_army", lambda dev, log, **w: order.append(w) or {"ok": True, "problems": []})
    monkeypatch.setattr(farm.attack, "resume", lambda dev, log: False)
    monkeypatch.setattr(farm.nav, "ensure_game", lambda dev, log: True)
    monkeypatch.setattr(farm.home, "zoom_out", lambda dev: None)
    monkeypatch.setattr(farm.home, "collect_all", lambda dev: {})
    monkeypatch.setattr(farm.clan, "request_troops", lambda dev: {})
    monkeypatch.setattr(farm.ocr, "read_resources", lambda f: {"gold": 1, "elixir": 1, "dark": 1})

    def attack_once(dev, log, crit):
        order.append("attack")
        if order.count("attack") == 2:
            farm.STOP.write_text("1")
        return {"ok": True, "loot": {"gold": 900_000, "elixir": 900_000}, "delta": {"gold": 0, "elixir": 0, "dark": 0}}

    monkeypatch.setattr(farm.attack, "attack_once", attack_once)
    farm.run(Dev(), ["walls"], log=lambda m: None)
    assert order == [want, "attack", "attack"]
