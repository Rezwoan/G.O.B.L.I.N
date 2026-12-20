"""Resource OCR on committed real frames (whichever engine this system uses)."""
from pathlib import Path

import cv2

FRAMES = Path(__file__).parent / "frames"


def test_home_resources():
    from vision import ocr
    f = cv2.imread(str(FRAMES / "screens" / "home__01.jpg"))
    assert ocr.read_resources(f) == {"gold": 22095631, "elixir": 4638525, "dark": 372872, "gems": 955}


def test_gems_plus_button_and_dash_separator():  # nav_0043: '+' next to gems, '372-872' for the dark bar
    from vision import ocr
    f = cv2.imread(str(FRAMES / "screens" / "home__02.jpg"))
    r = ocr.read_resources(f)
    assert r == {"gold": 22093831, "elixir": 4638525, "dark": 372872, "gems": 955}  # dark was read as "372-872"


def test_builders_and_lab_counters():
    from vision import ocr
    f = cv2.imread(str(FRAMES / "screens" / "home__01.jpg"))
    assert ocr.read_builders(f) == {"builders": (2, 6), "lab": (0, 1)}
    assert ocr.read_builders(cv2.imread(str(FRAMES / "screens" / "shop__01.jpg"))) == {}


def test_army_counters():
    from vision import ocr
    want = {"heroes": (4, 4), "troops": (352, 352), "spells": (11, 11), "siege": (3, 3), "cc": [(55, 55), (4, 4), (1, 2)]}
    for n in ("army_review__01.jpg", "army_attack__01.jpg"):  # the siege row's icon is read as a stray glyph: must still parse
        assert ocr.read_army(cv2.imread(str(FRAMES / "screens" / n))) == want
    assert ocr.read_army(cv2.imread(str(FRAMES / "screens" / "army_review__02.jpg"))) == {}  # Saved Recipes tab: no counters


def test_scouting_loot_with_2x_event_icons():
    from vision import ocr
    f = cv2.imread(str(FRAMES / "screens" / "battle_scout__01.jpg"))  # "1088 806" is read without the thousands gap in the first group
    assert ocr.read_loot(f) == {"gold": 1088806, "elixir": 1084218, "dark": 16806}
    assert ocr.read_loot(cv2.imread(str(FRAMES / "screens" / "home__01.jpg"))) == {}


def test_loot_assigns_rows_by_position_and_rejects_dropped_digits():
    from vision import ocr
    f = cv2.imread(str(FRAMES / "screens" / "battle_scout__01.jpg"))
    g = f.copy(); g[130:195, 90:275] = 0  # gold row gone: elixir must NOT be reported as gold
    assert ocr.read_loot(g) == {}
    d = f.copy(); d[250:310, 90:275] = 0  # dark row gone: gold and elixir stay correct
    assert ocr.read_loot(d) == {"gold": 1088806, "elixir": 1084218}
    import re
    assert not re.fullmatch(ocr._NUM, "1 08 806") and re.fullmatch(ocr._NUM, "1088 806") and re.fullmatch(ocr._NUM, "16 806")


def test_resources_survive_an_unreadable_gems_row_and_never_shift():
    from vision import ocr
    f = cv2.imread(str(FRAMES / "screens" / "home__01.jpg"))
    g = f.copy(); g[250:300, 1480:1920] = 0  # gems row gone
    r = ocr.read_resources(g)
    assert r == {"gold": 22095631, "elixir": 4638525, "dark": 372872}
    h = f.copy(); h[30:80, 1480:1920] = 0  # gold row gone: nothing may be relabelled
    assert ocr.read_resources(h) == {}


def test_resource_number_split_by_the_bar_fill_is_rejoined():
    from vision import ocr
    f = cv2.imread(str(FRAMES / "screens" / "battle_result_mp__02.jpg"))
    assert ocr.read_resources(f) == {"gold": 25234934, "elixir": 9715445, "dark": 406623}  # was elixir 9,715 (fragment '445' dropped)
