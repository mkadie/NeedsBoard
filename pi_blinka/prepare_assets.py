#!/usr/bin/env python3
"""Convert menu artwork into Blinka-safe BMPs (run once after copying assets).

Why this exists
---------------
Blinka's displayio `OnDiskBitmap` mis-decodes **32-bit** BMPs (alpha channel /
non-standard pixel-data offsets) into colorful garble — real CircuitPython
tolerates files that Blinka does not. Icons larger than a grid cell are also a
problem: displayio never scales TileGrids, so oversized art bleeds across
cells. This script makes both classes of file safe:

  * every .bmp is re-saved as plain 24-bit RGB (the only layout Blinka's
    OnDiskBitmap decodes reliably), and
  * images that aren't backgrounds are shrunk (aspect-preserving) to fit one
    button cell.

Heuristic: an image whose width AND height both exceed half the logical screen
is treated as a full-screen background (size left alone, or clamped to the
screen with --fit-screen); anything else is an icon and is thumbnailed to the
cell. Override the geometry with the flags below if your menu grid differs.

Usage (on the Pi, venv has Pillow via setup_pi.sh):
    ./prepare_assets.py ~/trex-talker/lcd_images
    ./prepare_assets.py --screen 320x240 --cell 80x120 --fit-screen DIR ...
"""

import argparse
import sys

try:
    from PIL import Image
except ImportError:
    sys.exit("Pillow missing — run setup_pi.sh, or: pip install pillow")


def _wh(text):
    w, h = text.lower().split("x")
    return int(w), int(h)


def convert_dir(path, screen, cell, fit_screen):
    from pathlib import Path
    half_w, half_h = screen[0] // 2, screen[1] // 2
    count = 0
    for p in sorted(Path(path).glob("*.bmp")):
        im = Image.open(p)
        orig_mode, orig_size = im.mode, im.size
        im = im.convert("RGB")
        if im.width > half_w and im.height > half_h:
            kind = "background"
            if fit_screen and im.size != screen:
                im = im.resize(screen)
        else:
            kind = "icon"
            if im.width > cell[0] or im.height > cell[1]:
                im.thumbnail(cell)
        im.save(p, "BMP")
        count += 1
        print("%-32s %-10s %s %s -> RGB %s" %
              (p.name, kind, orig_mode, orig_size, im.size))
    return count


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("dirs", nargs="+", help="directories of .bmp files")
    ap.add_argument("--screen", type=_wh, default=(320, 240),
                    help="logical screen WxH (default 320x240)")
    ap.add_argument("--cell", type=_wh, default=(80, 120),
                    help="button cell WxH (default 80x120 = 4x2 grid)")
    ap.add_argument("--fit-screen", action="store_true",
                    help="also resize backgrounds to exactly the screen size")
    args = ap.parse_args()

    total = sum(convert_dir(d, args.screen, args.cell, args.fit_screen)
                for d in args.dirs)
    print("converted %d file(s)" % total)


if __name__ == "__main__":
    main()
