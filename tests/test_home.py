"""Home village: bubbles, collect_all and zoom_out on committed frames with a fake device."""
from pathlib import Path

import cv2

from modules import home as mhome
from vision import home as vhome

F = Path(__file__).parent / "frames" / "screens"
load = lambda n: cv2.imread(str(F / n))


def counts(n):
    return {k: len(v) for k, v in vhome.bubbles(load(n)).items()}


def test_bubbles_counts_on_real_frames():
    assert counts("home__01.jpg") == {"gold": 7, "elixir": 7, "dark": 3}
    assert counts("home__03.jpg") == {"gold": 0, "elixir": 0, "dark": 0}  # everything just collected


def test_pink_and_black_drops_are_told_apart():  # gray shape match alone confuses them (0.82)
    c = counts("home__02.jpg")
    assert c["dark"] == 3 and c["elixir"] == 7


class Fake:
    """Taps on a bubble of a kind switch to the cleared frame; counts taps."""
    def __init__(self, before, after):
        self.cur, self.after, self.taps = before, after, []

    def frame(self):
        return self.cur.copy()

    def tap(self, x, y):
        self.taps.append((x, y))
        self.cur = self.after


def test_collect_all_taps_once_per_kind_and_verifies(monkeypatch):
    monkeypatch.setattr(mhome.time, "sleep", lambda s: None)
    d = Fake(load("home__01.jpg"), load("home__03.jpg"))
    r = mhome.collect_all(d)
    assert r["ok"] and r["collected"]["gold"] == (7, 0)
    assert len(d.taps) == 1  # the fake clears everything on the first tap; each later kind is re-detected on the fresh frame and has nothing left


def test_collect_all_refuses_when_not_home(monkeypatch):
    monkeypatch.setattr(mhome.time, "sleep", lambda s: None)
    d = Fake(load("shop__01.jpg"), load("shop__01.jpg"))
    r = mhome.collect_all(d)
    assert not r["ok"] and r["why"] == "not home" and d.taps == []


def test_collect_all_not_ok_when_bubbles_stay(monkeypatch):
    monkeypatch.setattr(mhome.time, "sleep", lambda s: None)
    d = Fake(load("home__01.jpg"), load("home__01.jpg"))  # tap does nothing
    assert not mhome.collect_all(d)["ok"]


def test_zoom_out_refuses_when_not_home():
    class D(Fake):
        def pinch(self, *a): raise AssertionError("must not pinch")
    d = D(load("battle_menu__01.jpg"), None)
    assert mhome.zoom_out(d) is None


def test_collect_all_stops_when_a_tap_leaves_home(monkeypatch):
    monkeypatch.setattr(mhome.time, "sleep", lambda s: None)
    d = Fake(load("home__01.jpg"), load("shop__01.jpg"))  # first tap opens something else
    r = mhome.collect_all(d)
    assert not r["ok"] and "left home" in r["why"] and len(d.taps) == 1


def test_every_tap_is_a_detected_spot_of_its_kind(monkeypatch):
    monkeypatch.setattr(mhome.time, "sleep", lambda s: None)
    d = Fake(load("home__01.jpg"), load("home__03.jpg"))
    mhome.collect_all(d)
    allspots = {tuple(p) for v in vhome.bubbles(load("home__01.jpg")).values() for p in v}
    assert all(t in allspots for t in d.taps)


def test_no_bubble_spot_inside_hud_zones():
    for n in ("home__01.jpg", "home__02.jpg"):
        for v in vhome.bubbles(load(n)).values():
            for x, y in v:
                assert not any(a <= x <= c and b <= y <= e for a, b, c, e in vhome.NO_TAP)


class Cam:
    """Fake camera: each pinch moves through `frames`; stays on the last (= minimum zoom)."""
    def __init__(self, frames):
        self.frames, self.i, self.pinches = frames, 0, 0

    def frame(self):
        return self.frames[self.i].copy()

    def pinch(self, *a):
        self.pinches += 1
        self.i = min(self.i + 1, len(self.frames) - 1)


def test_zoom_out_settles_after_two_unchanged_pinches(monkeypatch):
    monkeypatch.setattr(mhome.time, "sleep", lambda s: None)
    a, b = load("home__01.jpg"), load("home__02.jpg")  # two different camera views; b is "min zoom"
    c = Cam([a, b])
    assert mhome.zoom_out(c) == 3 and c.pinches == 3  # a->b changes, then b,b unchanged twice


def test_zoom_out_gives_up_when_the_picture_never_settles(monkeypatch):
    monkeypatch.setattr(mhome.time, "sleep", lambda s: None)
    a, b = load("home__01.jpg"), load("home__02.jpg")
    assert mhome.zoom_out(Cam([a, b] * 4), max_pinches=4) is None


def test_zoom_out_stops_if_a_popup_appears(monkeypatch):
    monkeypatch.setattr(mhome.time, "sleep", lambda s: None)
    assert mhome.zoom_out(Cam([load("home__01.jpg"), load("shop__01.jpg")])) is None
