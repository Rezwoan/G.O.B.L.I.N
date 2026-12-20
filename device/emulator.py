"""The emulator the bot plays on, over adb (BlueStacks by default). The one place that knows the serial, the app id and how to start them.
BlueStacks only registers as emulator-5554 when the adb server scans it at its own start, so the bot always connects by address.
Overrides: GOBLIN_ADB (adb program), GOBLIN_SERIAL (device), GOBLIN_EMULATOR_CMD (command that starts your emulator)."""
import os
import shlex
import shutil
import subprocess
import sys
import time


def _find_adb():
    for p in (os.environ.get("GOBLIN_ADB"), "/opt/homebrew/bin/adb", shutil.which("adb")):  # Homebrew first: the .app has a short PATH
        if p and os.path.exists(p):
            return p
    return "adb"


ADB = _find_adb()
SERIAL = os.environ.get("GOBLIN_SERIAL", "127.0.0.1:5555")
APP = "com.supercell.clashofclans"
EMULATOR = "BlueStacks"


def _run(cmd, timeout=20):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=timeout).stdout.strip()
    except (subprocess.TimeoutExpired, OSError):
        return ""


def adb(*args, timeout=20):
    """stdout of `adb -s SERIAL ...`, "" when the device is not there."""
    return _run([ADB, "-s", SERIAL, *args], timeout)


def booted():
    return adb("shell", "getprop sys.boot_completed", timeout=5) == "1"


def running():
    if sys.platform == "win32":
        return "HD-Player.exe" in _run(["tasklist", "/FI", "IMAGENAME eq HD-Player.exe"])
    return bool(_run(["pgrep", "-x", EMULATOR]))


def start_command():
    """What starts the emulator here, or None when the user has to start it. Windows gets one string through `start`, which hands the
    emulator its own parent: "Stop now" kills the farm's process tree and must not take the emulator with it."""
    own = os.environ.get("GOBLIN_EMULATOR_CMD")
    if sys.platform == "win32":
        exe = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "BlueStacks_nxt", "HD-Player.exe")
        own = own or (f'"{exe}"' if os.path.exists(exe) else None)
        return f'cmd /c start "" {own}' if own else None
    if own:
        return shlex.split(own)
    return ["open", "-a", EMULATOR] if sys.platform == "darwin" else None


_launched = 0.0


def ensure(log=print, wait=300.0, cancelled=lambda: False):
    """Make the device answer adb, starting BlueStacks when it is not running. True when Android has booted."""
    if booted():
        return True
    global _launched
    cmd = start_command()
    if cmd and not running() and time.time() - _launched > 300:  # a custom emulator cannot be seen running: do not start copies of it
        _launched = time.time()
        log("the emulator is not running: starting it")
        try:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError as e:
            log(f"could not start the emulator ({e}): start it yourself")
    end = time.time() + wait
    while time.time() < end and not cancelled():
        if "offline" in _run([ADB, "devices"]):
            _run([ADB, "disconnect", SERIAL])
        _run([ADB, "connect", SERIAL])
        if booted():
            log("emulator is up")
            return True
        time.sleep(3)
    log(f"the emulator does not answer on {SERIAL}: start the emulator and turn on Android Debug Bridge (BlueStacks: Settings > Advanced)")
    return False


def game_in_front():
    return bool(adb("shell", "pidof", APP)) and APP in adb("shell", "dumpsys window | grep mCurrentFocus")


def launch_game():
    adb("shell", "monkey", "-p", APP, "-c", "android.intent.category.LAUNCHER", "1")


def stop_game():
    """Force-stop the game app (the village lives on the server; a relaunch is the safe way out of any stuck screen)."""
    adb("shell", "am", "force-stop", APP)
