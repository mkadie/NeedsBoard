# T-Rex Talker on Raspberry Pi 4 — Blinka backends (proof-of-concept)

Runs the T-Rex Talker UI on a **Raspberry Pi 4 under Raspberry Pi OS** using
**Adafruit Blinka** (CircuitPython libraries on Linux) instead of bare-metal
CircuitPython. This is the recommended path for the Open Sause / "Give Me Stuff"
demo — see `~/claude/coder/documents/pi4_broadcom_circuitpython_port_research.md`
for the full feasibility analysis and why bare-metal CircuitPython does **not**
work here (no audio modules, no USB host, and the video-glitch problem from the
720p fork).

## Why Blinka and not bare-metal

Under Linux, HDMI / I²C / USB / audio are independent kernel subsystems, so the
"I²C poll glitches the video" failure that makes the RP2350 720p fork
unacceptable **cannot happen**. Blinka delivers all four hard requirements at
once: 1080p displayio GUI, two USB keyboards, MP3/WAV audio, glitch-free I²C.

## What's here

| File | Replaces | Role |
|---|---|---|
| `display_backend.py` | the displayio-over-SPI/DVI setup in `display_manager.py` | HDMI displayio surface via `Blinka_Displayio_PyGameDisplay` |
| `audio_backend.py` | `AudioPlayer` (`audio_player.py`) | MP3/WAV over ALSA via `pygame.mixer` (+ `sox` for playback speed) |
| `input_backend.py` | the USB-HID-keyboard path in `input_manager.py` | merged keyboard input via Linux `evdev` |
| `code.py` | — | standalone POC harness wiring all three (no Machine needed) |
| `platform_detect.py` | — | board model → physical HDMI mode / pixel-scale / motion (auto + override) |
| `setup_pi.sh` | — | one-shot provisioning of a fresh RPi OS Lite install |
| `trex-talker.service` | — | systemd kiosk unit (enable = demo, disable = dev) |
| `INSTALL.md` | — | full microSD build / dev-vs-demo / golden-image / troubleshooting |
| `ZERO_NOTES.md` | — | how to add ARMv6 Pi Zero later (not built today) |

The backends mirror the **public APIs** of the classes they replace, so the
full port reuses your existing `machine.py`, `menu_*`, `action.py`,
`config_reader.py`, and subprogram code nearly unchanged.

Supported boards (one 64-bit RPi OS Lite image): **Pi 4, Pi 400, Pi Zero 2 W**.

## Setup

**Use [`INSTALL.md`](INSTALL.md)** — flash RPi OS Lite, then `./setup_pi.sh`
handles all dependencies, the 720p mode, audio, groups, and the kiosk service.

Manual quick path (deps only, for an existing install):

```bash
sudo apt install python3-pygame libegl-dev libsdl2-2.0-0 sox libsox-fmt-mp3 evdev
pip3 install adafruit-blinka adafruit-blinka-displayio \
             blinka-displayio-pygamedisplay evdev
sudo usermod -aG input,video,render,audio $USER   # re-login after
```

## Run the POC

```bash
cd ~/trex-talker/pi_blinka
SDL_VIDEODRIVER=kmsdrm python3 code.py     # console / kiosk (no desktop)
# or just `python3 code.py` from inside a desktop session
```

Arrow keys move the yellow highlight; **Enter/Space or a number key** "presses"
a cell (flashes it green + plays `../button_sounds/yes.mp3` if present). Either
attached USB keyboard works — input is merged. `Ctrl-C` quits.

## Resolution / hardware transparency

The app is authored at a **logical 320×240** (the existing menu/asset
resolution). The display backend hides the physical HDMI mode behind a
`LogicalDisplay` wrapper: the app sets a 320×240 `root_group` and the wrapper
transparently scales it ×3 → **960×720, pillarboxed inside a 1280×720 (720p)
frame**. The app, `DisplayManager`, and `machine.py` never see the scale,
pillarbox, or HDMI mode — to re-target a different monitor mode you change only
`hdmi_width`/`hdmi_height`/`framebuffer_pixel_scale` in the config.

```
CONFIG: screen_width/height = 320/240   (logical — app draws here)
        hdmi_width/height    = 1280/720 (physical HDMI mode)
        framebuffer_pixel_scale = 3      (320×240 ×3 = 960×720, centered)
```

