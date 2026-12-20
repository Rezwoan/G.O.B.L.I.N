"""Wall upgrades and the gem offer: with no free builder nothing is tapped, and the offer itself can only be closed."""
import cv2

from engine import nav
from modules import walls
from vision import screens


class Dev:
    def __init__(self, frame=None):
        self.f, self.taps = frame, []

    def frame(self):
        return self.f

    def tap(self, x, y):
        self.taps.append((x, y))


def test_no_free_builder_means_no_tap_at_all(monkeypatch):
    monkeypatch.setattr(walls.ocr, "read_resources", lambda f: {"gold": 20_000_000, "elixir": 20_000_000})
    monkeypatch.setattr(walls.ocr, "read_builders", lambda f: {"builders": (0, 6)})
    d = Dev()
    r = walls.upgrade_round(d, log=lambda m: None)
    assert r["ok"] and r["upgraded"] == 0 and "builder" in r["blocked"] and d.taps == []


def test_the_gem_offer_is_known_and_only_ever_closed_by_its_x(monkeypatch):
    monkeypatch.setattr(walls.time, "sleep", lambda s: None)
    f = cv2.imread("tests/frames/screens/builders_busy__01.jpg")
    assert screens.classify(f) == "builders_busy"
    d = Dev(f)
    assert walls._close_busy(d) and d.taps == [nav.CLOSE["builders_busy"]]
    assert not walls._dialog_up(d)  # so neither Cancel nor Okay is ever sent on it


def _bar(name):
    d = Dev(cv2.imread(f"tests/frames/{name}.jpg"))
    return d, walls.bar_buttons(d)


def test_a_red_price_is_never_white_and_the_total_is_read_off_the_button_wherever_it_is():
    for name, unaffordable in (("walls_bar_normal", "elixir"), ("walls_bar_few", "elixir"), ("walls_bar_many", None)):
        d, b = _bar(name)
        for cur in ("gold", "elixir"):
            assert walls.price_white(d.f, b[cur]) == (cur != unaffordable), (name, cur)
            if cur != unaffordable:
                assert walls._pay_total(d, b[cur]) == (10_000_000 if name == "walls_bar_many" else 3_000_000), (name, cur)


def test_no_grass_is_picked_on_the_gem_dialog():
    from vision import home
    f = cv2.imread("tests/frames/screens/builders_busy__01.jpg")
    assert home.empty_ground(f) is None  # the flat green gem button used to win as "the most uniform grass"


def test_filter_buttons_are_only_tapped_with_the_popup_on_the_build_panel():
    d = Dev(cv2.imread("tests/frames/screens/build_menu__01.jpg"))  # panel without the popup: that spot is the gems "+"
    assert not walls._filter_tap(d, "elixir") and d.taps == []


def test_filter_buttons_are_tapped_on_the_real_popup_although_it_does_not_classify():
    d = Dev(cv2.imread("tests/frames/walls_filter_popup.jpg"))
    assert walls._popup_open(d) and walls._filter_tap(d, "gold") and d.taps == [walls.F_BTN["gold"]]


def test_an_empty_storage_reads_as_zero_and_a_number_ending_in_zero_does_not():
    from vision import ocr
    f = cv2.imread("tests/frames/hud_zero_elixir.png")
    res = ocr.read_resources(f)
    assert (res["gold"], res["elixir"], res["dark"]) == (31_500_000, 0, 241_682)
    assert not ocr._is_zero(f, "gold")  # 31 500 000
    f[122:142, 1770:1785] = 255  # a digit left of the zero: not a lone zero any more
    assert not ocr._is_zero(f, "elixir")


def test_resources_read_with_a_stray_dash_and_a_missing_thousands_gap():
    from vision import ocr
    res = ocr.read_resources(cv2.imread("tests/frames/hud_stray_dash.png"))
    assert (res["gold"], res["elixir"], res["dark"]) == (3_500_000, 180_073, 241_735)


def test_money_left_after_a_level_runs_out_buys_the_next_level(monkeypatch):
    calls = []
    batches = [{"ok": True, "upgraded": 2, "spent": 8_000_000, "cost": 4_000_000},  # only 2 walls left at this level
               {"ok": True, "upgraded": 4, "spent": 20_000_000, "cost": 5_000_000}]
    monkeypatch.setattr(walls.ocr, "read_resources", lambda f: {"gold": 31_000_000, "elixir": 0, "dark": 0})
    monkeypatch.setattr(walls, "builders_free", lambda d: 1)
    monkeypatch.setattr(walls, "upgrade_batch", lambda d, log, reserve, only: calls.append(only) or batches[len(calls) - 1])
    r = walls.upgrade_round(Dev(None))
    assert calls == ["gold", "gold"] and r["upgraded"] == 6 and r["spent"] == 28_000_000


