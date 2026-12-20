"""Build list reader + upgrade guards on committed frames (OCR: macOS only)."""
from pathlib import Path

import cv2

F = Path(__file__).parent / "frames" / "screens"


def rows(n):
    from vision import build_list
    return build_list.read_rows(cv2.imread(str(F / n)))


def test_rows_names_costs_and_currencies():
    r = {x["name"].lower(): x for x in rows("build_menu__04.jpg")}
    c = r["glan castle"] if "glan castle" in r else next(v for k, v in r.items() if "castle" in k)
    assert c["cost"] == 31500000 and c["currency"] == "elixir"  # Clan Castle: elixir (pink drop)
    fire = next(v for k, v in r.items() if "firecracker" in k)
    assert fire["cost"] == 32000000 and fire["currency"] == "gold"


def test_hero_rows_cost_dark_elixir_and_spring_trap_gold():
    r = rows("build_menu__05.jpg")
    heroes = [x for x in r if x["cost"] == 500000 and x["currency"] == "dark"]
    assert len(heroes) >= 3
    spring = next(x for x in r if "trap" in x["name"].lower())
    assert spring["cost"] == 130000 and spring["currency"] == "gold"


def test_affordable_filters_by_currency_budget_and_group_rows():
    from modules import upgrade
    rs = rows("build_menu__05.jpg")
    res = {"gold": 22000000, "elixir": 4700000, "dark": 374000}
    names = [x["name"].lower() for x in upgrade.affordable(rs, res)]
    assert not any("wall x" in n for n in names)  # group upgrades are skipped
    assert all(x["cost"] <= res[x["currency"]] for x in upgrade.affordable(rs, res))
    assert not any(x["currency"] == "dark" and x["cost"] == 500000 for x in upgrade.affordable(rs, res))  # 500k dark > 374k
    assert any("minion" in n for n in names)  # 260k dark is within budget
