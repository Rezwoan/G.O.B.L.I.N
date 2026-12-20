"""Screen classifier: classify(frame) -> state name or None (unknown -> the engine stops and logs, never guess-taps).
One ordered table of states; a state matches when ALL its anchors match. Overlays come first and `home` last, because many
overlays leave the home HUD visible. Anchors are static UI chrome only (never names, loot or timers). Templates:
templates/screens/<state>_<anchor>.png, cut from real 1920x1080 frames (provenance in templates/README.md)."""
from pathlib import Path
from engine.recovery import RULES
from vision import match

_DIR = Path(__file__).resolve().parent.parent / "templates" / "screens"
_PAD = 30  # roi = template box + 30 px margin (a few px of screen shift or camera jitter must still match)
_DIM = 30  # max |mean gray(patch) - mean gray(template)|: a dimmed HUD behind a popup matches by shape but is NOT that screen

# state -> [(anchor, template box (x0,y0,x1,y1) in the source frame)], first anchor = the cheapest/most discriminating
_BOXES = [
    ("confirm_exit", [("title", (765, 292, 1155, 352)), ("cancel", (570, 620, 930, 773))]),  # BACK on the bare village asks "quit the game?": Cancel is the only safe answer
    ("star_bonus", [("title", (615, 192, 1305, 255)), ("claim", (815, 795, 1107, 903))]),  # 5-star daily Star Bonus popup: free loot to the Treasury, Claim
    # Star Bonus Snack Pack after a battle (free reward): 1) closed pack with the rolling-pin progress strip, tap it; 2) reveal with Continue
    ("snack_pack", [("pancakes", (75, 585, 375, 795)), ("bowl", (1627, 427, 1905, 600))]),  # reward scene (tap the pack until it opens; 2 stars = 1 tap, 5 stars = 4 taps + Skip)
    ("snack_reveal", [("continue", (780, 874, 1102, 978)), ("delivered", (577, 800, 1302, 840))]),
    ("rate_dialog", [("title", (513, 425, 863, 478)), ("later", (513, 620, 600, 662))]),  # Android "Rate Clash of Clans" popup, appears after an attack
    ("end_battle_dialog", [("title", (740, 290, 1160, 370)), ("cancel", (570, 625, 930, 760)), ("okay", (980, 625, 1340, 760))]),
    ("battle_result_mp", [("return_home", (837, 877, 1086, 985)), ("you_got", (915, 432, 1010, 462))]),  # multiplayer result: loot + troops expended, Return Home lower than in Practice
    ("battle_result", [("return_home", (850, 750, 1100, 860)), ("total_damage", (891, 138, 1035, 162))]),
    ("searching", [("title", (630, 565, 1290, 620)), ("return_home", (30, 860, 225, 1050))]),
    # not anchored on "Boost Heroes": an "Army Boosted" snack badge pushes that button 320 px right (found live, the scout screen read unknown)
    ("battle_scout", [("next", (1610, 745, 1860, 870)), ("end_battle", (30, 808, 245, 880))]),
    ("battle_mp", [("surrender", (27, 810, 247, 877)), ("overall_damage", (1630, 790, 1850, 830))]),  # multiplayer battle after the first deploy: Surrender instead of End Battle
    ("battle", [("end_battle", (30, 808, 245, 880)), ("overall_damage", (1630, 790, 1850, 830))]),
    ("war_card", [("title", (1027, 483, 1253, 528)), ("go", (1024, 702, 1260, 773))]),  # clan war popup that appears over the chat when a war runs
    # "All builders are busy!": the only button is GEMS. Known so it can be closed by its X; nothing may ever tap the green button.
    ("builders_busy", [("title", (715, 285, 1200, 385))]),
    # "Request Now!": offers to skip the request cooldown for GEMS. Known only so it can be closed (X); nothing may ever tap its green button.
    ("request_cooldown", [("title", (740, 290, 1180, 355)), ("close_x", (1295, 280, 1405, 375))]),
    ("request_dialog", [("title", (600, 90, 1320, 142)), ("cancel", (577, 675, 915, 818)), ("send", (1005, 675, 1343, 818))]),  # chat -> request button
    ("donate_dialog", [("title", (780, 40, 1210, 95)), ("donated_strip", (775, 810, 1060, 850))]),
    ("chat", [("collapse_arrow", (735, 425, 840, 555)), ("request_bar", (360, 980, 720, 1065))]),
    ("war_map", [("war_details", (1695, 870, 1896, 1050)), ("home_arrow", (1710, 465, 1845, 615))]),
    ("bb_start_attack", [("title", (780, 174, 1185, 240)), ("find_now", (1236, 645, 1620, 780))]),
    ("shop", [("tabs", (480, 36, 1000, 165)), ("close_x", (1800, 30, 1890, 115))]),
    ("season_calendar", [("tabs", (548, 705, 1373, 780)), ("close_x", (1770, 30, 1870, 100))]),  # full-screen news/season calendar (event tray, 2nd icon)
    ("events", [("title", (864, 51, 1056, 99)), ("close_x", (1540, 40, 1620, 115))]),
    ("magic_items", [("tab_items", (600, 120, 800, 155)), ("tab_emotes", (1130, 120, 1300, 155)), ("close_x", (1790, 100, 1850, 165))]),
    ("magic_snacks", [("card_top", (1090, 705, 1290, 745)), ("info_1", (1236, 708, 1277, 747)), ("info_2", (1468, 708, 1512, 747))]),
    # "Upgrade X to Level N?" with two confirm buttons: LEFT = a magic item (Hammer of Building), RIGHT = pay with resources. Gems never appear here.
    ("upgrade_dialog", [("time", (1535, 893, 1710, 935)), ("close_x", (1668, 40, 1740, 125))]),
    ("build_menu", [("layout_hand", (1270, 815, 1350, 900)), ("close_x", (1860, 8, 1914, 64))]),
    # the Settings sub-pages hold Delete Account / Change Name and My Clan holds Leave: own states so the engine can only back out of them
    ("profile_more_settings", [("delete_row", (405, 255, 665, 305))]),
    ("profile_settings", [("tab", (1410, 42, 1628, 142))]),
    ("profile_my_clan", [("tab", (455, 42, 672, 142))]),
    ("profile", [("inbox", (1190, 60, 1370, 115)), ("close_x", (1635, 45, 1715, 125))]),
    ("army_attack", [("button", (1520, 925, 1880, 1000))]),  # pre-attack review: its Attack! button spends the search cost
    ("army_edit", [("squads", (45, 607, 368, 645)), ("my_army", (300, 90, 475, 125))]),  # troop card tapped: red minus badges + the unit drawer
    ("army_review", [("my_army", (300, 90, 475, 125)), ("cookbook", (1415, 90, 1585, 125)), ("close_x", (1822, 62, 1888, 130))]),
    ("battle_menu", [("multiplayer", (118, 70, 330, 106)), ("single_player", (487, 70, 726, 106)), ("practice", (908, 70, 1062, 106))]),
    # a selected building/obstacle shows an undimmed action bar (Info, Upgrade, Remove...): the bar is centred so its x moves, hence the wide roi
    ("building_selected", [("info", (508, 788, 582, 915), (100, 700, 1800, 1000))]),
    ("builder_base_home", [("battle", (30, 868, 224, 1062)), ("build", (1698, 868, 1890, 1060))]),
    # shortcut: an UNDIMMED popup that is not in this table (e.g. a toast over the village) still classifies as home, because the HUD behind it
    # is unchanged; upgrade by adding the popup as a state when one is met (magic_snacks was exactly this case until its anchors were fixed)
    ("home", [("battle", (30, 868, 224, 1062)), ("build", (1698, 868, 1890, 1060))]),
]


