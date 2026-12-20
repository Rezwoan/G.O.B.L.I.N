"""Change the current army from a text command (never Saved Recipes):
  python -m tools.army "troops: electro dragon x11, minion x11; spells: rage x5, freeze x1; siege: stone slammer x1"
Blocks you leave out stay as they are. A bare name means x1."""
import re
import sys


def parse(text):
    """'troops: a x2, b; spells: c x5' -> {'troops': {'a': 2, 'b': 1}, 'spells': {'c': 5}}. Raises ValueError on an unknown block."""
    out = {}
    for part in text.split(";"):
        if not part.strip():
            continue
        kind, _, body = part.partition(":")
        kind = kind.strip().lower()
        if kind not in ("troops", "spells", "siege"):
            raise ValueError(f"unknown block {kind!r} (use troops / spells / siege)")
        out[kind] = {}
        for item in body.split(","):
            m = re.fullmatch(r"\s*(.+?)(?:\s*[x×]\s*(\d+)|\s+(\d+))?\s*", item)
            if m and m.group(1):
                out[kind][m.group(1)] = int(m.group(2) or m.group(3) or 1)
    return out


def main():
    import json
    import time

    from device.scrcpy import Scrcpy
    from engine import nav
    from modules import army
    from vision import ocr
    spec = parse(" ".join(sys.argv[1:]))
    sc = Scrcpy().start(control=True)
    time.sleep(0.4)
    ocr.warm_up()
    try:
        if not nav.ensure_game(sc):  # starts the game when it is not in front; BlueStacks itself is started by the capture
            raise SystemExit("could not reach the home village: nothing was changed")
        print(json.dumps(army.set_army(sc, **spec), default=str))
    finally:
        sc.stop()


if __name__ == "__main__":
    main()
