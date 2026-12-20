"""Spike 1b (needs av+psutil: uv pip install av psutil; not in requirements). RESULT: server cannot start on BlueStacks Air, see docs/research/screenshot.md.
scrcpy-server v5.1 raw H.264 stream -> PyAV decode -> latest frame. Read-only (control=false).
Run: python spikes/screenshot_scrcpy.py <path to scrcpy-server-v5.1> [seconds]
NOTE: do not import cv2 in this process (cv2 and av ship duplicate libavdevice dylibs on macOS)."""
import os, resource, socket, subprocess, sys, threading, time, statistics as st
import av, psutil

ADB, SER = "/opt/homebrew/bin/adb", "emulator-5554"
JAR, SECS = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 10
SCID, PORT, VER = "0000c0de", 27183, "5.1"
adb = lambda *a, **k: subprocess.run([ADB, "-s", SER, *a], capture_output=True, text=True, **k)

adb("push", JAR, "/data/local/tmp/scrcpy-server.jar")
adb("forward", f"tcp:{PORT}", f"localabstract:scrcpy_{SCID}")
cmd = (f"CLASSPATH=/data/local/tmp/scrcpy-server.jar app_process / com.genymobile.scrcpy.Server {VER} "
       f"scid={SCID} log_level=debug tunnel_forward=true video=true audio=false control=false raw_stream=true "
       f"max_fps=30 video_bit_rate=8000000 cleanup=false")
t_start = time.perf_counter()
srv = subprocess.Popen([ADB, "-s", SER, "shell", cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
threading.Thread(target=lambda: [print("  [server]", l.rstrip()) for l in srv.stdout], daemon=True).start()

sock = None
for _ in range(100):  # server needs a moment before the abstract socket exists
    try:
        sock = socket.create_connection(("127.0.0.1", PORT), timeout=5)
        if sock.recv(1, socket.MSG_PEEK): break  # adb forward accepts before the device socket exists, then closes: b'' = retry
        sock.close(); sock = None
    except OSError:
        pass
    time.sleep(0.1)
assert sock, "could not connect"

codec = av.CodecContext.create("h264", "r")
latest, stats = None, {"frames": 0, "first": None, "dec_ms": [], "bytes": 0}
def reader():
    global latest
    while True:
        data = sock.recv(1 << 16)
        if not data: break
        stats["bytes"] += len(data)
        for pkt in codec.parse(data):
            for fr in codec.decode(pkt):
                t0 = time.perf_counter()
                latest = fr.to_ndarray(format="bgr24")
                stats["dec_ms"].append((time.perf_counter() - t0) * 1000)
                stats["frames"] += 1
                if stats["first"] is None: stats["first"] = time.perf_counter() - t_start; stats["shape"] = latest.shape
threading.Thread(target=reader, daemon=True).start()

ru0 = resource.getrusage(resource.RUSAGE_SELF); psutil.cpu_percent(); w0 = time.perf_counter()
while stats["first"] is None and time.perf_counter() - w0 < 15: time.sleep(0.05)
print(f"after wait: {stats['bytes']} bytes received, {stats['frames']} frames")
assert stats["first"], "no decoded frame (see bytes above)"
w0 = time.perf_counter(); f0 = stats["frames"]; ru0 = resource.getrusage(resource.RUSAGE_SELF)
# frame() cost = reading the buffered array
t = []
for _ in range(200): a = time.perf_counter(); _ = latest.copy(); t.append((time.perf_counter() - a) * 1000)
time.sleep(SECS)
wall = time.perf_counter() - w0; ru1 = resource.getrusage(resource.RUSAGE_SELF)
print(f"startup->first frame: {stats['first']*1000:.0f} ms, shape {stats['shape']}")
print(f"frames in {wall:.1f}s: {stats['frames']-f0} ({(stats['frames']-f0)/wall:.1f} fps; scrcpy only sends on screen change)")
print(f"latest-frame read (copy of 1080p): median {st.median(t):.2f} ms")
if stats["dec_ms"]: print(f"decode->bgr per frame: median {st.median(stats['dec_ms']):.1f} ms")
print(f"python process CPU: {100*((ru1.ru_utime+ru1.ru_stime)-(ru0.ru_utime+ru0.ru_stime))/wall:.0f}% of 1 core; stream {stats['bytes']/wall/1e6:.2f} MB/s")
srv.terminate(); adb("forward", "--remove", f"tcp:{PORT}"); adb("shell", "pkill -f com.genymobile.scrcpy.Server")
