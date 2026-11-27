# Battery-Powered Amplifier Design Notes — Fruit Jam + Daughter Board

## The Problem

The Fruit Jam's TLV320DAC3100 drives audio through the onboard speaker path, but for the selective mutism use case we need louder amplified output — especially on battery. Right now:

- **USB powered**: 5V available from USB VBUS, amplified output works
- **Battery powered**: Only LiPo voltage (3.7–4.2V) and regulated 3.3V available. No 5V rail for an external amplifier.

We need the amplifier to work in BOTH modes so the selective mutism board can deliver loud, clear audio whether plugged in or portable.

## Current Fruit Jam Audio Path

```
RP2350B → I2S → TLV320DAC3100 → Internal speaker amp → Speaker
                                  (powered from board rails)
```

The TLV320 has its own internal speaker amp with configurable gain (currently 24 dB in config). The question is whether this internal amp path is loud enough for the selective mutism use case, or whether an external amp is needed on the daughter board.

If an external amplifier (e.g., PAM8302, MAX98357A, or similar Class-D amp) is on the daughter board, it typically needs 2.5–5.5V supply. On battery without a boost, it gets 3.7V which may work at reduced volume. At 5V it runs at full power.

## Proposed Solution: Boost Converter + GPIO Control

### Hardware

Add a small boost converter on the daughter board:

- **Boost IC**: TPS61023 (TI, up to 5V/500mA from single cell), or MT3608 (cheap modules available), or PAM2401
- **Input**: LiPo battery voltage (3.7–4.2V)
- **Output**: 5V rail for amplifier
- **Enable pin**: Connected to a free GPIO on the Fruit Jam

The boost converter would ONLY run when audio is playing (or when the device is active), saving significant battery life.

### Alternative: Run Amp at Battery Voltage

Some Class-D amps (PAM8302, MAX98357A) work down to 2.5V. Running them directly from the LiPo (3.7–4.2V) avoids needing a boost converter entirely. The tradeoff is ~3 dB less maximum output compared to 5V operation. Whether this is loud enough depends on the speaker and enclosure — worth testing before adding boost converter complexity.

## Pin Availability on Fruit Jam (FRUITJAM_V2)

Currently used pins:
- A1: lcd_reset
- A2: lcd_dc
- A3: lcd_cs
- A4: full_power_pin (gates 3V3_SWITCHED)
- D8: encoder_pin_a
- D9: encoder_pin_b
- D10: encoder_button
- SCK/MOSI/MISO: SPI display
- SCL/SDA: I2C (DAC/Peripherals)
- PERIPH_RESET: DAC reset

Potentially free pins (from the commented-out button list and board pinout):
- **A5** — candidate for amp_power_pin or usb_detect_pin
- **D6** — candidate
- **D7** — candidate

Any of these could serve as the boost converter enable or USB sense pin.

## Software Changes Needed

### Option A: `amp_power_pin` (boost converter enable)

Add to hardware_config.py for FRUITJAM_V2:

```python
# External amplifier power (boost converter enable)
"amp_power_pin": "A5",          # GPIO that enables the 5V boost
"amp_power_active_high": True,  # HIGH = boost on
```

Software would enable the boost:
- On boot (if battery mode detected)
- Before audio playback
- Disable during sleep to save power

### Option B: `usb_detect_pin` (sense VBUS presence)

The code ALREADY detects USB via `supervisor.runtime.usb_connected` in sleep_manager.py (lines 82, 125). This might be sufficient — no extra pin needed for detection.

However, if we need a hardware-level USB sense (for cases where supervisor isn't reliable, or to drive logic on the daughter board itself), a voltage divider from VBUS to a GPIO/ADC pin would work:

```
VBUS (5V) → 10kΩ → GPIO → 10kΩ → GND
                    (reads ~2.5V when USB present, 0V on battery)
```

### Option C: Both — the most flexible approach

```python
# Fruit Jam daughter board power management
"amp_power_pin": "A5",           # Boost converter enable
"amp_power_active_high": True,
"usb_detect_pin": "D6",          # Hardware USB sense (optional)
```

Logic:
1. On boot, check `supervisor.runtime.usb_connected` (or read usb_detect_pin)
2. If USB: amp gets 5V from VBUS directly, no boost needed
3. If battery: enable boost converter via amp_power_pin to supply 5V
4. On sleep: disable boost to save power
5. On wake: re-enable boost

## Changes to Existing Code

### hardware_config.py
Add `amp_power_pin` and `amp_power_active_high` to FRUITJAM_V2 variant.

### machine.py
Initialize the amp power pin during boot (similar to `_init_full_power`). Enable boost when on battery. Could be a new `_init_amp_power()` method.

### audio_player.py
If amp_power_pin is configured, ensure boost is enabled before playback. Currently the Fruit Jam DAC path (`_init_fruitjam_dac`) doesn't touch any amp pins — would need to add boost enable/disable around play.

### sleep_manager.py
Disable boost converter during sleep (alongside existing FULL_POWER and amp_en logic). Re-enable on wake.

### config.txt (user-configurable)
Could add `amp_power_enabled = true/false` for users who don't have the boost mod.

## Operating Modes Summary

| Mode | USB Power | Battery + Boost | Battery Only |
|------|-----------|----------------|--------------|
| Amp voltage | 5V from VBUS | 5V from boost | 3.7V direct |
| Max volume | Full | Full | Reduced (~3dB less) |
| Extra hardware | None | Boost converter | None |
| GPIO needed | None | 1 (boost enable) | None |
| Battery life impact | N/A | Moderate (boost Iq) | Best |

## Recommendations

1. **Test the TLV320's internal amp at battery voltage first.** If the speaker gain (currently 24 dB) is enough for the selective mutism use case at 3.7V, no boost converter needed — simplest solution.

2. **If external amp is needed**, try running it at LiPo voltage (3.7V) before adding a boost. Many Class-D amps sound fine at 3.7V.

3. **If 5V is truly required**, add a boost converter with GPIO enable on A5. The software changes are straightforward — follows the same pattern as the existing FULL_POWER and amp_en pin management.

4. **Use `supervisor.runtime.usb_connected`** for USB detection rather than adding a hardware sense pin — it's already proven in the codebase and doesn't cost a GPIO.

## Action Items

- [ ] Measure TLV320 speaker output SPL at 3.7V vs 5V with target speaker
- [ ] If external amp: test PAM8302 / MAX98357A at 3.7V input
- [ ] Select boost converter IC (TPS61023 or equivalent)
- [ ] Assign GPIO pin (A5?) on daughter board
- [ ] Add amp_power_pin to hardware_config.py
- [ ] Update machine.py with _init_amp_power()
- [ ] Update sleep_manager.py to disable boost on sleep
- [ ] Test battery life impact with boost converter
