"""Spike 3: tap latency, END TO END, per input method. Observer = scrcpy stream.
Each cycle: tap the X-Bow (770,770) -> time until the Info/Upgrade bar appears in the stream; tap empty grass (1302,533) ->
time until it disappears. Both are harmless (select/deselect). SENDS REAL TAPS: run only with the user's OK.
Run: python spikes/input_latency.py [cycles] [methods, e.g. BCD]"""
import statistics as st
import subprocess
import sys
import time
import numpy as np
import adbutils
sys.path.insert(0, ".")
from device.scrcpy import Scrcpy

ADB, SER = "/opt/homebrew/bin/adb", "emulator-5554"
BUILDING, GRASS = (770, 770), (1302, 533)
CYCLES = int(sys.argv[1]) if len(sys.argv) > 1 else 6
dev = adbutils.adb.device(SER)
sc = Scrcpy(SER).start(control=True)
shell = subprocess.Popen([ADB, "-s", SER, "shell"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

def roi(f):
    return f[690:950:4, 650:1280:4].astype(np.int16)

def changed(a, b):
    return (np.abs(a - b).max(axis=2) > 40).mean()

methods = {
    "A adb shell input tap (spawn per tap)": lambda x, y: subprocess.run([ADB, "-s", SER, "shell", "input", "tap", str(x), str(y)]),
    "B adbutils d.shell (persistent server link)": lambda x, y: dev.shell(f"input tap {x} {y}"),
    "C persistent adb shell, stdin": lambda x, y: (shell.stdin.write(f"input tap {x} {y}\n".encode()), shell.stdin.flush()),
    "D scrcpy control socket": lambda x, y: sc.tap(x, y),
}

def effect_latency(tap, xy, base, timeout=2.5):
    n0 = sc.n
    t0 = time.perf_counter()
    tap(*xy)
    t_call = time.perf_counter() - t0
    n = n0
    while time.perf_counter() - t0 < timeout:
        got = sc.wait_frame(n, 0.2)
        if got is None:
            continue
        n, t, f = got
        if t >= t0 and changed(roi(f), base) > 0.08:
            return (t - t0) * 1000, t_call * 1000
    return None, t_call * 1000

time.sleep(1.0)
idle = roi(sc.frame())
ONLY = sys.argv[2] if len(sys.argv) > 2 else "ABCD"
for name, tap in methods.items():
    if name[0] not in ONLY:
        continue
    ups, downs, calls, fails = [], [], [], 0
    for _ in range(CYCLES):
        base = roi(sc.frame())
        up, c1 = effect_latency(tap, BUILDING, base)
        time.sleep(0.8)  # let the bar finish animating
        sel = roi(sc.frame())
        down, c2 = effect_latency(tap, GRASS, sel)
        time.sleep(0.8)
        calls += [c1, c2]
        if up is None or down is None:
            fails += 1
            tap(*GRASS)  # make sure nothing stays selected
            time.sleep(0.8)
        else:
            ups.append(up); downs.append(down)
    allv = ups + downs
    print(f"{name:46s} effect median {st.median(allv) if allv else float('nan'):5.0f} ms  min {min(allv) if allv else 0:4.0f}  max {max(allv) if allv else 0:4.0f}"
          f"  | call returns in {st.median(calls):5.1f} ms  | failed cycles {fails}/{CYCLES}")
    if changed(roi(sc.frame()), idle) > 0.25:  # a selection bar changes >40% of the ROI; village animation ~6%
        print("  !! screen not back to idle, stopping"); break
shell.terminate(); sc.stop()
