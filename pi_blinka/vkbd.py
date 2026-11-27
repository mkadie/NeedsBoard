#!/usr/bin/env python3
"""Virtual keyboard for remote/headless testing (dev tool, not demo).

Creates a uinput keyboard ("trex-virtual-kbd") and replays key names written
to /tmp/keys.fifo, so the app can be driven over SSH exactly as if a second
USB keyboard were attached (it also exercises the merged-keyboard path in
input_backend.py).

Run (needs root for /dev/uinput; uses the app venv for the evdev module):
    sudo systemd-run --unit=trex-vkbd --collect \
        /home/trex/trex-talker/.venv/bin/python -u \
        /home/trex/trex-talker/pi_blinka/vkbd.py

Drive it:
    echo KEY_RIGHT > /tmp/keys.fifo     # arrows / KEY_ENTER / KEY_1..KEY_0
    echo QUIT      > /tmp/keys.fifo     # exit the daemon

NOTE: the app enumerates keyboards at startup — start this daemon BEFORE the
app (or restart the app) so the virtual device is picked up.
"""

import os
import time

from evdev import UInput, ecodes as e

KEYS = [e.KEY_UP, e.KEY_DOWN, e.KEY_LEFT, e.KEY_RIGHT, e.KEY_ENTER,
        e.KEY_SPACE, e.KEY_1, e.KEY_2, e.KEY_3, e.KEY_4, e.KEY_5,
        e.KEY_6, e.KEY_7, e.KEY_8, e.KEY_9, e.KEY_0, e.KEY_A]
FIFO = "/tmp/keys.fifo"

ui = UInput({e.EV_KEY: KEYS}, name="trex-virtual-kbd")
try:
    os.mkfifo(FIFO)
except FileExistsError:
    pass
os.chmod(FIFO, 0o666)
print("vkbd ready", flush=True)

while True:
    with open(FIFO) as f:           # blocks until a writer opens the fifo
        for line in f:
            name = line.strip()
            if not name:
                continue
            if name == "QUIT":
                raise SystemExit
            code = getattr(e, name, None)
            if code is None:
                print("unknown key:", name, flush=True)
                continue
            ui.write(e.EV_KEY, code, 1)
            ui.syn()
            time.sleep(0.06)        # realistic press duration
            ui.write(e.EV_KEY, code, 0)
            ui.syn()
            print("injected", name, flush=True)
