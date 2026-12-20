"""Spike 1c: raw screencap over adbutils open_transport('exec:screencap') (no process spawn, no pty) + parallel capture.
Run: python spikes/screenshot_raw_persistent.py [N]"""
import resource, sys, time, statistics as st
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np, adbutils

N = int(sys.argv[1]) if len(sys.argv) > 1 else 30
d = adbutils.adb.device("emulator-5554")

def cap(convert=True):
    c = d.open_transport(); c.send_command("exec:screencap"); c.check_okay()
    buf = bytearray()
    while True:
        chunk = c.recv(1 << 20)
        if not chunk: break
        buf += chunk
    c.close()
    w, h, _ = np.frombuffer(buf, np.uint32, count=3)
    rgba = np.frombuffer(buf, np.uint8, offset=12, count=w * h * 4).reshape(h, w, 4)
    return cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGR) if convert else rgba

def cpu():
    r = resource.getrusage(resource.RUSAGE_SELF); return r.ru_utime + r.ru_stime

def bench(name, fn, n):
    fn(); t = []; c0 = cpu(); w0 = time.perf_counter()
    for _ in range(n):
        a = time.perf_counter(); fn(); t.append((time.perf_counter() - a) * 1000)
    wall = time.perf_counter() - w0
    print(f"{name:42s} median {st.median(t):5.0f} ms  p95 {sorted(t)[int(n*.95)-1]:5.0f}  cpu {100*(cpu()-c0)/wall:3.0f}%  {n/wall:.1f} fps")

bench("F adbutils exec:screencap + BGR convert", cap, N)
bench("G adbutils exec:screencap, no convert (RGBA)", lambda: cap(False), N)
img = cap(); assert img.shape == (1080, 1920, 3), img.shape
for workers in (2, 3):
    with ThreadPoolExecutor(workers) as ex:
        w0 = time.perf_counter(); n = N
        list(ex.map(lambda _: cap(False), range(n)))
        wall = time.perf_counter() - w0
        print(f"H {workers} captures in parallel (throughput)".ljust(42) + f" {n/wall:.1f} fps  ({wall/n*1000:.0f} ms/frame effective)")
