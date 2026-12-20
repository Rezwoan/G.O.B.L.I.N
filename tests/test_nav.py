from pathlib import Path

import cv2

from engine import nav

F = Path(__file__).parent / "frames" / "screens"
CAP = Path(__file__).parent.parent / "captures"  # git-ignored real frames; chat shows clan member names so it is never committed
LOCAL = {"chat__01.jpg": "nav_0034_chat.png", "request_dialog__01.jpg": "nav_0055_request_dialog.png"}


def load(n):
    if n in LOCAL:
        import pytest
        if not (CAP / LOCAL[n]).exists():
            pytest.skip("needs the local capture " + LOCAL[n])
        return cv2.imread(str(CAP / LOCAL[n]))
    return cv2.imread(str(F / n))


class Scripted:
    """frame() returns the next scripted frame (the last one repeats); tap() just records."""
    def __init__(self, names):
        self.f, self.i, self.taps = [load(n) for n in names], 0, []

    def frame(self):
        r = self.f[min(self.i, len(self.f) - 1)]
        self.i += 1
        return r

    def tap(self, x, y):
        self.taps.append((x, y))


def test_go_ignores_the_screen_we_tapped_from(monkeypatch):
    monkeypatch.setattr(nav.time, "sleep", lambda s: None)
    # before-tap frame, then the old screen lingers for 2 polls, then home
    d = Scripted(["battle_menu__01.jpg", "battle_menu__01.jpg", "battle_menu__01.jpg", "home__01.jpg"])
    assert nav.go(d, (1885, 85), {"battle_menu", "home"}) == "home"


def test_wait_for_times_out_with_none(monkeypatch):
    monkeypatch.setattr(nav.time, "sleep", lambda s: None)
    t = iter(range(100))
    monkeypatch.setattr(nav.time, "time", lambda: next(t))
    assert nav.wait_for(Scripted(["shop__01.jpg"]), {"home"}, timeout=5) is None


class Seq(Scripted):
    """Frame changes only after an input (tap/key), like the real game."""
    def __init__(self, names):
        super().__init__(names)
        self.i, self.keys = 0, []

    def frame(self):
        return self.f[min(self.i, len(self.f) - 1)].copy()

    def tap(self, x, y):
        super().tap(x, y); self.i += 1

    def key(self, k):
        self.keys.append(k); self.i += 1

    def pinch(self, *a):  # a pinch changes the camera, not the screen state: frames do not advance in these scripted tests
        self.pinches = getattr(self, "pinches", 0) + 1


def test_to_home_closes_a_known_popup_with_back(monkeypatch):
    monkeypatch.setattr(nav.time, "sleep", lambda s: None)
    d = Seq(["shop__01.jpg", "home__01.jpg"])
    assert nav.to_home(d) is True and d.keys == [4] and d.taps == []


def test_to_home_walks_two_levels(monkeypatch):
    monkeypatch.setattr(nav.time, "sleep", lambda s: None)
    d = Seq(["army_review__01.jpg", "battle_menu__01.jpg", "home__01.jpg"])
    assert nav.to_home(d) is True and d.taps == [(1854, 97), (1885, 85)]


def test_to_home_never_touches_battle_or_unknown_screens(monkeypatch):
    monkeypatch.setattr(nav.time, "sleep", lambda s: None)
    for n in ("battle__01.jpg", "battle_scout__01.jpg", "end_battle_dialog__01.jpg", "battle_result__01.jpg"):
        d = Seq([n]); assert nav.to_home(d) is False and d.taps == [] and d.keys == []
    import numpy as np
    d = Seq(["home__01.jpg"]); d.f = [np.zeros((1080, 1920, 3), np.uint8)]
    assert nav.to_home(d) is False and d.taps == [] and d.keys == []


def test_to_home_deselects_a_building_on_empty_grass(monkeypatch):
    monkeypatch.setattr(nav.time, "sleep", lambda s: None)
    import cv2
    sel = cv2.imread(str(F / "building_selected__01.jpg"))
    d = Seq(["home__01.jpg", "home__01.jpg"]); d.f = [sel, load("home__01.jpg")]
    assert nav.to_home(d) is True and len(d.taps) == 1
    x, y = d.taps[0]; assert 200 <= x <= 1550 and 200 <= y <= 700  # inside the safe ground box, above the selection bar
    assert d.pinches == 2  # zoomed out to the minimum (two unchanged pinches) BEFORE picking grass


