"""The control panel answers only its own page and local scripts, and never mistakes another program for its farm."""
import os

from ui import server


def ours(host, origin=None):
    h = server.H.__new__(server.H)
    h.headers = {"Host": host, **({"Origin": origin} if origin else {})}
    return h._ours()


def test_a_website_cannot_drive_the_panel():
    assert ours("127.0.0.1:8765") and ours("127.0.0.1:8765", "http://127.0.0.1:8765")
    assert not ours("127.0.0.1:8765", "https://example.com") and not ours("example.com:8765")


def test_a_reused_process_number_is_not_the_farm():
    assert not server._alive(os.getpid(), 0.0)  # this test process is alive but is not `python -m tools.x`


def test_more_free_builders_than_exist_is_a_misread(monkeypatch):
    from vision import ocr
    import numpy as np
    monkeypatch.setattr(ocr, "read_text", lambda img, line=0: [("11/6 0/1", 1.0, 0.5, 0.5)])
    assert ocr.read_builders(np.zeros((1080, 1920, 3), np.uint8)) == {}
