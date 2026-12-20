"""Local control panel: `python -m ui.server` then open http://127.0.0.1:8765 . Stdlib only; listens on localhost only.
It never touches the game itself: it starts/stops `tools.farm` / `tools.army` as ONE child process (the child owns the device), reads
state/status.json + logs, and takes preview screenshots with adb. Commands are passed as an argv list, never through a shell."""
import json
import os
import signal
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNLOG, STOP, STATUS = ROOT / "logs" / "ui_run.log", ROOT / "state" / "stop", ROOT / "state" / "status.json"
from device import emulator
from device.emulator import ADB, SERIAL
RUNJSON = ROOT / "state" / "run.json"  # {pid, kind, started} of the child: survives closing/reopening the window


def _alive(pid, started):
    """Is `pid` still the farm we started at `started`? After a reboot the number can belong to any program, and Stop now would kill it."""
    if os.name == "nt":  # os.kill(pid, 0) on Windows signals the process instead of testing it
        import ctypes
        k, code = ctypes.windll.kernel32, ctypes.c_ulong()
        created, other = ctypes.c_ulonglong(), ctypes.c_ulonglong()
        h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        k.GetExitCodeProcess(h, ctypes.byref(code))
        k.GetProcessTimes(h, ctypes.byref(created), ctypes.byref(other), ctypes.byref(other), ctypes.byref(other))
        k.CloseHandle(h)
        return code.value == 259 and abs(created.value / 1e7 - 11644473600 - started) < 60  # STILL_ACTIVE, FILETIME -> unix time
    proc = Path(f"/proc/{pid}/cmdline")  # Linux; macOS has no /proc, and slim Linux has no ps
    if Path("/proc/self").exists():
        cmd = proc.read_bytes().replace(b"\0", b" ").decode(errors="replace") if proc.exists() else ""
    else:
        cmd = subprocess.run(["ps", "-ww", "-p", str(pid), "-o", "command="], capture_output=True, text=True, errors="replace").stdout
    return "-m tools." in cmd


def current():
    """{'pid','kind','started'} of the live child, or None (also reaps a finished child so it does not stay a zombie)."""
    if not RUNJSON.exists():
        return None
    r = json.loads(RUNJSON.read_text())
    p = _children.get(r["pid"])
    alive = p.poll() is None if p is not None else _alive(r["pid"], r["started"])
    if not alive:
        RUNJSON.unlink(missing_ok=True)
    return r if alive else None


_children = {}


def running():
    return current() is not None


def spawn(kind, args):
    RUNLOG.parent.mkdir(exist_ok=True)
    out = RUNLOG.open("w")
    p = subprocess.Popen([sys.executable, "-m", f"tools.{kind}", *args], cwd=ROOT, stdout=out, stderr=subprocess.STDOUT, start_new_session=True,
                         creationflags=0x08000200 if os.name == "nt" else 0,  # own group, no window: closing the terminal spares the farm
                         env={**os.environ, "PYTHONUTF8": "1"})
    _children[p.pid] = p
    RUNJSON.parent.mkdir(exist_ok=True)
    RUNJSON.write_text(json.dumps({"pid": p.pid, "kind": kind, "started": time.time()}))


def start_farm(d=None):
    """Goals and every option come from state/settings.json (the page saves it on each change); nothing is taken from the request."""
    from modules import settings
    if not settings.goals(settings.load()):
        return {"ok": False, "why": "pick a goal (an 'upgrade one thing' goal needs a name)"}
    spawn("farm", [])
    return {"ok": True}


def status():
    st = json.loads(STATUS.read_text()) if STATUS.exists() else None
    log = ""
    if RUNLOG.exists():
        log = "\n".join(l for l in RUNLOG.read_text(encoding="utf-8", errors="replace").splitlines() if not l.startswith("objc"))[-6000:]
    army = json.loads((ROOT / "state" / "army.json").read_text()) if (ROOT / "state" / "army.json").exists() else {}
    c = current()
    return {"emulator": emulator.booted(), "running": c is not None, "kind": c and c["kind"], "started": c and c["started"], "status": st, "army": army, "log": log,
            "stopping": STOP.exists()}


def stats():
    """All-time totals and the last 40 attacks from logs/farm.jsonl (one JSON line per attack; wall/upgrade lines have no 'i')."""
    f = ROOT / "logs" / "farm.jsonl"
    rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()] if f.exists() else []
    atk = [r for r in rows if "i" in r]
    tot = {k: sum(max((r.get("delta") or {}).get(k, 0), 0) for r in atk if r.get("ok")) for k in ("gold", "elixir", "dark")}
    walls = [r["walls"] for r in rows if "walls" in r and r["walls"].get("upgraded")]
    wf = ROOT / "state" / "walls.json"
    left = json.loads(wf.read_text()) if wf.exists() else None
    problems = [{"t": r["t"], "why": str(r["problem"])[:200]} for r in rows if "problem" in r][-10:]
    return {"problems": problems, "walls_left": left, "attacks": len(atk), "ok": sum(1 for r in atk if r.get("ok")), "totals": tot, "walls_upgraded": sum(w["upgraded"] for w in walls),
            "walls_spent": sum(w.get("spent") or 0 for w in walls), "last": atk[-40:]}


