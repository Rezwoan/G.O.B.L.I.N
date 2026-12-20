"""Spike 1a: ADB-based frame capture methods. Read-only. Run: python spikes/screenshot_adb.py [N]"""
import resource, subprocess, sys, time, statistics as st
import cv2, numpy as np, adbutils

ADB = "/opt/homebrew/bin/adb"; SER = "emulator-5554"; N = int(sys.argv[1]) if len(sys.argv) > 1 else 20
W, H = 1920, 1080

def cpu():
    s, c = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)
    return s.ru_utime + s.ru_stime + c.ru_utime + c.ru_stime

def a_png_exec_out():
    out = subprocess.run([ADB, "-s", SER, "exec-out", "screencap", "-p"], capture_output=True).stdout
    return cv2.imdecode(np.frombuffer(out, np.uint8), cv2.IMREAD_COLOR)

def b_raw_exec_out():
    out = subprocess.run([ADB, "-s", SER, "exec-out", "screencap"], capture_output=True).stdout
    w, h, _fmt = np.frombuffer(out[:12], np.uint32)[:3]  # 12-byte header on Android 13 (w,h,format)
    img = np.frombuffer(out, np.uint8, offset=12, count=w*h*4).reshape(h, w, 4)
    return cv2.cvtColor(img, cv2.COLOR_RGBA2BGR)

d = adbutils.adb.device(SER)
def c_adbutils_png():
    out = d.shell("screencap -p", encoding=None)
    return cv2.imdecode(np.frombuffer(out, np.uint8), cv2.IMREAD_COLOR)

def d_adbutils_raw():
    out = d.shell("screencap", encoding=None)
    w, h, _ = np.frombuffer(out[:12], np.uint32)[:3]
    img = np.frombuffer(out, np.uint8, offset=12, count=w*h*4).reshape(h, w, 4)
    return cv2.cvtColor(img, cv2.COLOR_RGBA2BGR)

def e_adbutils_screenshot():
    import numpy as np
    return cv2.cvtColor(np.array(d.screenshot()), cv2.COLOR_RGB2BGR)

for name, fn in [("A png exec-out subprocess", a_png_exec_out), ("B raw exec-out subprocess", b_raw_exec_out),
                 ("C adbutils shell screencap -p", c_adbutils_png), ("D adbutils shell raw", d_adbutils_raw),
                 ("E adbutils d.screenshot()", e_adbutils_screenshot)]:
    try:
        img = fn()  # warm-up + sanity
        assert img.shape == (H, W, 3), img.shape
        t, c0 = [], cpu(); w0 = time.perf_counter()
        for _ in range(N):
            t0 = time.perf_counter(); fn(); t.append((time.perf_counter() - t0) * 1000)
        wall = time.perf_counter() - w0
        print(f"{name:34s} median {st.median(t):6.0f} ms  p95 {sorted(t)[int(N*.95)-1]:6.0f}  min {min(t):5.0f}  "
              f"cpu {100*(cpu()-c0)/wall:4.0f}% of 1 core  ({N/wall:.1f} fps)")
    except Exception as e:
        print(f"{name:34s} FAILED: {type(e).__name__}: {e}")
