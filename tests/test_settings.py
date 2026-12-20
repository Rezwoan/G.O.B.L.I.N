import datetime

from modules import settings as S


def test_clean_defaults_and_coercion():
    d = S.clean({"spend_at": "250", "goal": "nonsense", "request_cc": "false", "min_dark": "15000", "bogus": 1, "active_from": "7:5", "active_to": "99:99"})
    assert d["spend_at"] == 100 and d["goal"] == "walls" and d["request_cc"] is False and d["min_dark"] == 15000 and "bogus" not in d
    assert d["active_from"] == "07:05" and d["active_to"] == "03:39"  # 99 % 24, 99 % 60
    assert S.clean({}) == S.DEFAULTS


def test_goals():
    assert S.goals(S.clean({"goal": "walls"})) == ["walls"]
    assert S.goals(S.clean({"goal": "fill", "then_walls": True})) == ["fill", "walls"]
    assert S.goals(S.clean({"goal": "upgrade", "upgrade_name": "Air Defense", "then_walls": False})) == ["upgrade:Air Defense"]
    assert S.goals(S.clean({"goal": "upgrade"})) == []


def test_active_hours():
    s = S.clean({"active_from": "22:00", "active_to": "06:00"})
    assert S.in_active_hours(s, datetime.datetime(2026, 1, 1, 23, 0)) and S.in_active_hours(s, datetime.datetime(2026, 1, 1, 5, 59))
    assert not S.in_active_hours(s, datetime.datetime(2026, 1, 1, 12, 0))
    assert S.in_active_hours(S.clean({}), datetime.datetime(2026, 1, 1, 12, 0))
