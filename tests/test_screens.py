import time
from pathlib import Path
import cv2
import numpy as np
import pytest
from vision import screens

FR = Path(__file__).resolve().parent / "frames"
# expected state = filename prefix; the older recovery/home captures are full-res PNGs in tests/frames
PATHS = sorted((FR / "screens").glob("*.jpg")) + sorted(FR.glob("inactivity_dialog__*.png")) + sorted(FR.glob("home_village__*.png"))
EXPECT = {"inactivity_dialog": "inactivity", "home_village": "home"}
# states whose real frames show player/clan/chat names: anchors were built and checked on the local originals only (captures/, git-ignored)
UNTESTED_IN_REPO = {"chat": "chat messages and member names", "profile": "player/clan names and settings", "donate_dialog": "chat names behind the dialog",
                    "war_map": "clan and opponent names",
                    "profile_settings": "Supercell ID name and tag", "profile_more_settings": "frame shows the account name in the tab strip area",
                    "profile_my_clan": "clan name and members",
                    "request_dialog": "chat messages and member names behind the dialog", "war_card": "clan names of both sides", "request_cooldown": "chat messages and member names behind the dialog"}
_cache = {}


def load(p):
    if p not in _cache:
        f = cv2.imread(str(p))
        assert f.shape == (1080, 1920, 3), p
        _cache[p] = f
    return _cache[p]


def expected(p):
    prefix = p.name.split("__")[0]
    return EXPECT.get(prefix, prefix)


@pytest.mark.parametrize("path", PATHS, ids=lambda p: p.name)
def test_replay_frame_gives_its_state(path):
    assert screens.classify(load(path)) == expected(path)


@pytest.mark.parametrize("dx,dy", [(1, 0), (0, 1), (1, 1), (-3, 2), (4, -4)])
@pytest.mark.parametrize("path", PATHS, ids=lambda p: p.name)
def test_shifted_screen_still_classified(path, dx, dy):
    assert screens.classify(np.roll(load(path), (dy, dx), axis=(0, 1))) == expected(path)


def test_every_state_has_a_test_frame_or_a_reason():
    have = {expected(p) for p in PATHS}
    table = {s for s, _ in screens._TABLE}
    assert table - have == set(UNTESTED_IN_REPO), "states without a frame must be listed in UNTESTED_IN_REPO"
    assert not set(UNTESTED_IN_REPO) & have, "state now has a frame: remove it from UNTESTED_IN_REPO"


def _dim_with_popup(f):  # unknown popup over a dimmed village: HUD matches by shape but is dark, so it must not read as home
    out = (f * 0.4).astype(np.uint8)
    out[300:700, 600:1300] = 200
    return out


def _hud_covered(f):  # village whose Battle and Build buttons are covered
    out = f.copy()
    out[850:1080, 0:260] = f[300:530, 700:960]
    out[850:1080, 1680:1920] = f[300:530, 700:940]
    return out


HOME = FR / "screens" / "home__01.jpg"


@pytest.mark.parametrize("make", [
    lambda f: np.zeros_like(f),
    lambda f: np.random.default_rng(0).integers(0, 255, f.shape, dtype=np.uint8),
    _dim_with_popup,
    _hud_covered,
], ids=["black", "noise", "dimmed_popup", "hud_covered"])
def test_unknown_screen_is_none(make):
    assert screens.classify(make(load(HOME))) is None


def test_classify_budget_under_50ms():
    # worst cases: home is checked last (every earlier state fails first); a black frame fails every state
    for f in (load(HOME), np.zeros_like(load(HOME))):
        screens.classify(f)
        t = time.perf_counter()
        for _ in range(20):
            screens.classify(f)
        assert (time.perf_counter() - t) / 20 < 0.05
