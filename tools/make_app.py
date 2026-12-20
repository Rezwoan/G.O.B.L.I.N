"""python -m tools.make_app : build dist/GOBLIN.app, a double-clickable launcher (a tiny shell script bundle, no code signing needed for a local build)."""
import os
import stat
import sys
from pathlib import Path

if sys.platform != "darwin":
    raise SystemExit("GOBLIN.app is macOS only: run `python -m ui.app` instead")

ROOT = Path(__file__).resolve().parent.parent
app = ROOT / "dist" / "GOBLIN.app" / "Contents"
(app / "MacOS").mkdir(parents=True, exist_ok=True)
(app / "Info.plist").write_text("""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict><key>CFBundleName</key><string>GOBLIN</string><key>CFBundleDisplayName</key><string>GOBLIN</string>
<key>CFBundleIdentifier</key><string>local.goblin.bot</string><key>CFBundleExecutable</key><string>GOBLIN</string>
<key>CFBundlePackageType</key><string>APPL</string><key>CFBundleVersion</key><string>2</string><key>LSUIElement</key><false/></dict></plist>
""")
exe = app / "MacOS" / "GOBLIN"
exe.write_text(f'#!/bin/bash\ncd "{ROOT}" && source .venv/bin/activate && exec python -m ui.app >> logs/app.log 2>&1\n')
exe.chmod(exe.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
(ROOT / "logs").mkdir(exist_ok=True)
print(f"built {app.parent}")
