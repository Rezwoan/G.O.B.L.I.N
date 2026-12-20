from modules import farm, settings


def cfg(**kw):
    return settings.clean(kw)


CAP = {"gold": 30_000_000, "elixir": 30_000_000, "dark": 500_000}


def test_storages_ready_any_all_and_choice():
    res = {"gold": 27_000_000, "elixir": 5_000_000, "dark": 100_000}
    assert farm.storages_ready(cfg(), res, CAP)                                   # gold alone is enough ('any', gold+elixir ticked)
    assert not farm.storages_ready(cfg(storage_rule="all"), res, CAP)             # elixir is low
    assert not farm.storages_ready(cfg(storage_gold=False, storage_elixir=True), res, CAP)
    assert farm.storages_ready(cfg(storage_gold=False, storage_elixir=False, storage_dark=True), {**res, "dark": 480_000}, CAP)
    assert not farm.storages_ready(cfg(spend_at=95), res, CAP)


def test_is_full_per_resource_thresholds():
    r = {"loot": {"gold": 500_000, "elixir": 500_000, "dark": 8_000}, "delta": {"gold": 10_000, "elixir": 400_000, "dark": 100}}
    assert farm.is_full(r, "gold") and not farm.is_full(r, "elixir") and farm.is_full(r, "dark")
    assert not farm.is_full({"loot": {"dark": 1_000}, "delta": {"dark": 0}}, "dark")  # a base with almost no dark proves nothing


def test_a_missing_gain_reading_is_not_a_full_storage():
    from modules import farm
    assert not farm.is_full({"loot": {"gold": 1_000_000}, "delta": None}, "gold")


def test_rest_only_when_every_chosen_storage_is_truly_full():
    from modules import farm, settings
    cfg = {**settings.DEFAULTS, "storage_gold": True, "storage_elixir": True, "storage_dark": False}
    cap = {"gold": 30_000_000, "elixir": 30_000_000, "dark": 500_000}
    top = {"gold": 30_000_000, "elixir": 29_500_000}
    assert farm.nothing_to_gain(cfg, top, cap, {"gold", "elixir"})
    assert not farm.nothing_to_gain(cfg, top, cap, {"gold"})  # elixir still grew
    assert not farm.nothing_to_gain(cfg, {"gold": 12_000_000, "elixir": 29_500_000}, cap, {"gold", "elixir"})  # a weak attack, not a full store
