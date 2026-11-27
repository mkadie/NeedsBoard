#!/usr/bin/env python3
"""Blinka entry point — run the full T-Rex Talker app on a Raspberry Pi.

Selects the PI_BLINKA variant, injects the repo root as `fs_base` so the app's
absolute asset paths ("/menus", "/button_sounds", …) resolve under Linux, then
runs the Machine main loop. The app renders at logical 320x240; the board's
physical HDMI mode is auto-detected (platform_detect.py).

Kiosk (console, no desktop):
    SDL_VIDEODRIVER=kmsdrm \\
    /home/trex/trex-talker/.venv/bin/python /home/trex/trex-talker/pi_blinka/run_app.py
"""
import os
import sys

# Repo root = parent of this pi_blinka/ directory.
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Run from the repo root so the menus/ tree and sibling modules resolve.
os.chdir(REPO_ROOT)
sys.path.insert(0, REPO_ROOT)
sys.path.insert(0, os.path.join(REPO_ROOT, "pi_blinka"))

import hardware_config
# Tell resolve_path() where the app's "/menus", "/button_sounds" actually live.
hardware_config.VARIANTS["PI_BLINKA"]["fs_base"] = REPO_ROOT

from machine import Machine

if __name__ == "__main__":
    app = Machine(variant_name="PI_BLINKA", menus_dir="/menus")
    app.run()
