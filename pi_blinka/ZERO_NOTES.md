# Notes: supporting the original ARMv6 Pi Zero / Zero W

**Status: not supported in the current build. Documented here in case a real
need appears.** Today's image targets ARMv8 boards (Pi 4 / Pi 400 / Pi Zero 2 W)
on a single 64-bit Raspberry Pi OS Lite image.

## Why it's excluded

The original Pi Zero / Zero W use the **BCM2835, a single-core ARM11 (ARMv6)**:

- **Different architecture / image.** The 64-bit (and even the standard 32-bit
  armhf) Raspberry Pi OS will not run — it needs the special **ARMv6 32-bit**
  build. So it cannot share the one image we ship for the ARMv8 boards.
- **Performance.** One slow ARM11 core software-blitting a 960×720 PyGame surface
  every frame is likely to feel sluggish; "simple motion" animations may stutter.
- Same physical caveats as the Zero 2 W: one micro-USB OTG port (two keyboards
  need a powered OTG hub), no analog audio jack (HDMI or USB audio only).

The **Pi Zero 2 W** (quad Cortex-A53, ARMv8) has none of the arch problem and is
the supported low-cost option.

## What it would take to add it later

1. **Separate 32-bit ARMv6 image** — flash Raspberry Pi OS Lite (legacy/armv6),
   run a variant of `setup_pi.sh` (the apt/pip/venv steps are the same; verify
   the Blinka + pygame packages install on armv6).
2. **Auto-profile already handles it.** `platform_detect.py` maps the
   `"zero_armv6"` board class to a low profile: **640×480 ×2** (640×480 raster)
   and `reduce_motion = True`. No code change needed — the detection + profile
   table already include it.
3. **Gate animations on `reduce_motion`.** When the app's animation code lands,
   have it check the resolved `reduce_motion` flag and drop to static
   sprite swaps on this class.
4. **Bench the frame rate.** If 640×480 ×2 still stutters, drop the logical
   render rate (slower main-loop refresh) or author a lighter menu for this tier.

## Quick reference

| Board | Arch | Image | Default profile |
|---|---|---|---|
| Pi 4 / Pi 400 | ARMv8 | 64-bit (shared) | 1280×720 ×3 |
| Pi Zero 2 W | ARMv8 | 64-bit (shared) | 1280×720 ×3 (640×480 ×2 fallback) |
| Pi Zero / Zero W | **ARMv6** | **separate 32-bit** | 640×480 ×2, reduce_motion |
