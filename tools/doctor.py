"""python -m tools.doctor : is this computer ready for GOBLIN? Read-only: it connects adb and looks, never taps, never starts anything."""
import subprocess
import sys

from device import emulator
from modules import army
from vision import ocr


def main():
    bad = 0

    def check(ok, what, fix):
        nonlocal bad
        bad += not ok
        print(f"{'ok  ' if ok else 'FIX '} {what}" + ("" if ok else f"  ->  {fix}"))

    check(sys.version_info >= (3, 12), f"Python {sys.version.split()[0]}", "install Python 3.12 or newer and rebuild .venv")
    try:
        ver = subprocess.run([emulator.ADB, "version"], capture_output=True, text=True, timeout=20).stdout.splitlines()[0]
    except (OSError, IndexError, subprocess.TimeoutExpired):
        ver = ""
    check(bool(ver), f"adb: {ver or 'not found'}", "install Android platform-tools, or set GOBLIN_ADB")
    try:
        ocr.warm_up()
        check(True, f"OCR engine: {ocr.ENGINE}", "")
    except Exception as e:
        check(False, f"OCR engine {ocr.ENGINE}: {e}", "pip install -r requirements.txt")
    if ver:
        emulator._run([emulator.ADB, "connect", emulator.SERIAL])
        up = emulator.booted()
        check(up, f"emulator answers on {emulator.SERIAL}", "start the emulator, turn Android Debug Bridge on, or set GOBLIN_SERIAL")
        if up:
            size, density = emulator.adb("shell", "wm size"), emulator.adb("shell", "wm density")
            last = lambda s: s.split(":")[-1].strip()  # "Override ..." wins over "Physical ..."
            check(sorted(last(size).split("x")) == ["1080", "1920"], f"screen {last(size)}", "set the emulator to 1920x1080")
            check(last(density) == "320", f"density {last(density)} dpi", "set the emulator DPI to 320")
            check("package:" in emulator.adb("shell", "pm", "path", emulator.APP), "Clash of Clans installed", "install it in the emulator and sign in yourself")
    check(bool(army.current().get("troops")), "your army is saved for the bot", 'python -m tools.army "troops: ...; spells: ...; siege: ..." (with the game running)')
    print("ready" if not bad else f"{bad} thing(s) to fix")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