def test_go_does_not_tap_from_the_wrong_screen():
    d = Seq(["home__01.jpg"])
    assert nav.go(d, (1885, 85), {"home"}, src={"battle_menu"}) is None and d.taps == []


def test_no_close_tap_lands_on_a_home_button():  # a close tap on a stale screen must not hit Battle/Build/Shop
    from vision import screens
    boxes = [b for st, anchors in screens._BOXES if st == "home" for _, b in anchors]
    boxes.append((1818 - 90, 540 - 90, 1818 + 90, 540 + 90))  # Shop button
    for s, how in nav.CLOSE.items():
        if how != "back" and s != "war_map":  # war_map's Return Home (123,960) sits where home's Battle button is: on a stale frame it would only open the Battle menu (harmless, to_home taps from a fresh frame)
            assert not any(x0 <= how[0] <= x1 and y0 <= how[1] <= y1 for x0, y0, x1, y1 in boxes), (s, how)


def test_army_status_walks_there_reads_and_returns_home(monkeypatch):
    from modules import home as mhome
    monkeypatch.setattr(nav.time, "sleep", lambda s: None); monkeypatch.setattr(mhome.time, "sleep", lambda s: None)
    d = Seq(["home__01.jpg", "battle_menu__01.jpg", "army_review__01.jpg", "battle_menu__01.jpg", "home__01.jpg"])
    r = mhome.army_status(d)
    assert r and r["troops"] == (352, 352) and d.taps[:2] == [(125, 965), (150, 1020)]
    assert d.i == 4  # four taps in: Battle, Edit Army, army X, menu outside tap -> home


def test_army_status_refuses_when_not_home_and_taps_nothing(monkeypatch):
    from modules import home as mhome
    monkeypatch.setattr(nav.time, "sleep", lambda s: None)
    d = Seq(["battle__01.jpg"])
    assert mhome.army_status(d) is None and d.taps == []


def test_request_troops_walks_chat_dialog_send_and_home(monkeypatch):
    from modules import clan
    monkeypatch.setattr(nav.time, "sleep", lambda s: None)
    d = Seq(["home__01.jpg", "chat__01.jpg", "request_dialog__01.jpg", "chat__01.jpg", "home__01.jpg"])  # frame index advances with each tap
    r = clan.request_troops(d)
    assert r == {"ok": True, "sent": True} and d.taps == [(105, 540), (654, 1025), (1170, 742)] and d.keys == [4]  # chat frames here show the war card: BACK closes it with the chat


def test_request_troops_cancels_and_goes_home_when_no_dialog(monkeypatch):
    from modules import clan
    monkeypatch.setattr(nav.time, "sleep", lambda s: None)
    t = iter(range(1000)); monkeypatch.setattr(nav.time, "time", lambda: next(t))
    d = Seq(["home__01.jpg", "chat__01.jpg", "chat__01.jpg", "home__01.jpg"])  # the request button does nothing
    r = clan.request_troops(d)
    assert not r["ok"] and "no request dialog" in r["why"] and (1170, 742) not in d.taps


def test_request_cooldown_dialog_is_closed_never_paid(monkeypatch):
    from modules import clan
    monkeypatch.setattr(nav.time, "sleep", lambda s: None)
    cool = CAP / "nav_0070_after_fail.png"
    if not cool.exists():
        import pytest; pytest.skip("needs the local capture nav_0070")
    LOCAL["cool__01.jpg"] = "nav_0070_after_fail.png"
    d = Seq(["home__01.jpg", "chat__01.jpg", "cool__01.jpg", "chat__01.jpg", "home__01.jpg"])
    r = clan.request_troops(d)
    assert not r["ok"] and "cooldown" in r["why"] and d.taps[2] == (1350, 327)  # third tap is the X
    assert all(not (500 <= x <= 1150 and 400 <= y <= 780) for x, y in d.taps[2:])  # nothing near the green gem button (centre ~ (957,682))


def test_to_home_reloads_after_the_inactivity_dialog(monkeypatch):
    monkeypatch.setattr(nav.time, "sleep", lambda s: None)
    d = Seq(["home__01.jpg"]); d.f = [cv2.imread(str(F.parent / "inactivity_dialog__20261218-203637-202.png")), load("home__01.jpg"), load("home__01.jpg")]
    assert nav.to_home(d) is True and d.taps == [(607, 642)]  # RELOAD GAME
