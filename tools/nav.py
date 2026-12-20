"""Exploration helper: do ONE action, wait for the screen to settle, save the frame, print where.
python -m tools.nav tap X Y [label] | seq "tap X Y; wait S; ..." [label] | wait S [label] | swipe X1 Y1 X2 Y2 [ms] [label] | key CODE [label] | shot [label]
Saves captures/nav_NNNN_<label>.png (full) and captures/prev.jpg (1280x720, for looking at), appends captures/log.md."""
import sys
import time
from pathlib import Path
import cv2
import numpy as np
from device.scrcpy import Scrcpy
from tools.watch import thumb

OUT = Path("captures")


def settle(sc, max_s=4.0, still=0.5):
    t0, last, since = time.time(), thumb(sc.frame()), None
    while time.time() - t0 < max_s:
        time.sleep(0.05)
        cur = thumb(sc.frame())
        if np.abs(cur - last).mean() > 1.5:
            since = None
        elif since is None:
            since = time.time()
        last = cur
        if since and time.time() - since >= still:
            break


def main(argv):
    cmd, a = argv[0], argv[1:]
    OUT.mkdir(exist_ok=True)
    sc = Scrcpy().start(control=True)
    try:
        time.sleep(0.3)
        if cmd == "tap":
            x, y, label = int(a[0]), int(a[1]), (a[2] if len(a) > 2 else "tap")
            sc.tap(x, y)
            what = f"tap ({x},{y})"
        elif cmd == "swipe":
            x1, y1, x2, y2 = (int(v) for v in a[:4])
            ms = int(a[4]) if len(a) > 4 and a[4].isdigit() else 300
            label = a[-1] if len(a) > 4 and not a[-1].isdigit() else "swipe"
            sc.swipe(x1, y1, x2, y2, ms)
            what = f"swipe ({x1},{y1})->({x2},{y2}) {ms}ms"
        elif cmd == "key":
            sc.key(int(a[0])); label = a[1] if len(a) > 1 else "key"; what = f"key {a[0]}"
        elif cmd == "seq":  # seq "tap 375 975; tap 1020 810; wait 2; swipe 1 2 3 4 300" label
            label = a[1] if len(a) > 1 else "seq"; what = "seq " + a[0]
            for step in a[0].split(";"):
                w = step.split()
                if w[0] == "tap":
                    sc.tap(int(w[1]), int(w[2]))
                elif w[0] == "swipe":
                    sc.swipe(*(int(v) for v in w[1:6]))
                elif w[0] == "pinch":  # pinch cx cy r0 r1 [ms]
                    sc.pinch(*(int(v) for v in w[1:6]))
                elif w[0] == "key":
                    sc.key(int(w[1]))
                elif w[0] == "wait":
                    time.sleep(float(w[1]))
                time.sleep(0.25)
        elif cmd == "wait":  # wait SECONDS [label]: just watch
            time.sleep(float(a[0])); label = a[1] if len(a) > 1 else "wait"; what = f"wait {a[0]}s"
        else:
            label = a[0] if a else "shot"; what = "shot"
        settle(sc)
        f = sc.frame()
    finally:
        sc.stop()
    n = len(list(OUT.glob("nav_*.png"))) + 1
    p = OUT / f"nav_{n:04d}_{label}.png"
    cv2.imwrite(str(p), f)
    cv2.imwrite(str(OUT / "prev.jpg"), cv2.resize(f, (1280, 720), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 82])
    with open(OUT / "log.md", "a") as fh:
        fh.write(f"- {time.strftime('%H:%M:%S')} {what} -> {p.name}\n")
    print(p)


if __name__ == "__main__":
    main(sys.argv[1:])
