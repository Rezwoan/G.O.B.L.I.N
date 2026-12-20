# GOBLIN

A Clash of Clans bot that plays in an Android emulator over ADB, with a control panel in its own window. It farms multiplayer bases, fills
your storages and upgrades walls while you are away. It never spends gems, never buys anything and never touches account settings.

> **Risk:** automating Clash of Clans is against Supercell's Terms of Service. Your account can be banned. Use it at your own risk.

## Set it up with Claude Code
Install [Claude Code](https://claude.com/claude-code), then:

```
git clone https://github.com/Rezwoan/G.O.B.L.I.N.git
cd G.O.B.L.I.N
claude "/goblin-setup"
```

Claude installs what is missing, runs the tests, checks your emulator and opens the panel. It asks before it installs anything or touches
the game, and leaves pressing Start to you.

## Platforms
| System | State |
|---|---|
| macOS (Apple silicon), BlueStacks Air | Used daily on a real village: farming, army loading, wall upgrades |
| Windows, BlueStacks 5 | Code written for it, **not yet run** |
| Linux, Android emulator or Waydroid | Install and tests pass in a clean container; **never played**, and you must find an emulator that runs the game |

Built and tested on one Town Hall 19 account. The game language must be **English**. The attack assumes four heroes.

## Emulator
The bot's templates and tap positions are cut for exactly one screen:

- **1920x1080**, **320 DPI**
- **Android Debug Bridge** on (BlueStacks: Settings > Advanced)
- Clash of Clans installed, signed in, game full screen

macOS: BlueStacks Air. Windows: BlueStacks 5. Linux has no BlueStacks: use an Android Studio virtual device with Google Play, or Waydroid.

## Manual setup
Python 3.12+ and `adb` (Android platform-tools) on the PATH.

```
# macOS / Linux
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt

# Windows (PowerShell)
py -3 -m venv .venv; .venv\Scripts\python -m pip install -r requirements.txt
```

On Windows, write `.venv\Scripts\python` wherever these commands say `python` (or activate the venv, if your PowerShell allows scripts).

```
python -m tools.doctor        # checks adb, emulator, screen, game, OCR, army; fix what it lists
python -m tools.army "troops: electro dragon x11, minion x11; spells: rage x5, freeze x1; siege: stone slammer x1"
python -m ui.app              # the control panel; press Start there
```

**Set your army once before the first Start.** The bot remembers it, and loads it again at the start of every run (it replaces whatever
army is in the game). Use troops your village has, sized to your camps. On macOS, `python -m tools.make_app` builds `dist/GOBLIN.app`.

If your emulator is somewhere else, set these before starting:

| Variable | Meaning | Default |
|---|---|---|
| `GOBLIN_SERIAL` | adb device, see `adb devices` | `127.0.0.1:5555` |
| `GOBLIN_ADB` | path to adb | the one on the PATH |
| `GOBLIN_EMULATOR_CMD` | command that starts your emulator | BlueStacks on macOS and Windows |

macOS/Linux: `export GOBLIN_SERIAL=emulator-5554`. Windows PowerShell: `$env:GOBLIN_SERIAL="127.0.0.1:5565"`.

## The window
It runs at http://127.0.0.1:8765, on this computer only. Closing the window leaves a running farm running; open it again to see or stop it.

| Page | What you set there |
|---|---|
| General | Goal (max walls / fill storages / one upgrade), Start, Stop after this attack, Stop now, live view |
| Attack Army | The army as a typed command, which bases to attack (minimum loot) |
| Loot & Storage | Which storages to fill, how full before spending, gold to keep back |
| Clan & Village | Clan Castle request, collectors |
| Upgrades | Wall level limit, what is left to do |
| Bot Runtime | Attack/time limits, breaks, active hours, how many problems in a row before stopping |
| Statistics, Log | Loot per attack, recent problems, the raw log |

## Walls and builders
A wall upgrade needs one free builder. With all builders busy the bot keeps looting, and once the storages are full it rests and checks
again every 15 minutes. It never offers gems to free a builder. The game limits how many walls can reach the top level.

## When something goes wrong
The bot waits, reconnects, restarts the game and tries again; it stops only after several problems in a row and says why in the status line.
The screen at each problem is saved in `logs/problems/` (local only, it can show names). An unknown screen is never tapped.

**Do not tap the game while the bot runs**: your taps and its taps collide.

## Without the window
`python -m tools.farm [--goal walls|fill|"upgrade:<name>"] [--attacks N] [--hours H]`. Settings are in `state/settings.json`.

## Development
The first version of this bot is on the `legacy` branch.

`python -m pytest -q` runs offline on saved frames. Apple Vision reads the numbers on macOS,
[RapidOCR](https://github.com/RapidAI/RapidOCR) elsewhere. To test the second one on a Mac: `pip install rapidocr==3.10.1
onnxruntime==1.32.0`, then `GOBLIN_OCR=rapid python -m pytest -q`. Layers: `device/`, `vision/`, `engine/`, `modules/`, `ui/`; plan and findings
in `PLAN.md`. `device/scrcpy-server-v5.1` is the unmodified server from [scrcpy](https://github.com/Genymobile/scrcpy) (Apache-2.0).
