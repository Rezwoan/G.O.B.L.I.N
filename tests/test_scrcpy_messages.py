import struct
from device.scrcpy import Scrcpy


class Sock:
    def __init__(self):
        self.sent = []

    def sendall(self, b):
        self.sent.append(b)


def test_tap_sends_down_then_up_as_32_byte_touch_messages():
    s = Scrcpy(); s.control = Sock(); s.tap(770, 770, hold=0)
    assert [len(m) for m in s.control.sent] == [32, 32]
    down, up = (struct.unpack(">BBQiiHHHii", m) for m in s.control.sent)
    assert down[:8] == (2, 0, 0xFFFFFFFFFFFFFFFE, 770, 770, 1920, 1080, 0xFFFF)  # type, DOWN, generic finger, x, y, w, h, pressure
    assert up[1] == 1 and up[7] == 0


def test_swipe_is_down_moves_up_and_key_is_two_14_byte_messages():
    s = Scrcpy(); s.control = Sock(); s.swipe(100, 100, 400, 100, ms=0, steps=3)
    acts = [struct.unpack(">BBQiiHHHii", m)[1] for m in s.control.sent]
    assert acts == [0, 2, 2, 2, 1]
    s.control.sent.clear(); s.key(4)
    assert [len(m) for m in s.control.sent] == [14, 14]


def test_pinch_uses_two_distinct_fingers_and_converges():
    s = Scrcpy(); s.control = Sock(); s.pinch(960, 540, 400, 100, ms=0, steps=2)
    msgs = [struct.unpack(">BBQiiHHHii", m) for m in s.control.sent]
    assert {m[2] for m in msgs} == {Scrcpy.FINGER, Scrcpy.FINGER2}
    downs = [m for m in msgs if m[1] == 0]
    assert sorted(m[3] for m in downs) == [560, 1360]            # x = cx -/+ 400
    ups = [m for m in msgs if m[1] == 1]
    assert sorted(m[3] for m in ups) == [860, 1060]              # x = cx -/+ 100
