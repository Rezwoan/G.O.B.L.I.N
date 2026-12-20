---
description: Set up GOBLIN on this computer (macOS, Windows or Linux) and check that it is ready
---
Set up GOBLIN from this repository on this computer. Read README.md first. Work through the steps in order, check each one before the
next, and tell the user in one line what you are doing. Ask before installing system software.

Rules that hold the whole time:
- Do not tap, swipe or attack in the game unless the user says yes to that exact action. Never press Start in the control panel.
- Never spend gems, buy anything, or open account settings. The user signs in to the game and accepts its prompts themselves; never type a password.
- Do not commit or push.

1. Detect the operating system. Tell the user the platform status from README.md (Windows and Linux have not been played live yet) and the
   account risk (automating Clash of Clans is against Supercell's terms) and ask whether to continue.
2. Python 3.12 or newer. If missing: macOS `brew install python`, Windows `winget install Python.Python.3.13`, Linux the distro package.
3. Virtual environment and dependencies. macOS/Linux: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.
   Windows: `py -3 -m venv .venv` then `.venv\\Scripts\\pip install -r requirements.txt`. Use the venv's python for every later step.
4. adb. If `adb version` fails: macOS `brew install android-platform-tools`, Windows `winget install Google.PlatformTools`,
   Linux `sudo apt install adb` (or the distro's android-tools).
5. Tests: `python -m pytest -q`. They run on saved frames and need no game. Fix a failing setup before going on.
6. Emulator. Have the user install it (README.md "Emulator"), set 1920x1080 and 320 DPI, turn Android Debug Bridge on, install Clash of
   Clans, sign in, set the game language to English and leave it on the home village.
7. `python -m tools.doctor`. Fix each `FIX` line and run it again until it says `ready` (the army line stays until step 8). If the device is
   not on 127.0.0.1:5555, find it with `adb devices` or the emulator's ADB settings and set GOBLIN_SERIAL as README.md shows.
8. Army. Ask which troops, spells and siege machine to use. Say that the next command taps the game to rebuild the current army, wait for a
   yes, then run `python -m tools.army "troops: ...; spells: ...; siege: ..."` and check its `"ok": true`.
9. Open the control panel: `python -m ui.app` (macOS can also build an app with `python -m tools.make_app`). Tell the user to choose the goal
   and press Start themselves, and how to stop.