def _pad(b):
    return max(0, b[0] - _PAD), max(0, b[1] - _PAD), min(1920, b[2] + _PAD), min(1080, b[3] + _PAD)


def _load():
    table = [(r.name, [(match.load(str(r.template)), r.roi)]) for r in RULES]  # inactivity dialog: reuse the recovery template
    for state, anchors in _BOXES:
        # builder_base_home has its own Battle (crossed axes) template; its Build button is the same art as home's
        table.append((state, [(match.load(str(_DIR / f"{'home' if a[0] == 'build' else state}_{a[0]}.png")), a[2] if len(a) > 2 else _pad(a[1])) for a in anchors]))
    return table


_TABLE = _load()


def _hit(gray, tpl, roi):
    h = match.find(gray, tpl, roi, 0.9)
    if not h:
        return False
    x, y = h[1][0] - tpl.shape[1] // 2, h[1][1] - tpl.shape[0] // 2
    return abs(float(gray[y:y + tpl.shape[0], x:x + tpl.shape[1]].mean()) - float(tpl.mean())) <= _DIM


def classify(frame):
    """State name for a BGR 1920x1080 frame, or None when no state's anchors all match."""
    gray = match.prep(frame)
    for state, anchors in _TABLE:
        if all(_hit(gray, tpl, roi) for tpl, roi in anchors):
            return state
    return None
