"""Spike 3b: how fast does the scrcpy control socket take taps, and does the game drop any?
(1) server-side rate: send N taps on empty grass, then GET_CLIPBOARD (SET_CLIPBOARD with a sequence number); the server acks only after it
    has processed all earlier messages, so ack time = time to inject all N. (Leaves the emulator clipboard = 'x'.)
(2) game-side drops: alternate X-Bow / empty grass at a fixed rate; an even number of taps with none dropped ends back at idle.
SENDS REAL TAPS (empty grass + select/deselect X-Bow). Run: python spikes/input_throughput.py"""
import socket
import statistics as st
import struct
import sys
import time
import numpy as np
sys.path.insert(0, ".")
from device.scrcpy import Scrcpy

BUILDING, GRASS = (770, 770), (1302, 533)
sc = Scrcpy().start(control=True)

seq = [0]
def barrier(timeout=5):
    seq[0] += 1  # SET_CLIPBOARD (type 9) with a sequence number is acknowledged (device msg type 1 + u64) after earlier messages ran
    sc.control.sendall(struct.pack(">BQBI", 9, seq[0], 0, 1) + b"x")
    sc.control.settimeout(timeout)
    def rd(n):
        buf = b""
        while len(buf) < n:
            buf += sc.control.recv(n - len(buf))
        return buf
    while True:  # device messages: 0 = clipboard text (u32 len + text), 1 = ack (u64 sequence)
        t = rd(1)[0]
        if t == 0:
            rd(struct.unpack(">I", rd(4))[0])
        elif t == 1:
            if struct.unpack(">Q", rd(8))[0] == seq[0]:
                return True
        else:
            return False

barrier(); time.sleep(0.2)
print("barrier round trip, idle:", end=" ")
t = []
for _ in range(10):
    a = time.perf_counter(); assert barrier(); t.append((time.perf_counter() - a) * 1000)
print(f"{st.median(t):.1f} ms")

for hold in (0.03, 0.01, 0.0):
    for n in (20, 60):
        a = time.perf_counter()
        for _ in range(n):
            sc.tap(*GRASS, hold=hold)
        sent = time.perf_counter() - a
        ok = barrier(); total = time.perf_counter() - a
        print(f"{n:3d} taps hold={hold*1000:2.0f} ms: sent in {sent*1000:5.0f} ms, server done in {total*1000:5.0f} ms -> {n/total:5.1f} taps/s  barrier ok={ok}")

def roi(f): return f[690:950:4, 650:1280:4].astype(np.int16)
def changed(a, b): return (np.abs(a - b).max(axis=2) > 40).mean()
time.sleep(0.8); idle = roi(sc.frame())
for gap in (0.25, 0.12):
    for _ in range(10):  # 20 taps alternating
        sc.tap(*BUILDING, hold=0.02); time.sleep(gap); sc.tap(*GRASS, hold=0.02); time.sleep(gap)
    time.sleep(1.0)
    c = changed(roi(sc.frame()), idle)
    print(f"alternating select/deselect, 20 taps, {gap*1000:.0f} ms apart: final screen vs idle changed {c:.2f} ({'idle again: no taps dropped' if c < 0.25 else 'NOT idle: a tap was dropped or mis-timed'})")
    if c >= 0.25:
        sc.tap(*GRASS); time.sleep(0.8)
sc.stop()
