# device/
- `adb.py`: `AdbDevice` (frame via `exec:screencap`, 185 ms, fallback) + `record()`.
- `scrcpy.py`: `Scrcpy` (30 fps stream, latest frame 0.1 ms, tap via the control socket).
- `scrcpy-server-v5.1`: upstream scrcpy server (Apache-2.0, https://github.com/Genymobile/scrcpy/releases/tag/v5.1),
  unmodified, sha256 `7adb82c9634e015df3b34d7eef44a2a0fde4cd2a5d302a886e438e47f15c1739` (checked against upstream SHA256SUMS).
