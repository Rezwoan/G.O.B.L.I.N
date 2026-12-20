import cv2
from pathlib import Path

from vision import armybar

F = Path(__file__).parent / "frames" / "screens"


def img(n):
    return cv2.imread(str(F / n))


def test_scout_bar_slots_are_found_at_the_card_pitch():
    xs = armybar.slots(img("battle_scout__02.jpg"))
    assert len(xs) >= 10 and xs[:3] == [74, 190, 306]


def test_depleted_cards_turn_grey_and_full_ones_do_not():
    f = img("battle_mp__01.jpg")  # all 10 troop cards deployed (x0), siege and heroes still full
    assert armybar.empty(f, 74) and armybar.empty(f, 538)
    assert not armybar.empty(img("battle_scout__02.jpg"), 74)


def test_layout_electro_army():
    """Real bar of the electro-dragon army (only the bar rows kept): 2 troops, a clan-castle siege, 4 heroes, 2 spells, 2 clan-castle spells."""
    f = cv2.imread("tests/frames/bar_electro_army.png")
    kinds = [k for _, k in armybar.layout(f, 2, 2)]
    assert kinds == ["troop", "troop", "siege"] + ["hero"] * 4 + ["spell", "spell", "cc_spell", "cc_spell"]


def test_siege_empty_flag():
    f = cv2.imread("tests/frames/bar_electro_army.png")
    assert armybar.siege_empty(f, 601) and not armybar.siege_empty(f, 722) and not armybar.siege_empty(f, 343)
