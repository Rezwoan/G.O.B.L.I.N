"""scrcpy-server v5.1 over adb: raw H.264 video stream decoded to the latest BGR frame, touch via the control socket.
Measured: 30 fps, frame() 0.1 ms, 17% of one core (docs/research/screenshot.md). Needs ADB enabled in BlueStacks."""
import socket
import struct
import subprocess
import threading
import time
from pathlib import Path
import av
import numpy as np

from device import emulator

ADB = emulator.ADB
JAR = Path(__file__).with_name("scrcpy-server-v5.1")
W, H = 1920, 1080


class DeviceLost(OSError):
    """The video stream is gone (emulator closed, server killed): call reconnect()."""


class Scrcpy:
    def __init__(self, serial=emulator.SERIAL, port=27183, scid="0000c0de"):
        self.serial, self.port, self.scid = serial, port, scid
        self.latest, self.n, self.t_frame = None, 0, 0.0  # newest BGR frame, frames decoded, perf_counter when it was decoded
        self.cv = threading.Condition()
        self.srv = self.video = self.control = self.reader = None
        self.args = (True, 10, True)

    def _adb(self, *a):
        try:  # a half-frozen emulator can leave adb hanging for ever, exactly when recovery needs it
            return subprocess.run([ADB, "-s", self.serial, *a], capture_output=True, text=True, errors="replace", check=False, timeout=30)
        except subprocess.TimeoutExpired as e:
            raise DeviceLost(f"adb {a[0]} did not answer") from e

    def start(self, control=True, timeout=10, push=True):  # push=False for a second (viewer) session: overwriting the jar under a running server is unsafe
        self.args = (control, timeout, push)
        if control and not emulator.ensure():  # the driving session starts BlueStacks itself; a viewer never does
            raise DeviceLost("the emulator is not available")
        self.latest, self.n = None, 0
        self._adb("shell", f"pkill -f '[s]cid={self.scid}'")  # a server left by a killed run would hold the socket name
        if push:
            self._adb("push", str(JAR), "/data/local/tmp/scrcpy-server.jar")
            self.args = (control, timeout, False)  # once is enough: overwriting it under a running viewer server is unsafe
        self._adb("forward", f"tcp:{self.port}", f"localabstract:scrcpy_{self.scid}")
        cmd = (f"CLASSPATH=/data/local/tmp/scrcpy-server.jar app_process / com.genymobile.scrcpy.Server 5.1 scid={self.scid} "
               f"log_level=warn tunnel_forward=true video=true audio=false control={'true' if control else 'false'} "
               f"raw_stream=true max_fps=30 video_bit_rate=8000000 cleanup=false")
        self.srv = subprocess.Popen([ADB, "-s", self.serial, "shell", cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.video = self._connect(timeout, need_byte=not control)  # with control, video stays silent until both sockets are up
        if control:
            self.control = self._connect(timeout, need_byte=False)
        self.reader = threading.Thread(target=self._read, args=(self.video,), daemon=True)
        self.reader.start()
        if not self.wait_frame(0, timeout):
            raise DeviceLost("no video frame")
        return self

    def reconnect(self):
        """Fresh server and sockets with the same options (starts the emulator again if it is gone)."""
        self.stop()
        return self.start(*self.args)

    def _connect(self, timeout, need_byte=True):
        # `adb forward` accepts TCP before the device socket exists, then closes: retry until it stays open (and, for video, sends a byte)
        end = time.time() + timeout
        while time.time() < end:
            try:
                s = socket.create_connection(("127.0.0.1", self.port), timeout=5)
                if not need_byte:
                    time.sleep(0.2)
                    s.setblocking(False)
                    try:
                        if s.recv(1, socket.MSG_PEEK) == b"":
                            raise OSError("closed")
                    except BlockingIOError:
                        pass
                    s.setblocking(True)
                    return s
                if s.recv(1, socket.MSG_PEEK):
                    return s
                s.close()
            except OSError:
                pass
            time.sleep(0.1)
        raise TimeoutError("scrcpy socket did not open")

    def _read(self, sock):  # its own socket: a reader left over from before a reconnect must not eat the new stream
        codec = av.CodecContext.create("h264", "r")
        try:
            while data := sock.recv(1 << 16):
                for pkt in codec.parse(data):
                    for fr in codec.decode(pkt):
                        img = fr.to_ndarray(format="bgr24")
                        with self.cv:
                            self.latest, self.n, self.t_frame = img, self.n + 1, time.perf_counter()
                            self.cv.notify_all()
        except (OSError, av.FFmpegError):  # stop() closed the socket, or the stream was cut mid-packet
            pass

    def wait_frame(self, after_n, timeout=2.0):
        """Block until a frame newer than counter `after_n` exists; returns (n, t_decoded, frame) or None on timeout."""
        with self.cv:
            if not self.cv.wait_for(lambda: self.n > after_n, timeout):
                return None
            return self.n, self.t_frame, self.latest

    def frame(self):
        """The newest 1920x1080 frame. A rotated screen (launcher, closing emulator) reads as black: unknown to the classifier, so nothing is
        tapped on it. A static screen stops sending frames, so age says nothing; a dead stream or server does."""
        if self.latest is None or (self.reader and not self.reader.is_alive()) or (self.srv and self.srv.poll() is not None):
            raise DeviceLost("the video stream ended")
        if self.latest.shape[:2] != (H, W):
            return np.zeros((H, W, 3), np.uint8)
        return self.latest.copy()

    FINGER, FINGER2 = 0xFFFFFFFFFFFFFFFE, 0xFFFFFFFFFFFFFFFD  # scrcpy's generic and virtual finger ids (-2, -3): two simultaneous touches

    def _touch(self, action, x, y, pressure, pid=FINGER):  # INJECT_TOUCH_EVENT: type, action, pointer id, x, y, w, h, pressure, action button, buttons
        self.control.sendall(struct.pack(">BBQiiHHHii", 2, action, pid, int(x), int(y), W, H, pressure, 0, 0))

    def tap(self, x, y, hold=0.03):
        self._touch(0, x, y, 0xFFFF)
        time.sleep(hold)
        self._touch(1, x, y, 0)

    def swipe(self, x1, y1, x2, y2, ms=300, steps=12):
        # verified live (pan the village)
        self._touch(0, x1, y1, 0xFFFF)
        for i in range(1, steps + 1):
            time.sleep(ms / 1000 / steps)
            self._touch(2, x1 + (x2 - x1) * i / steps, y1 + (y2 - y1) * i / steps, 0xFFFF)
        self._touch(1, x2, y2, 0)

    def pinch(self, cx, cy, r0, r1, ms=400, steps=10):
        """Two fingers on the horizontal line through (cx,cy), radius r0 -> r1. r1 < r0 = fingers together = zoom OUT (verified live: zooms out to the full village)."""
        a, b = self.FINGER, self.FINGER2
        self._touch(0, cx - r0, cy, 0xFFFF, a)
        self._touch(0, cx + r0, cy, 0xFFFF, b)
        for i in range(1, steps + 1):
            time.sleep(ms / 1000 / steps)
            r = r0 + (r1 - r0) * i / steps
            self._touch(2, cx - r, cy, 0xFFFF, a)
            self._touch(2, cx + r, cy, 0xFFFF, b)
        self._touch(1, cx - r1, cy, 0, a)
        self._touch(1, cx + r1, cy, 0, b)

    def key(self, code):
        # verified live (BACK, keycode 4, closes shop/magic popups). INJECT_KEYCODE: type 0, action (0 down, 1 up), keycode, repeat, metastate
        for action in (0, 1):
            self.control.sendall(struct.pack(">BBiii", 0, action, int(code), 0, 0))

    def stop(self):
        for s in (self.video, self.control):
            if s:
                try:
                    s.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                s.close()
        self.video = self.control = None
        if self.srv:
            self.srv.terminate()
            self.srv = None
        try:
            self._adb("forward", "--remove", f"tcp:{self.port}")
            # only OUR server (own scid): a blanket kill of every scrcpy server also killed the bot's session when the panel's viewer stopped
            self._adb("shell", f"pkill -f '[s]cid={self.scid}'")
        except DeviceLost:  # nothing to clean up on a device that does not answer
            pass
