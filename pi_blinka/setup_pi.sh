#!/usr/bin/env bash
# Provision a fresh Raspberry Pi OS Lite (64-bit, Bookworm) install into a
# T-Rex Talker Blinka box. Idempotent-ish: safe to re-run.
#
# Targets one 64-bit image across Pi 4 / Pi 400 / Pi Zero 2 W. The app renders
# at logical 320x240; platform_detect.py picks the physical HDMI mode per board.
#
# Usage (from a fresh Lite install, as the 'trex' user):
#   curl/clone this repo, then:
#     cd ~/trex-talker/pi_blinka && ./setup_pi.sh
#   It will sudo for the system steps.
#
# Override defaults via env:
#   INSTALL_DIR=/home/trex/trex-talker TARGET_USER=trex ./setup_pi.sh
set -euo pipefail

# ---- config ---------------------------------------------------------------
TARGET_USER="${TARGET_USER:-${SUDO_USER:-$(id -un)}}"
INSTALL_DIR="${INSTALL_DIR:-/home/${TARGET_USER}/trex-talker}"
REPO_URL="${REPO_URL:-https://github.com/mkadie/NeedsBoard.git}"
HDMI_MODE_TOKEN="video=HDMI-A-1:1280x720M@60"
CMDLINE="/boot/firmware/cmdline.txt"
SERVICE_NAME="trex-talker.service"

say() { printf '\n\033[1;36m== %s\033[0m\n' "$*"; }

# ---- 0. sanity ------------------------------------------------------------
say "Provisioning for user '${TARGET_USER}' into '${INSTALL_DIR}'"
if ! command -v apt-get >/dev/null; then
    echo "This script is for Raspberry Pi OS / Debian (apt not found)." >&2
    exit 1
fi

# ---- 1. system packages ---------------------------------------------------
say "Installing apt packages"
sudo apt-get update
sudo apt-get install -y \
    git python3-venv python3-pip \
    python3-pygame libegl-dev libsdl2-2.0-0 \
    python3-libgpiod \
    sox libsox-fmt-mp3 alsa-utils

# ---- 2. interfaces + console boot ----------------------------------------
say "Enabling I2C/SPI and console autologin"
sudo raspi-config nonint do_i2c 0 || true
sudo raspi-config nonint do_spi 0 || true
# B2 = console autologin (kiosk-friendly; the systemd unit owns tty1 anyway)
sudo raspi-config nonint do_boot_behaviour B2 || true

# ---- 3. force 720p HDMI mode (Bookworm/KMS = cmdline.txt, not config.txt) --
say "Pinning HDMI to 1280x720@60 in ${CMDLINE}"
if [ -f "$CMDLINE" ] && ! grep -q "$HDMI_MODE_TOKEN" "$CMDLINE"; then
    # cmdline.txt is a single space-separated line — append the token in place.
    sudo sed -i "s|\$| ${HDMI_MODE_TOKEN}|" "$CMDLINE"
    echo "  added: ${HDMI_MODE_TOKEN}"
else
    echo "  already present (or cmdline.txt missing — skipped)"
fi

# ---- 4. group membership (evdev, DRM, audio, buses) -----------------------
say "Adding ${TARGET_USER} to input video render audio gpio i2c spi"
sudo usermod -aG input,video,render,audio,gpio,i2c,spi "$TARGET_USER"

# ---- 5. clone / update the repo ------------------------------------------
say "Fetching the app repo"
if [ -d "${INSTALL_DIR}/.git" ]; then
    sudo -u "$TARGET_USER" git -C "$INSTALL_DIR" pull --ff-only || true
else
    sudo -u "$TARGET_USER" git clone "$REPO_URL" "$INSTALL_DIR"
fi

# ---- 6. python venv + Blinka stack ---------------------------------------
say "Creating venv + installing Blinka stack"
# --system-site-packages so the venv sees apt's python3-pygame (built with the
# Pi's KMSDRM SDL2) and python3-libgpiod.
sudo -u "$TARGET_USER" python3 -m venv --system-site-packages "${INSTALL_DIR}/.venv"
sudo -u "$TARGET_USER" "${INSTALL_DIR}/.venv/bin/pip" install --upgrade pip
sudo -u "$TARGET_USER" "${INSTALL_DIR}/.venv/bin/pip" install \
    adafruit-blinka adafruit-blinka-displayio \
    blinka-displayio-pygamedisplay evdev numpy pillow \
    adafruit-circuitpython-display-text \
    adafruit-circuitpython-imageload \
    adafruit-circuitpython-ticks

