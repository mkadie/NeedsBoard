"""Board detection + render-profile selection for the Blinka (Pi) target.

Keeps the app hardware-transparent: the app always renders at the LOGICAL
resolution (320x240); this module picks the PHYSICAL HDMI mode / pixel-scale /
motion budget for the board it's running on. Explicit keys in hardware_config.py
always win over the auto-detected profile (auto-detect + override).

Detection signal is the board MODEL (`/proc/device-tree/model`), not RAM — every
Pi Zero is 512 MB, so RAM can't tell a quad-core Zero 2 W from a single-core
ARMv6 Zero. RAM (`/proc/meminfo`) is only used as a low-end safety guard.

Supported now: Pi 4 / Pi 400 / Pi Zero 2 W (all ARMv8, one 64-bit image), plus
Pi 3 / Pi 5 for free. The original ARMv6 Zero entry exists for completeness but
needs a separate 32-bit image — see ZERO_NOTES.md.
"""

import os

MODEL_PATH = "/proc/device-tree/model"
MEMINFO_PATH = "/proc/meminfo"

# Per-board-class render profile. Logical size stays 320x240 in the config;
# these are the PHYSICAL output mode + integer scale + motion budget.
PROFILES = {
    #            hdmi_w  hdmi_h  scale  reduce_motion
    "pi5":      {"hdmi_width": 1280, "hdmi_height": 720, "framebuffer_pixel_scale": 3, "reduce_motion": False},
    "pi4":      {"hdmi_width": 1280, "hdmi_height": 720, "framebuffer_pixel_scale": 3, "reduce_motion": False},
    "pi3":      {"hdmi_width": 1280, "hdmi_height": 720, "framebuffer_pixel_scale": 3, "reduce_motion": False},
    "zero2w":   {"hdmi_width": 1280, "hdmi_height": 720, "framebuffer_pixel_scale": 3, "reduce_motion": False},
    "zero_armv6": {"hdmi_width": 640, "hdmi_height": 480, "framebuffer_pixel_scale": 2, "reduce_motion": True},
    "default":  {"hdmi_width": 1280, "hdmi_height": 720, "framebuffer_pixel_scale": 3, "reduce_motion": False},
}

# Physical keys this module is allowed to fill from a profile.
_PROFILE_KEYS = ("hdmi_width", "hdmi_height", "framebuffer_pixel_scale", "reduce_motion")


def board_model():
    """Return the device-tree model string, or '' off-Pi (e.g. a dev laptop)."""
    try:
        with open(MODEL_PATH, "rb") as f:
            # device-tree strings are NUL-terminated
            return f.read().decode("ascii", "ignore").rstrip("\x00").strip()
    except OSError:
        return ""


def total_ram_mb():
    """Total RAM in MB, or None if unreadable."""
    try:
        with open(MEMINFO_PATH) as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    return int(line.split()[1]) // 1024
    except OSError:
        pass
    return None


def board_class(model=None):
    """Map a model string to a profile key. Order matters (Zero 2 before Zero)."""
    m = (model if model is not None else board_model()).lower()
    if "zero 2" in m:
        return "zero2w"
    if "zero" in m:
        return "zero_armv6"
    if "400" in m:
        return "pi4"
    if "pi 5" in m:
        return "pi5"
    if "pi 4" in m:
        return "pi4"
    if "pi 3" in m:
        return "pi3"
    return "default"


def detect_profile():
    """Return the render profile for this board, plus board metadata."""
    model = board_model()
    cls = board_class(model)
    profile = dict(PROFILES[cls])

    # Low-end safety guard: if RAM is tiny but we somehow picked a big profile,
    # drop to the conservative low-power profile.
    ram = total_ram_mb()
    if ram is not None and ram < 700 and profile["framebuffer_pixel_scale"] > 2:
        profile = dict(PROFILES["zero_armv6"])

    profile["_board"] = model or "unknown"
    profile["_board_class"] = cls
    profile["_ram_mb"] = ram
    return profile


def resolve_profile(config):
    """Return a copy of `config` with physical render keys filled in.

    If `auto_profile` is set, fill any UNSET physical key from the detected
    profile — explicit config keys always win. If `auto_profile` is off, the
    config is returned unchanged (you set hdmi_width/height/scale yourself).
    """
    cfg = dict(config)
    if not cfg.get("auto_profile", False):
        return cfg
    profile = detect_profile()
    for key in _PROFILE_KEYS:
        cfg.setdefault(key, profile[key])
    cfg.setdefault("_board", profile["_board"])
    cfg.setdefault("_board_class", profile["_board_class"])
    return cfg


if __name__ == "__main__":
    # Handy on the Pi: `python3 platform_detect.py` prints what it sees.
    p = detect_profile()
    print("model:       %s" % p["_board"])
    print("class:       %s" % p["_board_class"])
    print("ram (MB):    %s" % p["_ram_mb"])
    print("hdmi:        %dx%d" % (p["hdmi_width"], p["hdmi_height"]))
    print("pixel_scale: %d" % p["framebuffer_pixel_scale"])
    print("reduce_motion: %s" % p["reduce_motion"])
