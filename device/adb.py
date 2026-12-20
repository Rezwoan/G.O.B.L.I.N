"""Device layer: frames over adb, input through a pluggable backend. See docs/research/screenshot.md for why."""
import time
import cv2
import numpy as np
import adbutils

W, H = 1920, 1080  # canonical resolution: every template and coordinate assumes it


class InputUnavailable(RuntimeError):
    pass


class AdbDevice:
    """frame() -> BGR ndarray (H, W, 3). tap/swipe/key go to `input`; with none set they raise InputUnavailable."""

    def __init__(self, serial="emulator-5554", input=None):
        self.dev = adbutils.adb.device(serial)
        self.input = input

    def frame(self) -> np.ndarray:
        # exec: service = no pty, no process spawn: 185 ms, 6% CPU (docs/research/screenshot.md)
        c = self.dev.open_transport(timeout=5)
        try:
            c.send_command("exec:screencap")
            c.check_okay()
            buf = bytearray()
            while chunk := c.recv(1 << 20):
                buf += chunk
        finally:
            c.close()
        w, h = (int(v) for v in np.frombuffer(buf, np.uint32, count=2))
        if (w, h) != (W, H) or len(buf) - w * h * 4 not in (12, 16):  # header: 12 bytes Android 13, 16 on 14+
            raise RuntimeError(f"bad frame: header {w}x{h}, {len(buf)} bytes, expected {W}x{H}")
        rgba = np.frombuffer(buf, np.uint8, offset=len(buf) - w * h * 4).reshape(h, w, 4)
        return cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGR)

    def _inp(self):
        if self.input is None:
            raise InputUnavailable("no input backend set (BlueStacks Air adb cannot inject input; see PLAN.md Findings)")
        return self.input

    def tap(self, x, y):
        self._inp().tap(x, y)

    def swipe(self, x1, y1, x2, y2, ms=300):
        self._inp().swipe(x1, y1, x2, y2, ms)

    def key(self, code):
        self._inp().key(code)


def record(frame, label, folder="tests/frames") -> str:
    """Save a frame as <folder>/<label>__<timestamp>.png for offline tests; the label is the expected screen name."""
    from pathlib import Path
    Path(folder).mkdir(parents=True, exist_ok=True)
    path = Path(folder) / f"{label}__{time.strftime('%Y%m%d-%H%M%S')}-{int(time.time() * 1000) % 1000:03d}.png"
    cv2.imwrite(str(path), frame)
    return str(path)


if __name__ == "__main__":  # python -m device.adb <label> [count] [interval_s] [folder]
    import sys
    label, n, gap = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1, float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
    folder = sys.argv[4] if len(sys.argv) > 4 else "tests/frames"
    d = AdbDevice()
    for _ in range(n):
        t = time.perf_counter()
        p = record(d.frame(), label, folder)
        print(f"{p}  ({(time.perf_counter() - t) * 1000:.0f} ms)")
        time.sleep(gap)
