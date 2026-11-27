# Fruit Jam multilingual demo — 720p variant

Customised demo files for running the multilingual AAC demo on the Fruit Jam
at native **1280×720 60 Hz HDMI output** (instead of the stock 320×240 →
640×480 setup).

**Use case:** feeding the demo's video into a multi-stream HDMI mixer /
capture card (ATEM Mini, Magewell, Elgato HD60, OBS HDMI capture, etc.)
which typically expects ≥720p input.

## What's here

| File | What it is |
|---|---|
| `code.py` | The multilingual demo, modified for 720p + BCLK-mode audio + button-only input. |
| `boot.py` | USB host + power setup. Same as upstream — included for reproducibility. |
| `lib/adafruit_fruitjam/peripherals.py` | Vendored copy of the bundle library, patched to fall back to BCLK mode when MCLK can't hit exactly 15 MHz. |

## Prerequisites

1. **Patched CircuitPython firmware** providing the 1280×720 picodvi mode.
   Download `firmware.uf2` from the GitHub release:

   <https://github.com/mkadie/circuitpython/releases/tag/fruit-jam-hstx-720p-v0.2>

2. **Demo assets** (banners, BMP icons, sound files) from the upstream
   multilingual demo at
   `~/trex/T-Rex_talker_interactive/fruit_jam_dvi/`. The 720p variant
   reuses the same 320×240 assets — they're tripled to 960×720 by the
   firmware's pillarbox scaling.

## Install

```bash
# 1. Flash the patched UF2 (BOOTSEL → drag firmware.uf2 onto RP2350 drive)

# 2. Copy the upstream assets to CIRCUITPY
cp -r ~/trex/T-Rex_talker_interactive/fruit_jam_dvi/{lang,images,sounds,help.bmp} /media/trex/CIRCUITPY/

# 3. Drop in this 720p variant (overwrites code.py + peripherals.py)
cp -r ~/claude/coder/talker_v3/fruit_jam_720p/* /media/trex/CIRCUITPY/

sync
```

After a hard reset (RST button) the demo runs at 1280×720 with audio on
the headphone jack.

## Differences from the stock demo

### `code.py`

- **`Peripherals(audio_output="headphone")`** — defaults to headphone
  output instead of speaker. Stock CP auto-detects via the headset jack;
  in 720p mode the codec runs in BCLK fallback where headset detect is
  unreliable, so we hard-code the route.
- **Audio guards (`if p.dac is None: ...`)** — graceful no-op if the DAC
  fails to initialize (e.g. on stock CP without the patched firmware).
- **`if audio is None: print("(audio disabled)")`** in the play path.
- **`HP_POLL_SEC = 999999`** (effectively disabled) — the 0.5 s I2C poll
  starves the HSTX FIFO at clk_sys=124 MHz and causes monitor dropouts.
  Auto-route is moot in BCLK mode anyway.
- **No initial `set_route(_wanted_route_from(...))`** — keeps whatever
  was passed to `Peripherals(audio_output=...)`.

### `lib/adafruit_fruitjam/peripherals.py`

- **MCLK PWM frequency check + BCLK fallback** — if `pwmio.PWMOut` on
  `board.I2S_MCLK` can't hit exactly 15 MHz (it can't at clk_sys=124),
  deinit the PWM, drop MCLK, and pass `mclk_freq=0` to the TLV320 so the
  codec uses BCLK mode for its internal PLL. Audio quality is degraded
  (audible hiss, mostly at ≤22050 Hz) but speech is recognizable.
- **`try/except` around DAC init** — if the codec init fails entirely
  (bad I2C, missing chip, etc.), the rest of the system still comes up
  with `self._dac = None`.

### `boot.py`

Unchanged from upstream. Included for reproducibility.

## Limitations of the 720p mode

These come from the firmware patch, not the demo:

- **No USB host devices.** Keyboards / mice / hubs don't enumerate at
  clk_sys=124 MHz (PIO USB FS-RX timing has 23% fractional jitter).
  Use the on-board BUTTON1 / BUTTON2 / BUTTON3 only. The demo's grid
  maps buttons 1-3 to indices 1-3 (Water, Snack, Eat in Thai).
- **Audio quality.** BCLK fallback gives recognizable speech but with
  audible distortion on full-spectrum content.
- **Speaker output disabled in this variant.** Hard-coded to headphone.
  If you need speaker, edit the `Peripherals(audio_output=...)` line.

The full clock-topology analysis is in
[`FRUIT_JAM_HSTX_720P.md`](https://github.com/mkadie/circuitpython/blob/fruit-jam-hstx-720p/FRUIT_JAM_HSTX_720P.md#known-limitations)
on the firmware repo.

## Verified hardware

- Adafruit Fruit Jam (RP2350B, 8 MB QSPI PSRAM)
- HDMI display: tested on at least one display that accepts the 372 MHz
  HSTX clock cleanly
- Headphone jack: standard 3.5 mm TRRS

## Going back to stock

To revert: flash the stock CircuitPython 10.1.4 UF2 from
<https://circuitpython.org/board/adafruit_fruit_jam/> and remove the
vendored `peripherals.py` (the bundle's compiled `.mpy` will be loaded
again automatically).