## Things to verify on real hardware

1. **Frame rate.** Renders 320×240 ×3 → 960×720 in a 720p frame. Sprite/icon
   swaps + simple motion should be comfortable. (For a future 1080p target, set
   `hdmi_width/height = 1920/1080`; ×3 still gives 960×720 pillarbox, or author
   at a larger logical size — the wrapper handles either with no app changes.)
2. **Audio latency / device.** If sound comes out the wrong sink, set the
   default ALSA card (`raspi-config` → Audio, or an `~/.asoundrc`).
3. **`evdev_grab`.** Set `True` in `CONFIG` if console echo of keystrokes is a
   problem in a kiosk; it calls `EVIOCGRAB` so only this app sees the keys.

## Integrating into the full app (next step after the POC)

Goal: one codebase, two runtimes (CircuitPython on the MCU targets, CPython3 on
the Pi). Three changes:

1. **`display_manager.py` — add a `BLINKA_PYGAME` branch.** `displayio`/`fourwire`/
   `busio` already import fine under Blinka (provided by `adafruit-blinka-displayio`).
   In `__init__`'s dispatch add:
   ```python
   elif display_type == "BLINKA_PYGAME":
       from pi_blinka.display_backend import make_display
       self._spi = None
       self._display_bus = None
       self._backlight = None
       self._display = make_display(config)
   ```
   The lazy import keeps the CircuitPython targets (which lack the package) safe.
   Then have `machine.py`'s loop call `display_backend.service(self.display.display)`
   each iteration (replaces CircuitPython's implicit auto-refresh; the loop
   already sits at `machine.py:376-405`).

2. **`audio_player.py` / `input_manager.py` — select the Blinka backend.** These
   import `audiomp3` / hardware modules at top level, which fail under Blinka, so
   pick the implementation in `machine.py` instead of branching inside them:
   ```python
   if self._config.get("platform") == "blinka":
       from pi_blinka.audio_backend import BlinkaAudioPlayer as AudioPlayer
       from pi_blinka.input_backend import EvdevKeyboardInput as InputManager
   else:
       from audio_player import AudioPlayer
       from input_manager import InputManager
   ```
   (Or move the heavy top-level imports in those two files to lazy imports so
   they load under both runtimes.)

3. **Add a `PI_BLINKA` variant to `hardware_config.py`.** One variant covers all
   the Pi boards — the physical mode is auto-detected per board (`auto_profile`),
   so you don't hardcode it. The app stays at logical 320×240 and reuses the
   existing 320×240 menus/assets (e.g. the `CYD_PLUS` / `FRUITJAM_LCD_28` set):
   ```python
   "PI_BLINKA": {
       "name": "PI_BLINKA",
       "platform": "blinka",
       "display_type": "BLINKA_PYGAME",
       "screen_width": 320, "screen_height": 240,   # logical (app sees this)
       "auto_profile": True,        # board -> hdmi mode / pixel_scale / motion
       # Override auto on any board by setting these explicitly:
       # "hdmi_width": 1280, "hdmi_height": 720, "framebuffer_pixel_scale": 3,
       "input_type": "EVDEV_KEYBOARD",
       "sound_system": "BLINKA_AUDIO",
       "button_cols": 4, "button_rows": 2,
       "volume": 80, "playback_speed": 100, "codec_sample_rate": 22050,
       "start_menu": "base_moana.menu",
   },
   ```
   `platform_detect.py` fills `hdmi_width/height/framebuffer_pixel_scale/
   reduce_motion` from the board (Pi 4/400/Zero 2 W → 1280×720 ×3); explicit keys
   win. `make_display()` already calls `resolve_profile()`, so no extra wiring.

## Known gaps / notes

- **Playback speed** uses `sox tempo` (pitch-preserving) into a temp WAV; if
  `sox` isn't installed, clips play at normal speed with a warning rather than
  failing.
- **`rotaryio`** isn't available under Blinka — not needed for the keyboard demo,
  but a future encoder variant would need a GPIO-edge approach.
- **Boot time** is Linux-class (~20–30 s). For a kiosk, autostart `code.py` via a
  systemd unit and consider a read-only rootfs to survive power-cuts.
