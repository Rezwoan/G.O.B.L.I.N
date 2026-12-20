# Spike: input on BlueStacks Air, 2026-12-18 (status: DONE: tap lands, latency measured, scrcpy control chosen)

**Resolved 2026-12-18 (later): the user enabled ADB in BlueStacks settings.** After BlueStacks restarted, `adb shell` is a normal shell
(`uid=2000(shell)`, `echo`, `id`, `ls`, `pm`, `wm size` -> 1080x1920 portrait native / 320 dpi, `push` works; `input`, `app_process`,
`uiautomator` exist). Everything below describes the state BEFORE the setting was on and explains the earlier "closed" errors.
With the user's OK (2026-12-18) taps were sent: X-Bow tapped at (770,770) -> selected (info bar + range ring, nothing spent), empty grass tapped to deselect.
(Lesson: a guessed "empty" spot, (540,640), was a Guardian Shrine: hit areas extend past the sprite. Pick spots from a uniform-green-patch search, then look.)

## Results: end-to-end tap latency (`spikes/input_latency.py`, 6 select+deselect cycles per method = 12 samples, 0 failed cycles each)
Measured from issuing the tap to the first scrcpy frame (30 fps, so +-33 ms granularity) showing the Info/Upgrade bar appear/disappear.
The game's own UI response (~100 ms) is in every number, so differences between methods are small.

| Method | tap -> visible effect, median (min-max) | call blocks for | verdict |
|---|---:|---:|---|
| A `adb shell input tap` (process per tap) | 144 ms (124-178) | 30 ms | works; spawn per tap |
| B adbutils `d.shell("input tap")` | 146 ms (115-178) | 32 ms | same cost, no spawn |
| C persistent `adb shell`, command on stdin | 121 ms (96-161) | 0 ms | fastest, text based |
| **D scrcpy control socket (touch DOWN, 30 ms hold, UP)** | **145 ms** (127-197) | 35 ms (the hold) | **CHOSEN**: no spawn, real multi-touch and timed MOVE events for deployment/swipes |

Not measured: uiautomator2 (installs an APK + agent service on the user's emulator; nothing it offers is needed: clipboard can be added later).
`device/scrcpy.py` also has swipe() and key() (same wire format, unit-tested offline); NOT yet run live: needs the user's OK (a swipe pans the village camera).
Fallback if the control socket misbehaves: C.

## What BlueStacks Air's adb allows (probed with read-only commands)
Works: `shell`/`exec` of `getprop`, `dumpsys ...`, `logcat`, `screencap`. `forward` (host side only).
`error: closed` for EVERYTHING else: `id`, `echo`, `ls`, `cat`, `sh -c`, `settings`, `pm`, `am`, `wm`, `input`, `app_process`,
`screenrecord`, `getevent`, `uiautomator`, `ps`, `cmd`; interactive `adb shell` and `exec-in sh`; `adb push` ("protocol fault").
Second transport (`adb connect 127.0.0.1:5555`, BlueStacks listens on host :5555) behaves identically. `adb kill-server`/`reconnect` change nothing.
(One harmless `input keyevent 0` was attempted as part of this probe; it was refused, nothing reached the game.)
=> `adb shell input tap`, persistent shell, scrcpy control and uiautomator2 are all impossible on this emulator build.
This also explains the old note "`wm size` fails". ACBot's guide says BlueStacks is "buggy", likely the same cause.

## Options (not measured yet)
A. **Mac-native clicks into the BlueStacks window** (Quartz CGEvent, `CGEventPostToPid`): zero install, keeps frames over adb (185 ms).
   Needs the user to grant Accessibility (and the window must be visible, not minimised). Coordinates: 1920x1080 frame -> window rect
   (2562x1326 at (0,113) now, so the game view is letterboxed; calibrate once). Takes no device-side route, so no adb latency.
B. **Move the bot to another Android emulator with a full adb** (Android Studio AVD arm64 via HVF, or MuMu/LDPlayer on Windows):
   everything in the plan works unchanged (input tap, scrcpy 50 ms frames, uiautomator2). Cost: multi-GB download, re-login to the account.
C. Check BlueStacks Air's own Settings (Advanced) for a fuller ADB/shell toggle: the user would have to look; nothing found on our side.

## Rapid-fire throughput (`spikes/input_throughput.py`, 2026-12-18)
Barrier = SET_CLIPBOARD with a sequence number (server acks after all earlier messages; side effect: the emulator clipboard now holds "x").
Barrier round trip when idle: 1.8 ms.

| taps (empty grass) | hold between DOWN and UP | server finished | rate |
|---|---:|---:|---:|
| 20 / 60 | 30 ms | 665 / 2018 ms | 30 taps/s (limited by the hold we sleep) |
| 20 / 60 | 10 ms | 246 / 734 ms | 81 taps/s (same) |
| 20 / 60 | 0 ms | 9 / 21 ms | 2300-2800 taps/s: the socket and server are never the limit |

Game side: select/deselect of the X-Bow, 20 alternating taps at 250 ms and at 120 ms spacing: screen ended idle both times (no tap dropped).
Hold of 0, 5, 10 and 20 ms each registered a select in the game. Conclusion: **input speed is not a constraint; deploy pacing is OUR choice**
(and should be human-like with jitter anyway). Not measured: multi-touch, and how the game treats >100 taps/s (would look inhuman; do not).
