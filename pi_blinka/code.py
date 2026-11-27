"""Proof-of-concept: T-Rex Talker on Raspberry Pi 4 + Blinka.

Standalone harness that exercises all three Blinka backends together — HDMI
displayio output, evdev keyboard input, and ALSA audio — without pulling in the
full Machine/menu stack. Run it on a Pi 4 (Raspberry Pi OS) to confirm the
platform before doing the full port:

    SDL_VIDEODRIVER=kmsdrm python3 code.py     # console / kiosk (no desktop)
    python3 code.py                            # from a desktop session

What it does: draws a button grid with a yellow selection highlight. Arrow keys
move the highlight; Enter/Space or a number key "presses" a cell — flashing it
and playing a sound. Either attached USB keyboard drives it (merged input).

Deps:  pip3 install adafruit-blinka adafruit-blinka-displayio \
                     blinka-displayio-pygamedisplay evdev
       sudo apt install python3-pygame sox libsox-fmt-mp3
       sudo usermod -aG input $USER   # then re-login
"""

import os
import time

import displayio

from display_backend import make_display, service
from audio_backend import BlinkaAudioPlayer
from input_backend import EvdevKeyboardInput


# Minimal hardware_config-style variant for the POC. In the full port this
# becomes a "PI4_BLINKA" entry in hardware_config.py.
CONFIG = {
    "name": "PI4_BLINKA",
    # Logical resolution — the app, menus, and BMP assets are authored here.
    "screen_width": 320,
    "screen_height": 240,
    # Auto-detect the physical HDMI mode + integer pixel-scale from the board
    # (platform_detect.py): Pi 4/400/Zero 2 W -> 1280x720 x3 -> 960x720
    # pillarbox. Set hdmi_width/hdmi_height/framebuffer_pixel_scale here to
    # override the auto choice on any board.
    "auto_profile": True,
    "blinka_fullscreen": True,
    "button_cols": 4,
    "button_rows": 2,
    "volume": 80,
    "playback_speed": 100,
    "codec_sample_rate": 22050,
    "evdev_grab": False,        # True to stop the Linux console seeing keys
}

# A button sound to play on press, if present (relative to this dir).
_SOUND = os.path.join(os.path.dirname(__file__), "..", "button_sounds", "yes.mp3")

_BG = 0x202830
_CELL = 0x3A4A5A
_FLASH = 0x40C040
_HILITE = 0xFFFF00


def _build_scene(cols, rows, w, h):
    """Build a simple grid scene; return (root_group, cell_tilegrids, highlight)."""
    root = displayio.Group()

    # Solid background.
    bg_bmp = displayio.Bitmap(w, h, 1)
    bg_pal = displayio.Palette(1)
    bg_pal[0] = _BG
    root.append(displayio.TileGrid(bg_bmp, pixel_shader=bg_pal))

    zw, zh = w // cols, h // rows
    pad = max(4, min(zw, zh) // 20)
    cells = []
    for i in range(cols * rows):
        col, row = i % cols, i // cols
        bmp = displayio.Bitmap(zw - 2 * pad, zh - 2 * pad, 2)
        pal = displayio.Palette(2)
        pal[0] = _CELL
        pal[1] = _FLASH
        tg = displayio.TileGrid(
            bmp, pixel_shader=pal, x=col * zw + pad, y=row * zh + pad)
        root.append(tg)
        cells.append((tg, bmp))

    # Border-only yellow highlight (mirrors DisplayManager._create_highlight).
    hb = max(2, min(zw, zh) // 16)
    hbmp = displayio.Bitmap(zw, zh, 2)
    hpal = displayio.Palette(2)
    hpal[0] = _BG
    hpal.make_transparent(0)
    hpal[1] = _HILITE
    for x in range(zw):
        for b in range(hb):
            hbmp[x, b] = 1
            hbmp[x, zh - 1 - b] = 1
    for y in range(zh):
        for b in range(hb):
            hbmp[b, y] = 1
            hbmp[zw - 1 - b, y] = 1
    highlight = displayio.TileGrid(hbmp, pixel_shader=hpal, x=0, y=0)
    root.append(highlight)

    return root, cells, highlight, (zw, zh)


def main():
    cols, rows = CONFIG["button_cols"], CONFIG["button_rows"]
    display = make_display(CONFIG)
    w, h = display.width, display.height

    root, cells, highlight, (zw, zh) = _build_scene(cols, rows, w, h)
    display.root_group = root

    audio = BlinkaAudioPlayer(CONFIG)
    keys = EvdevKeyboardInput(CONFIG)

    print("POC running. Arrows = move, Enter/Space/number = press, Ctrl-C = quit.")
    flash_until = 0.0
    flash_cell = -1
    last_sel = -1
    try:
        while True:
            if not service(display):       # window closed / quit
                break

            # Move the highlight to follow keyboard selection.
            sel = keys.selected_index
            if sel != last_sel:
                highlight.x = (sel % cols) * zw
                highlight.y = (sel // cols) * zh
                last_sel = sel

            pressed = keys.poll()
            if pressed is not None:
                print("PRESS cell", pressed)
                cells[pressed][1].fill(1)          # flash green
                flash_cell = pressed
                flash_until = time.monotonic() + 0.25
                if os.path.exists(_SOUND):
                    audio.play(_SOUND)

            if flash_cell >= 0 and time.monotonic() >= flash_until:
                cells[flash_cell][1].fill(0)        # back to normal
                flash_cell = -1

            time.sleep(0.01)
    except KeyboardInterrupt:
        pass
    finally:
        keys.deinit()
        print("POC exited.")


if __name__ == "__main__":
    main()
