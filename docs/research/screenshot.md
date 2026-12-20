# Spike: frame capture on BlueStacks Air (Mac mini M4), 2026-12-18

Target: < 150 ms per frame sustained, low CPU. Emulator-5554, Android 13 arm64, 1920x1080. Scripts: `spikes/screenshot_*.py`.
20-30 runs each, median ms, real game on screen (read-only).

| # | Method | median | p95 | CPU (1 core) | fps | Verdict |
|---|--------|-------:|----:|-------------:|----:|---------|
| A | `adb exec-out screencap -p` (subprocess) + imdecode | 490 | 514 | 13% | 2.0 | baseline, PNG encode on device is the cost |
| B | `adb exec-out screencap` raw RGBA (subprocess) | 184 | 189 | 21% | 5.4 | raw is 2.7x faster than PNG |
| C | adbutils `shell("screencap -p")` | 500 | 519 | 22% | 2.0 | no gain over A |
| D | adbutils `shell("screencap")` raw | 511 | 519 | 83% | 2.0 | `shell:` is a pty (\n translation), bad |
| E | adbutils `d.screenshot()` | 495 | 514 | 22% | 2.0 | PNG path |
| **F** | **adbutils `exec:screencap` raw, persistent server connection** | **185** | 195 | **6%** | 5.4 | **CHOSEN** |
| H | F with 2 captures in flight | 131 eff. | | | 7.6 | pipelining option, latency per frame still ~185 |
| H | F with 3 in flight | 121 eff. | | | 8.2 | diminishing returns |
| **S** | **scrcpy-server v5.1 raw H.264 (control=false) -> PyAV -> latest BGR frame** (after ADB shell was enabled, see input.md) | **0.11 read** | | 17% | **30** | **WINNER: frame() = read the buffer, 0.11 ms; decode 0.5 ms/frame; first frame 240 ms after start; 0.74 MB/s** |

Row S measured 6/6 runs after the BlueStacks "ADB" setting was turned on (before that the server could not even be pushed).
scrcpy only sends frames when the screen changes; the latest buffered frame is always valid. Frame age <= 33 ms + encoder latency (not measured end to end yet).
Caveat: `adb forward` accepts the TCP connection before the device socket exists and then closes it; the client must retry until a byte arrives (spike did not, 1 of 3 early runs failed with 0 bytes).
Fallback F (exec:screencap, 185 ms, no install on the device) stays in `device/adb.py`.

Floor is ~180 ms: raw RGBA is 8.3 MB over BlueStacks' adb bridge. 150 ms is reachable only by pipelining (2 in flight = 131 ms/frame
throughput); a single on-demand frame() is 185 ms. Decision: single on-demand frame() now, pipelining only if a module needs fps.

## Ruled out / not measured
- **minicap**: README says Android <= 9 only, emulators unsupported. Out.
- **macOS window capture (ScreenCaptureKit/Quartz)**: not measured, no longer needed. Needs Screen Recording permission, and the 2562x1326 window would need rescaling.
- **screenrecord**: superseded by scrcpy.
- History: with the BlueStacks ADB setting off, `push`/`shell` were refused and scrcpy was impossible; row S exists only because the user turned the setting on.

## Gotchas
- Raw header is 12 bytes on Android 13 (w, h, format), 16 on Android 14+. `device/adb.py` takes the LAST w*h*4 bytes instead.
- cv2 and PyAV ship duplicate libavdevice dylibs on macOS: objc prints a warning on import. Only avdevice (camera capture) would be affected and we never use it; cv2+av ran together in one process for decode + grayscale + match with no problem. Silence with `2>&1 | grep -v '^objc'` in logs.
- Python 3.15.3 (Homebrew) works with opencv-python-headless 5.1.0.95, numpy 2.5.5, adbutils 2.12.0.