# ---- 6b. menu artwork -> Blinka-safe BMPs ---------------------------------
# Blinka's OnDiskBitmap garbles 32-bit BMPs and displayio never scales, so
# re-save backgrounds/icons as 24-bit RGB sized to the grid (idempotent).
say "Converting menu artwork to Blinka-safe BMPs"
if [ -d "${INSTALL_DIR}/lcd_images" ]; then
    sudo -u "$TARGET_USER" "${INSTALL_DIR}/.venv/bin/python" \
        "${INSTALL_DIR}/pi_blinka/prepare_assets.py" "${INSTALL_DIR}/lcd_images"
fi

# ---- 6c. stage menu sounds -------------------------------------------------
# Menus reference /button_sounds/<file> directly; on the MCU those live on the
# SD card root. fs_base is our "SD", so lift the language subdirs up (no
# clobber — keeps any curated set).
say "Staging menu sound files"
for sub in "${INSTALL_DIR}"/button_sounds/*/; do
    [ -d "$sub" ] && sudo -u "$TARGET_USER" \
        cp -n "$sub"*.wav "$sub"*.mp3 "${INSTALL_DIR}/button_sounds/" 2>/dev/null || true
done

# ---- 7. audio: card-detect -> /etc/asound.conf ---------------------------
say "Configuring audio output"
HAS_ANALOG=no
grep -qi 'Headphones' <(aplay -l 2>/dev/null) && HAS_ANALOG=yes
HDMI_CARD="$(aplay -l 2>/dev/null | grep -oiE 'vc4hdmi[0-9]*' | head -1 || true)"

if [ "$HAS_ANALOG" = yes ] && [ -n "$HDMI_CARD" ]; then
    echo "  analog + ${HDMI_CARD} present -> mirror to BOTH (Pi 4)"
    sudo tee /etc/asound.conf >/dev/null <<EOF
# Mirror default playback to analog (Headphones) AND HDMI simultaneously.
# Generated by setup_pi.sh. plughw: lets each card resample independently.
pcm.!default { type plug; slave.pcm "both_cards" }
pcm.both_cards {
    type route
    slave.pcm "multi_cards"
    slave.channels 4
    ttable.0.0 1   # in L  -> analog L
    ttable.1.1 1   # in R  -> analog R
    ttable.0.2 1   # in L  -> hdmi L
    ttable.1.3 1   # in R  -> hdmi R
}
pcm.multi_cards {
    type multi
    slaves.a.pcm "plughw:Headphones"
    slaves.a.channels 2
    slaves.b.pcm "plughw:${HDMI_CARD}"
    slaves.b.channels 2
    bindings.0.slave a; bindings.0.channel 0
    bindings.1.slave a; bindings.1.channel 1
    bindings.2.slave b; bindings.2.channel 0
    bindings.3.slave b; bindings.3.channel 1
}
EOF
elif [ -n "$HDMI_CARD" ]; then
    echo "  no analog jack (Pi 400 / Zero) -> default to ${HDMI_CARD}"
    sudo tee /etc/asound.conf >/dev/null <<EOF
pcm.!default { type plug; slave.pcm "plughw:${HDMI_CARD}" }
EOF
else
    echo "  no HDMI/analog card detected — leaving ALSA default (plug in USB audio?)"
fi

# ---- 8. systemd kiosk unit (installed DISABLED = dev mode) -----------------
say "Installing ${SERVICE_NAME} (disabled by default = dev mode)"
sudo sed \
    -e "s|__USER__|${TARGET_USER}|g" \
    -e "s|__DIR__|${INSTALL_DIR}|g" \
    "${INSTALL_DIR}/pi_blinka/${SERVICE_NAME}" \
    | sudo tee "/etc/systemd/system/${SERVICE_NAME}" >/dev/null
sudo systemctl daemon-reload

# ---- done -----------------------------------------------------------------
say "Done"
cat <<EOF

Next:
  * Reboot to apply the 720p mode + group membership:   sudo reboot
  * DEV mode  (default): drop to shell, run by hand:
        cd ${INSTALL_DIR}/pi_blinka && SDL_VIDEODRIVER=kmsdrm ../.venv/bin/python code.py
  * DEMO mode (kiosk autostart):
        sudo systemctl disable getty@tty1     # let the app own tty1 / DRM
        sudo systemctl enable --now ${SERVICE_NAME}
  * Verify the detected render profile:
        ${INSTALL_DIR}/.venv/bin/python ${INSTALL_DIR}/pi_blinka/platform_detect.py

See INSTALL.md for the golden-image snapshot and troubleshooting.
EOF
