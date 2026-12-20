"""Offline checks of the attack module with a fake device (no game)."""
import cv2
from pathlib import Path

from modules import attack

F = Path(__file__).parent / "frames" / "screens"


class Dev:
    """Frame depends on how many holds were done: scout frame (cards full) until `after` holds, then the all-grey battle frame."""

    def __init__(self, after):
        self.full, self.grey = cv2.imread(str(F / "battle_scout__02.jpg")), cv2.imread(str(F / "battle_mp__01.jpg"))
        self.holds, self.taps, self.after = 0, [], after

    def frame(self):
        return self.grey if self.holds >= self.after else self.full

    def tap(self, x, y):
        self.taps.append((x, y))

    def swipe(self, x1, y1, x2, y2, ms=300):
        assert (x1, y1) == (x2, y2)  # a deploy is a hold, never a pan
        self.holds += 1


def test_loot_threshold():
    assert attack.loot_ok({"gold": 400_000, "elixir": 300_000, "dark": 0})
    assert not attack.loot_ok({"gold": 100_000, "elixir": 200_000, "dark": 9_000_000})  # dark elixir does not count
    assert not attack.loot_ok({})
    dark = attack.criteria(dark=15_000, total=0)
    assert attack.loot_ok({"gold": 1_000, "elixir": 1_000, "dark": 20_000}, dark)
    assert not attack.loot_ok({"gold": 900_000, "elixir": 900_000, "dark": 9_000}, dark)
    assert not attack.loot_ok({"gold": 100_000, "elixir": 900_000, "dark": 5}, attack.criteria(gold=500_000))


def test_deploy_stops_when_the_card_turns_grey():
    d = Dev(after=2)
    assert attack.deploy(d, 74, (240, 570), max_s=5) and d.holds == 2
    assert d.taps[0] == (74, attack.TAP_Y)  # the card was selected first


def test_deploy_gives_up_after_max_s_when_the_card_never_empties():
    d = Dev(after=10**9)
    assert not attack.deploy(d, 74, (240, 570), max_s=1.0, chunk_ms=100)


def _patched(monkeypatch, loot, go_result="searching"):
    calls = []
    monkeypatch.setattr(attack.time, "sleep", lambda s: None)
    monkeypatch.setattr(attack.nav, "to_home", lambda dev, **k: True)
    monkeypatch.setattr(attack.nav, "settle_home", lambda dev, **k: True)
    monkeypatch.setattr(attack.nav, "wait_for", lambda dev, st, timeout=10, poll=0.15: "battle_scout")
    monkeypatch.setattr(attack.nav, "go", lambda dev, xy, st, timeout=10, src=None: calls.append((xy, src)) or (go_result if xy == attack.NEXT_BTN else "home"))
    monkeypatch.setattr(attack.ocr, "read_resources", lambda f: {"gold": 1, "elixir": 1, "dark": 1})
    monkeypatch.setattr(attack.ocr, "read_loot", lambda f: loot)
    monkeypatch.setattr(attack, "start_search", lambda dev: "battle_scout")
    return calls


def test_low_loot_pays_for_at_most_max_next_searches_then_leaves_from_the_scout_screen(monkeypatch):
    calls = _patched(monkeypatch, {"gold": 1, "elixir": 1, "dark": 1})
    r = attack.attack_once(Dev(after=0))
    assert not r["ok"] and "threshold" in r["why"]
    assert [c[0] for c in calls].count(attack.NEXT_BTN) == attack.MAX_NEXT
    assert calls[-1] == (attack.END_BATTLE_BTN, {"battle_scout"})  # the leave tap is screen-guarded
    assert all(c[1] == {"battle_scout"} for c in calls)


def test_next_that_does_not_reach_searching_stops_and_leaves(monkeypatch):
    calls = _patched(monkeypatch, {"gold": 1, "elixir": 1, "dark": 1}, go_result=None)
    r = attack.attack_once(Dev(after=0))
    assert not r["ok"] and "Next" in r["why"]
    assert [c[0] for c in calls].count(attack.NEXT_BTN) == 1  # no second paid search


class SpeedDev:
    def __init__(self, frame):
        self.f, self.taps = frame, []

    def frame(self):
        return self.f

    def tap(self, x, y):
        self.taps.append((x, y))


def test_speed_label_reads_the_1x_button_on_a_real_frame():
    assert attack.speed_label(cv2.imread(str(F / "battle__02.jpg"))) == 1


def test_speed_up_taps_exactly_once_and_only_on_1x(monkeypatch):
    monkeypatch.setattr(attack.time, "sleep", lambda s: None)
    d = SpeedDev(cv2.imread(str(F / "battle__02.jpg")))
    assert attack.speed_up(d, log=lambda m: None) and d.taps == [attack.SPEED_TAP]
    monkeypatch.setattr(attack, "speed_label", lambda f: 4)  # already 4x: a second tap would drop it back to 1x
    d2 = SpeedDev(cv2.imread(str(F / "battle__02.jpg")))
    assert attack.speed_up(d2, log=lambda m: None) and d2.taps == []
    monkeypatch.setattr(attack, "speed_label", lambda f: 0)  # unreadable label: never tapped
    assert not attack.speed_up(d2, log=lambda m: None) and d2.taps == []


def test_wait_result_taps_the_speed_button_once_per_battle(monkeypatch):
    monkeypatch.setattr(attack.time, "sleep", lambda s: None)
    d = SpeedDev(cv2.imread(str(F / "battle__02.jpg")))
    n = {"i": 0}

    def fake_classify(f):
        n["i"] += 1
        return "battle" if n["i"] < 6 else "battle_result_mp"

    monkeypatch.setattr(attack.screens, "classify", fake_classify)
    assert attack.wait_result(d, timeout=30, log=lambda m: None) == "battle_result_mp"
    assert d.taps == [attack.SPEED_TAP]  # the label never changes in this fake, but the bot taps only once


def test_reward_banner_detected():
    import cv2
    f = cv2.imread("tests/frames/battle_reward__01.png")
    assert attack.reward_up(f)
    assert not attack.reward_up(cv2.imread("tests/frames/bar_electro_army.png"))


def test_a_swallowed_speed_tap_is_sent_once_more_and_no_further(monkeypatch):
    monkeypatch.setattr(attack.time, "sleep", lambda s: None)
    monkeypatch.setattr(attack, "SPEED_RETRY", -1)
    d = SpeedDev(cv2.imread(str(F / "battle__02.jpg")))
    n = {"i": 0}

    def fake_classify(f):
        n["i"] += 1
        return "battle" if n["i"] < 12 else "battle_result_mp"

    monkeypatch.setattr(attack.screens, "classify", fake_classify)
    attack.wait_result(d, timeout=30, log=lambda m: None)
    assert d.taps == [attack.SPEED_TAP] * 2
