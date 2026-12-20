"""Soak test on the live game: python -m tools.soak [ticks] [interval_s]. One scrcpy session, one home tick per interval, JSON lines
to captures/soak.log; any not-ok tick (or an unknown screen) saves the frame to captures/soak_fail_<n>.png and the run STOPS there."""
import json
import sys
import time

import cv2

from device.scrcpy import Scrcpy
from modules import home
from vision import ocr, screens

if __name__ == "__main__":
    n, every = int(sys.argv[1]) if len(sys.argv) > 1 else 12, float(sys.argv[2]) if len(sys.argv) > 2 else 45
    dev = Scrcpy().start(control=True)
    try:
        time.sleep(1)
        ocr.warm_up()
        for i in range(n):
            rep = home.tick(dev, army=(i % 4 == 0))
            rep.update(i=i, screen=screens.classify(dev.frame()), t=time.strftime("%H:%M:%S"))
            with open("captures/soak.log", "a") as fh:
                fh.write(json.dumps(rep) + "\n")
            if not rep["ok"] or rep["screen"] != "home":
                cv2.imwrite(f"captures/soak_fail_{i}.png", dev.frame())
                break
            time.sleep(every)
    finally:
        dev.stop()
