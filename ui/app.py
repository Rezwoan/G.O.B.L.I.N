"""GOBLIN as a desktop app: `python -m ui.app` starts the panel server and opens it in its own standalone window (Chrome --app mode with a private
profile, so no tabs or address bar and your normal Chrome is untouched). Closing the window leaves a running farm running; reopen to see it again."""
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

from ui import server

ROOT = Path(__file__).resolve().parent.parent
PORT = 8765


def up():
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def browser():
    """A Chrome-family browser that can open a bare app window, or None."""
    win = [os.path.join(os.environ.get(v, ""), p) for v in ("ProgramFiles", "ProgramFiles(x86)", "LocalAppData")
           for p in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe")]
    paths = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", *win,
             *(shutil.which(n) for n in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"))]
    return next((p for p in paths if p and os.path.isabs(p) and os.path.exists(p)), None)


def main():
    own_server = not up()
    if own_server:
        threading.Thread(target=server.main, args=(PORT,), daemon=True).start()
        for _ in range(50):
            if up():
                break
            time.sleep(0.1)
    exe = browser()
    if not exe:  # no app window here: a normal browser tab, and the server stays until Ctrl+C
        webbrowser.open(f"http://127.0.0.1:{PORT}")
        print(f"GOBLIN: http://127.0.0.1:{PORT} (Ctrl+C to close)")
        while own_server:
            time.sleep(3600)
        return
    prof = ROOT / "state" / "chrome-profile"
    prof.mkdir(parents=True, exist_ok=True)
    win = subprocess.Popen([exe, f"--app=http://127.0.0.1:{PORT}", f"--user-data-dir={prof}", "--window-size=1240,820", "--no-first-run",
                            "--no-default-browser-check", "--disable-features=Translate"])
    win.wait()  # the window is the app: when it closes, the server (a daemon thread) ends with us


if __name__ == "__main__":
    main()
