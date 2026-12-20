"""python -m tools.farm                       (goals and all options from state/settings.json)
   python -m tools.farm --goal "upgrade:Air Defense,walls" --attacks 50
Each attack costs gold for the searches; nothing here ever spends gems."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

from device.scrcpy import Scrcpy
from modules import army, farm
from vision import ocr


def keep_awake():
    """The computer must not sleep while the farm runs."""
    pid = str(os.getpid())
    if sys.platform == "darwin":
        subprocess.Popen(["caffeinate", "-is", "-w", pid])
    elif sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)  # continuous + system required, until this process ends
    elif shutil.which("systemd-inhibit"):
        subprocess.Popen(["systemd-inhibit", "--what=sleep:idle", "--why=GOBLIN farm", "tail", f"--pid={pid}", "-f", "/dev/null"])


def main():
    sys.stdout.reconfigure(errors="replace")  # OCR text can hold characters a Windows console cannot print
    ap = argparse.ArgumentParser(description="Everything not given here comes from state/settings.json (the control panel writes it).")
    ap.add_argument("--goal", help="walls | fill | upgrade:<name> (comma separated, in order); default from the settings")
    ap.add_argument("--attacks", type=int)
    ap.add_argument("--hours", type=float)
    a = ap.parse_args()
    goals = farm.parse_goals(a.goal) if a.goal else None
    farm.STATUS.parent.mkdir(exist_ok=True)
    if not army.current().get("troops"):  # without it the bot cannot tell troops from siege machines and wastes the army
        msg = "stopped: set your army first (Attack Army page, or python -m tools.army \"troops: ...; spells: ...\")"
        farm.STATUS.write_text(json.dumps({"running": False, "msg": msg, "t": time.time()}))
        raise SystemExit(msg)
    keep_awake()
    farm.STATUS.write_text(json.dumps({"running": True, "msg": "starting the emulator and the game", "t": time.time()}))
    try:
        sc = Scrcpy().start(control=True)
    except OSError as e:
        farm.STATUS.write_text(json.dumps({"running": False, "msg": f"stopped: {e}", "t": time.time()}))
        raise SystemExit(str(e))
    time.sleep(0.5)
    ocr.warm_up()
    try:
        print(json.dumps(farm.run(sc, goals, a.attacks, a.hours, log=lambda m: print(m, flush=True)), default=str))
    finally:
        sc.stop()


if __name__ == "__main__":
    main()