def test_a_dropped_cheap_row_is_looked_for_again_and_a_misread_badge_does_not_hide_it(monkeypatch, tmp_path):
    row = lambda n, cost: {"name": f"Wall x {n}", "cost": cost, "currency": "gold", "y": cost // 10_000}
    reads = iter([[row(17, 5_000_000)], [], [], [row(3, 4_000_000)], [], []])  # the 4M row is missed on the first scan
    (tmp_path / "walls.json").write_text('{"rows": [{"cost": 4000000}]}')
    monkeypatch.setattr(walls, "PROGRESS", tmp_path / "walls.json")
    monkeypatch.setattr(walls, "_read", lambda d: next(reads))
    monkeypatch.setattr(walls, "_level", lambda f, y: 76 if y == 400 else 17)  # '16' read as '76'
    monkeypatch.setattr(walls, "to_top", lambda d: None)
    monkeypatch.setattr(walls.upgrade, "scroll", lambda d, *a: None)
    monkeypatch.setattr(walls.time, "sleep", lambda s: None)
    assert [r["cost"] for r in walls.wall_rows(Dev(None))] == [4_000_000, 5_000_000]


def test_a_digit_read_as_a_letter_is_read_again_zoomed():
    from vision import ocr
    res = ocr.read_resources(cv2.imread("tests/frames/hud_five_as_s.png"))
    assert (res["gold"], res["elixir"]) == (11_909_516, 9_543_310)


def test_the_one_wall_screen_is_confirmed_only_for_the_right_price_resource_and_level(monkeypatch):
    f = cv2.imread("tests/frames/wall_single_dialog.jpg")  # 'Upgrade Wall to Level 18?' Confirm 6 000 000 elixir
    assert walls.refuse_single(f, 6_000_000, "elixir") is None
    assert "not in gold" in walls.refuse_single(f, 6_000_000, "gold")
    assert "wanted" in walls.refuse_single(f, 5_000_000, "elixir")
    monkeypatch.setattr(walls.settings, "load", lambda: {"wall_max_level": 17})
    assert "title" in walls.refuse_single(f, 6_000_000, "elixir")
    assert "title" in walls.refuse_single(cv2.imread("tests/frames/screens/builders_busy__01.jpg"), 6_000_000, "elixir")


def test_the_army_editor_only_answers_okay_to_a_remove_dialog():
    from modules import army
    assert army.removing(cv2.imread("tests/frames/army_remove_dialog.jpg"))
    assert not army.removing(cv2.imread("tests/frames/screens/builders_busy__01.jpg"))
    assert not army.removing(cv2.imread("tests/frames/screens/end_battle_dialog__01.jpg"))


def test_the_pay_button_is_refused_unless_price_total_and_resources_all_agree():
    d, b = _bar("walls_bar_normal")  # gold price white (3M), elixir price red
    assert walls.refuse_to_pay(d, b["gold"], 3_000_000, 5_000_000) is None
    assert "white" in walls.refuse_to_pay(d, b["elixir"], 3_000_000, 5_000_000)
    assert "shows" in walls.refuse_to_pay(d, b["gold"], 6_000_000, 9_000_000)
    assert "more than" in walls.refuse_to_pay(d, b["gold"], 3_000_000, 2_000_000)


def test_the_selected_wall_title_survives_ocr_slips_and_nothing_else_passes():
    for title in ("wall (level 19)", "wall (lever 18)", "wali (level 19)"):
        assert walls.SELECTED_WALL.search(title), title
    for title in ("wizard tower (level 18)", "wall wrecker (level 5)", "air sweeper (level 7)", ""):
        assert not walls.SELECTED_WALL.search(title), title


def test_the_many_walls_dialog_is_recognised_and_its_total_and_resource_are_read():
    d = cv2.imread("tests/frames/walls_multi_dialog.jpg")  # '... selected Walls for 20000000 Gold?'

    class F:
        def frame(self):
            return d

    text = walls._text(F(), walls.DIALOG_BOX)
    assert walls._dialog_up(F()) and walls._num(text) == 20_000_000 and "gold" in text.lower()
