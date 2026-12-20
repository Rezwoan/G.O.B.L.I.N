"""Run one home-village pass on the live game: python -m tools.home_tick [--army]. Prints the report as one line of JSON."""
import json
import sys
import time

from device.scrcpy import Scrcpy
from modules import home
from vision import ocr

if __name__ == "__main__":
    dev = Scrcpy().start(control=True)
    try:
        time.sleep(1)
        ocr.warm_up()
        print(json.dumps(home.tick(dev, army="--army" in sys.argv)))
    finally:
        dev.stop()
