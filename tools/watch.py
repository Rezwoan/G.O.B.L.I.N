"""Auto-recorder: play the game, this saves a full frame every time the screen changes and then settles.
Frames go to captures/ (git-ignored: they show the account). Label and mask them later, then move to tests/frames/.
Run: python -m tools.watch [minutes]   (Ctrl-C to stop). Read-only: no input is sent."""
import sys
import time
from pathlib import Path
import cv2
import numpy as np
from device.scrcpy import Scrcpy

OUT = Path("captures")
CHANGE, MOVING, SETTLE = 3.0, 1.5, 0.5  # mean abs diff of 96x54 gray thumbnails: new screen (measured: village animation 1.2, a selected building 4.4, a dialog 77); still-moving; seconds to hold still


def thumb(f):
    return cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (96, 54), interpolation=cv2.INTER_AREA).astype(np.float32)


def watch(minutes=10, sc=None, say=print):
    OUT.mkdir(exist_ok=True)
    sc = sc or Scrcpy().start(control=False)
    saved = thumb(sc.frame()); last = saved; still_since = None; pending = False; n = len(list(OUT.glob("cap_*.png")))
    say(f"watching {minutes} min; first frame is the baseline (not saved)")
    end = time.time() + minutes * 60
    while time.time() < end:
        time.sleep(0.05)
        cur = thumb(sc.frame())
        if np.abs(cur - saved).mean() > CHANGE:
            pending = True
        if np.abs(cur - last).mean() > MOVING:  # still moving (transition animation)
            still_since = None
        elif still_since is None:
            still_since = time.time()
        last = cur
        if pending and still_since and time.time() - still_since >= SETTLE:
            n += 1; p = OUT / f"cap_{n:04d}_{time.strftime('%H%M%S')}.png"
            cv2.imwrite(str(p), sc.frame()); saved = cur; pending = False
            say(f"saved {p}")
    return sc


if __name__ == "__main__":
    sc = watch(float(sys.argv[1]) if len(sys.argv) > 1 else 10)
    sc.stop()