def shot():
    png = subprocess.run([ADB, "-s", SERIAL, "exec-out", "screencap", "-p"], capture_output=True, timeout=15).stdout
    try:
        import cv2
        import numpy as np
        im = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)
        return cv2.imencode(".jpg", cv2.resize(im, (960, 540)), [cv2.IMWRITE_JPEG_QUALITY, 70])[1].tobytes(), "image/jpeg"
    except Exception:
        return png, "image/png"


# ---- live video: a second, video-only scrcpy session (own port + scid, so it can run next to the bot's session), served as MJPEG
_view = {"s": None, "clients": 0, "last": 0.0}
_vlock = threading.Lock()


def viewer():
    with _vlock:
        if _view["s"] is None:
            from device.scrcpy import Scrcpy
            _view["s"] = Scrcpy(port=27184, scid="0000c0df").start(control=False, push=False)
            threading.Thread(target=_reap, daemon=True).start()
        _view["last"] = time.time()
        return _view["s"]


def _reap():
    """Stop the viewer session 20 s after the last client left (it costs CPU for decoding)."""
    while True:
        time.sleep(5)
        with _vlock:
            if _view["clients"] == 0 and time.time() - _view["last"] > 20:
                if _view["s"]:
                    _view["s"].stop()
                    _view["s"] = None
                return


def stream(h):
    import cv2
    if not emulator.booted():  # opening the panel never starts BlueStacks; Start does
        return h._send({"error": "emulator off"}, code=503)
    s = viewer()
    with _vlock:
        _view["clients"] += 1
    h.send_response(200)
    h.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
    h.send_header("Cache-Control", "no-store")
    h.end_headers()
    n, misses = 0, 0
    try:
        while True:
            r = s.wait_frame(n, 2.0)
            if r is None:  # the device session died (emulator restart, another scrcpy took over): start a fresh one
                misses += 1
                if misses >= 3:
                    with _vlock:
                        try:
                            s.stop()
                        except Exception:
                            pass
                        _view["s"] = None
                    s, n, misses = viewer(), 0, 0
                continue
            misses = 0
            n, _, f = r
            _view["last"] = time.time()
            jpg = cv2.imencode(".jpg", cv2.resize(f, (960, 540), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 72])[1].tobytes()
            h.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(jpg) + jpg + b"\r\n")
    except (BrokenPipeError, ConnectionResetError, OSError):
        pass
    finally:
        with _vlock:
            _view["clients"] -= 1


class H(BaseHTTPRequestHandler):
    def _send(self, body, ctype="application/json", code=200):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, default=str).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self._ours():
            return self._send({"error": "refused"}, code=403)
        if self.path == "/":
            self._send((Path(__file__).parent / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/status":
            self._send(status())
        elif self.path == "/api/stats":
            self._send(stats())
        elif self.path == "/api/settings":
            from modules import settings
            self._send(settings.load())
        elif self.path.startswith("/api/stream"):
            try:
                stream(self)
            except Exception as e:
                print("stream error", e, flush=True)
        elif self.path.startswith("/api/shot"):
            try:
                b, c = shot()
                self._send(b, c)
            except Exception as e:
                self._send({"error": str(e)}, code=500)
        else:
            self._send({"error": "not found"}, code=404)

    def _ours(self):
        """The request is for this computer and comes from our own page or a script, never from a website open in the browser."""
        host, origin = self.headers.get("Host", ""), self.headers.get("Origin")
        return host.split(":")[0] in ("127.0.0.1", "localhost") and origin in (None, f"http://{host}")

    def do_POST(self):
        if not self._ours():
            return self._send({"error": "refused"}, code=403)
        d = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        if self.path == "/api/settings":
            from modules import settings
            self._send(settings.save(d))
        elif self.path == "/api/start":
            self._send({"ok": False, "why": "something is already running"} if running() else start_farm(d))
        elif self.path == "/api/stop_after":  # finish the current attack, then stop
            STOP.parent.mkdir(exist_ok=True)
            STOP.write_text("1")
            self._send({"ok": True})
        elif self.path == "/api/stop_now":  # hard stop: the game may be left mid-battle; the next start recovers
            c = current()
            if c and os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(c["pid"]), "/T", "/F"], capture_output=True)
            elif c:
                os.killpg(c["pid"], signal.SIGTERM)
            STOP.unlink(missing_ok=True)
            self._send({"ok": True})
        elif self.path == "/api/army":
            cmd = str(d.get("command", "")).strip()
            if running():
                self._send({"ok": False, "why": "stop the farm first (one program drives the game at a time)"})
            elif not cmd or len(cmd) > 400:
                self._send({"ok": False, "why": "empty or too long"})
            else:
                from tools.army import parse
                try:
                    parse(cmd)
                except ValueError as e:
                    return self._send({"ok": False, "why": str(e)})
                spawn("army", [cmd])
                self._send({"ok": True})
        else:
            self._send({"error": "not found"}, code=404)

    def log_message(self, *a):
        pass


def main(port=8765):
    print(f"GOBLIN control panel: http://127.0.0.1:{port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


if __name__ == "__main__":
    main()
