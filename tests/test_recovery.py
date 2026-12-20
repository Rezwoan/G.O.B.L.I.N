import time
from pathlib import Path
import cv2
import numpy as np
import pytest
from engine import recovery
from vision import match

ROOT = Path(__file__).resolve().parent.parent
DIALOGS = sorted((ROOT / "tests/frames").glob("inactivity_dialog__*.png"))
assert len(DIALOGS) >= 2, "need two independent dialog captures"
TITLE = str(ROOT / "templates/errors/inactivity_title.png")


class FakeDev:
    def __init__(self):
        self.taps = []

    def tap(self, x, y):
        self.taps.append((x, y))


def load(p):
    f = cv2.imread(str(p))
    assert f.shape == (1080, 1920, 3)
    return f


@pytest.mark.parametrize("path", DIALOGS, ids=lambda p: p.name)
def test_dialog_detected_and_reload_tapped(path):
    frame, dev = load(path), FakeDev()
    assert recovery.check(frame)[0].name == "inactivity"
    assert recovery.recover(dev, frame) is True
    assert dev.taps == [(607, 642)]


@pytest.mark.parametrize("dx,dy", [(0, 0), (1, 0), (0, 1), (1, 1), (-3, 2), (4, -4)])
def test_shifted_screen_still_detected_and_tap_follows(dx, dy):
    frame = np.roll(load(DIALOGS[1]), (dy, dx), axis=(0, 1))
    r, tap = recovery.check(frame)
    assert r.name == "inactivity" and tap == (607 + dx, 642 + dy)


def test_template_cut_from_one_frame_scores_high_on_the_other():
    # template was cut from DIALOGS[0]; DIALOGS[1] is an independent capture (scene animates under the dialog)
    score, _ = match.find(match.prep(load(DIALOGS[1])), match.load(TITLE), thr=0)
    assert score > 0.99


def _dialog_area_replaced_by(f):  # same size/brightness statistics as a real screen, no dialog
    out = f.copy()
    out[380:700, 460:1460] = f[700:1020, 100:1100]
    return out


@pytest.mark.parametrize("make", [
    lambda f: np.zeros_like(f),
    lambda f: np.random.default_rng(0).integers(0, 255, f.shape, dtype=np.uint8),
    _dialog_area_replaced_by,
])
def test_no_false_positive(make):
    frame, dev = make(load(DIALOGS[0])), FakeDev()
    assert recovery.check(frame) is None
    assert recovery.recover(dev, frame) is False and dev.taps == []


def test_real_home_village_frame_is_not_an_interrupt():
    frame, dev = load(ROOT / "tests/frames/home_village__20261218-205800-000.png"), FakeDev()
    assert recovery.check(frame) is None and recovery.recover(dev, frame) is False and dev.taps == []


def test_classify_budget_under_50ms():
    frame = load(DIALOGS[0])
    recovery.check(frame)  # warm: loads templates once
    t = time.perf_counter()
    for _ in range(20):
        recovery.check(frame)
    assert (time.perf_counter() - t) / 20 < 0.05


@pytest.mark.live
def test_live_frame_is_canonical_1080p_and_input_is_refused():
    from device.adb import AdbDevice, InputUnavailable
    d = AdbDevice()
    t = time.perf_counter()
    f = d.frame()
    assert f.shape == (1080, 1920, 3) and f.mean() > 1
    assert time.perf_counter() - t < 0.4
    with pytest.raises(InputUnavailable):
        d.tap(1, 1)
