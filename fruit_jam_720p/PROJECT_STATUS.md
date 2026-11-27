# Fruit Jam 720p project — status snapshot

Last updated: **2026-05-10**

## What this project is

A CircuitPython firmware fork that adds native 1280×720 60 Hz HDMI
output to the Adafruit Fruit Jam, plus a 720p-customised version of
the multilingual AAC demo that runs on it. Built so the Fruit Jam can
feed clean 720p video into HDMI capture cards / mixers for streaming,
documentation, and presentations.

## Where everything lives

| Asset | Location |
|---|---|
| **Firmware fork** | `~/claude/coder/circuitpython_fork/circuitpython/` |
| Topic branch | `fruit-jam-hstx-720p` |
| Pushed to GitHub | <https://github.com/mkadie/circuitpython/tree/fruit-jam-hstx-720p> |
| Releases | v0.1, v0.2 at <https://github.com/mkadie/circuitpython/releases> |
| Build output | `~/claude/coder/circuitpython_fork/circuitpython/ports/raspberrypi/build-adafruit_fruit_jam/firmware.uf2` |
| Patch (single C file) | `ports/raspberrypi/common-hal/picodvi/Framebuffer_RP2350.c` |
| Firmware README | `FRUIT_JAM_HSTX_720P.md` at fork root |
| Smoke tests | `ports/raspberrypi/boards/adafruit_fruit_jam/examples_720p/` |
| **Demo files (this dir)** | `~/claude/coder/talker_v3/fruit_jam_720p/` |
| Original (stock) demo | `~/trex/T-Rex_talker_interactive/fruit_jam_dvi/` |

## Current state of the device

- Patched UF2 (`10.1.4-fj720p-v0.2`) flashed
- `/media/trex/CIRCUITPY/code.py` = the modified demo (matches `code.py` here)
- `/media/trex/CIRCUITPY/lib/adafruit_fruitjam/peripherals.py` = vendored copy (matches `lib/...` here)
- Demo runs at 1280×720 pillarbox, headphones, BUTTON1-3 input
- USB keyboard does NOT enumerate (documented limitation)

## What works

- ✅ Native 1280×720 HSTX at 372 MHz (CEA-861 VIC 4)
- ✅ Color depths: 1/2/4 bpp at native 1280×720, 8/16/32 bpp at pixel-doubled 640×360, 8 bpp at pixel-tripled 320×240 pillarbox
- ✅ TLV320 audio in BCLK fallback mode (recognizable speech)
- ✅ NeoPixel, I²C peripherals, native USB CDC, board buttons
- ✅ Multilingual demo end-to-end at 720p

## What does not work in 720p mode (root cause documented)

- ❌ USB host devices (keyboards, mice, hubs)
- ❌ Headset auto-detect on the 3.5 mm jack
- ⚠️ Audio is BCLK-mode (degraded vs stock CP at clk_sys=150)

The firmware README has the full clock-topology analysis.

## Open work / nice-to-haves

| Item | Notes |
|---|---|
| **Capture-card test** | Verify the original goal: feed the 720p signal into your video mixer / capture card and confirm clean ingestion. Has not been done yet. |
| `request_display_config(1280, 720)` upstream PR | Would update `adafruit_fruitjam.peripherals` so callers don't need to vendor the helper. |
| `release_displays()` PLL restore | Currently a no-op; once 720p activates, clk_sys stays at 124 MHz until reset. Would be useful for code that wants to switch back to 480p mid-run. |
| Investigate other monitors | The user's monitor refused 375 MHz HSTX (1% off). Would be useful to know which monitors accept off-spec timings if ever needed. |
| Reduce CP boot footprint | The patched UF2 is 1.7 MB; nothing to do here, just an observation. |

## How to restart this project

If you're picking this up after a break:

1. **Read the firmware README first**: `circuitpython_fork/circuitpython/FRUIT_JAM_HSTX_720P.md`. It's the canonical reference for the clock setup and limitations.
2. **Re-flash the latest patched UF2** from the GitHub release (or rebuild from source — see the firmware README's build instructions).
3. **Re-deploy the demo files** from this directory:
   ```bash
   cp ~/claude/coder/talker_v3/fruit_jam_720p/code.py /media/trex/CIRCUITPY/
   cp ~/claude/coder/talker_v3/fruit_jam_720p/boot.py /media/trex/CIRCUITPY/
   cp ~/claude/coder/talker_v3/fruit_jam_720p/lib/adafruit_fruitjam/peripherals.py /media/trex/CIRCUITPY/lib/adafruit_fruitjam/
   sync
   ```
4. **Hard reset** (RST button) and the demo runs.
5. **For source builds**: install the build prereqs once with
   ```bash
   cd ~/claude/coder/circuitpython_fork/circuitpython
   python -m venv .venv && . .venv/bin/activate
   pip install -r requirements-dev.txt
   ```
   then build with
   ```bash
   cd ports/raspberrypi
   CP_VERSION=10.1.4-fj720p-v0.2 make BOARD=adafruit_fruit_jam -j$(nproc)
   ```
   Note: needs `CP_VERSION` override because git tags here aren't the
   standard `10.x.y` format.

## Tools / commands cheat sheet

| Need | Command |
|---|---|
| See serial output | `python3 -c "import serial,time; s=serial.Serial('/dev/fruit_jam1',115200); ..."` (full incantation in any of the smoke-test scripts) |
| Soft reload code.py | Send `Ctrl-D` (`\x04`) to the serial port |
| Stop a running script | Send `Ctrl-C` (`\x03`) |
| Hard reset (re-runs boot.py) | Press the RST button on the Fruit Jam |
| Enter BOOTSEL | Hold BOOT, tap RST, release BOOT — drive appears as `/media/trex/RP2350` |
| Restore stock CP | Drag `~/Downloads/adafruit-circuitpython-adafruit_fruit_jam-en_US-10.1.4.uf2` onto the BOOTSEL drive |

## Credits

- **T-Rex / Michael Kadie** — concept, hardware bring-up, debugging, decoupled-clock approach
- **Claude (Anthropic)** — implementation co-author
