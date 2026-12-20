import pytest

from modules import army
from tools.army import parse


def test_parse():
    assert parse("troops: electro dragon x11, minion x11; spells: rage x5, freeze; siege: stone slammer 1") == {
        "troops": {"electro dragon": 11, "minion": 11}, "spells": {"rage": 5, "freeze": 1}, "siege": {"stone slammer": 1}}
    with pytest.raises(ValueError):
        parse("walls: 3")


def test_resolve_names():
    assert army.resolve("troops", "e-drag")["name"] == "Electro Dragon"
    assert army.resolve("spells", "rage")["name"] == "Rage Spell"
    assert army.resolve("siege", "slammer")["name"] == "Stone Slammer"
    assert army.resolve("troops", "zzzz") is None
