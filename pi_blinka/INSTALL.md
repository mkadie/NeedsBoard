# Building the T-Rex Talker microSD (Raspberry Pi, Blinka)

One **64-bit Raspberry Pi OS Lite** image runs on **Pi 4, Pi 400, and Pi Zero 2 W**.
Develop on the Pi 400, demo on the Pi 4 (or a Zero 2 W). The app renders at logical
**320×240**; `platform_detect.py` picks the physical HDMI mode per board
(Pi 4/400/Zero 2 W → 1280×720 ×3 → 960×720 pillarbox).

> **OS version:** current Raspberry Pi OS images are Debian 13 **Trixie**
> (Bookworm's successor). On Trixie, `custom.toml`/`userconf.txt` headless
> config is **silently ignored** on a plain `dd` write — use the `firstrun.sh`
> method in §1B. NetworkManager, `cmdline.txt video=`, and `raspi-config
> nonint` carry over; watch for Trixie differences in the audio stack when you
> run `setup_pi.sh`.

> Original ARMv6 Pi Zero / Zero W are **not** covered by this image — see
> [`ZERO_NOTES.md`](ZERO_NOTES.md).

## 1. Flash the card — pick A or B

### 1A. Raspberry Pi Imager (GUI)

1. Choose **Raspberry Pi OS Lite (64-bit)**.
2. In the Imager's ⚙️ / "Edit settings" set hostname, username `trex`, SSH
   (key-based), Wi-Fi SSID/password + country, locale/timezone.
3. Write, then boot the Pi with the **HDMI monitor connected before power-on**.

### 1B. Headless `dd` + `firstrun.sh` (no Imager — reproducible)

This is how the reference card was built on a Linux box.

> **Why firstrun.sh:** on the Trixie (Debian 13) images, `custom.toml` and
> `userconf.txt` are **silently ignored** on a plain `dd` write (the Pi drops
> into the interactive setup wizard with no user and no SSH). A `firstrun.sh`
> invoked from the kernel command line runs as root on first boot and cannot
> be skipped. Use a name-brand card — a no-name card failed to boot reliably.

```bash
# 1) IDENTIFY THE CARD — do not guess. Confirm it's the removable USB/SD device,
#    NOT your system disk (check `findmnt -no SOURCE /`).
lsblk -o NAME,SIZE,RM,TRAN,TYPE,MOUNTPOINT,LABEL,MODEL
DEV=/dev/sdX                      # <-- set to the confirmed card device

# 2) Download RPi OS Lite 64-bit + verify checksum
cd ~
curl -fL -o raspios.img.xz https://downloads.raspberrypi.com/raspios_lite_arm64_latest
URL=$(curl -sIL -o /dev/null -w '%{url_effective}' https://downloads.raspberrypi.com/raspios_lite_arm64_latest)
curl -fsL "${URL}.sha256"         # compare against: sha256sum raspios.img.xz

# 3) SSH key (key-only login)
[ -f ~/.ssh/id_ed25519 ] || ssh-keygen -t ed25519 -N "" -f ~/.ssh/id_ed25519 -C "trex@trex-talker"

# 4) Write the image (DESTROYS everything on $DEV)
for mp in $(mount | awk -v d="$DEV" '$1 ~ d {print $3}'); do sudo umount "$mp" || sudo umount -l "$mp"; done
xzcat raspios.img.xz | sudo dd of="$DEV" bs=4M conv=fsync iflag=fullblock status=progress
sync

# 5) RE-READ the partition table (else udisks pins the stale table) and mount bootfs
for mp in $(mount | awk -v d="$DEV" '$1 ~ d {print $3}'); do sudo umount "$mp" 2>/dev/null || true; done
sudo blockdev --rereadpt "$DEV"; sudo udevadm settle; sleep 2
lsblk -f "$DEV"                   # expect ${DEV}1 = vfat bootfs, ${DEV}2 = ext4 rootfs
MP=$(lsblk -no MOUNTPOINT "${DEV}1" | head -1)
[ -z "$MP" ] && { sudo mkdir -p /mnt/b; sudo mount "${DEV}1" /mnt/b; MP=/mnt/b; }

# 6) firstrun.sh — creates the user, enables SSH, masks the setup wizard.
PWHASH=$(openssl passwd -5 'CHANGEME')             # sudo password for trex
PUBKEY=$(cat ~/.ssh/id_ed25519.pub)
sudo tee "$MP/firstrun.sh" >/dev/null <<EOF
#!/bin/bash
set +e
useradd -m -s /bin/bash trex
usermod -aG sudo,adm,video,render,input,audio,gpio,i2c,spi,plugdev trex
echo 'trex:$PWHASH' | chpasswd -e
echo 'trex ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/010_trex-nopasswd
install -d -m 700 -o trex -g trex /home/trex/.ssh
echo '$PUBKEY' > /home/trex/.ssh/authorized_keys
chown trex:trex /home/trex/.ssh/authorized_keys; chmod 600 /home/trex/.ssh/authorized_keys
hostnamectl set-hostname trex-talker 2>/dev/null || echo trex-talker > /etc/hostname
systemctl enable ssh
# kill the interactive first-boot wizard; keep a console login on tty1
systemctl mask userconfig 2>/dev/null
systemctl enable getty@tty1
# self-destruct + strip the cmdline hook
sed -i 's| systemd.run[^ ]*||g; s| systemd.unit=kernel-command-line.target||g' /boot/firmware/cmdline.txt
rm -f /boot/firmware/firstrun.sh
exit 0
EOF
sudo chmod +x "$MP/firstrun.sh"

# 7) cmdline.txt: run firstrun.sh on first boot; unblock Wi-Fi (regdom);
#    force the HDMI mode (the e suffix force-enables when hotplug-detect lies).
#    NOTE: check which port your monitor is on — HDMI-A-1 is the port next to
#    the power jack; this reference setup needed HDMI-A-2.
sudo sed -i '1 s|$| systemd.run=/boot/firmware/firstrun.sh systemd.run_success_action=reboot systemd.unit=kernel-command-line.target cfg80211.ieee80211_regdom=US video=HDMI-A-2:1280x720M@60e|' "$MP/cmdline.txt"

# 8) Flush + power off
sync; sudo umount "$MP"; sudo udisksctl power-off -b "$DEV"
```

Then boot the Pi. First boot runs `firstrun.sh` as root and reboots; after the
second boot, `ssh trex@trex-talker.local` (or by IP).

> **Network tip:** some ISP gateways (e.g. T-Mobile) isolate Wi-Fi clients, so
> the Pi may be unreachable from your laptop over the house network. A direct
> ethernet cable laptop↔Pi works: make a NetworkManager connection on the
> laptop port with `ipv4.method=shared` — the laptop serves DHCP + NAT
> (Pi appears around 10.42.0.x and still has internet through the laptop).

## 2. Provision

SSH in, then:

```bash
git clone https://github.com/mkadie/NeedsBoard.git ~/trex-talker
cd ~/trex-talker/pi_blinka
./setup_pi.sh          # sudo's for the system steps
sudo reboot            # applies 720p mode + group membership
```

`setup_pi.sh` installs the Blinka stack, pins 720p in `/boot/firmware/cmdline.txt`,
adds you to `input/video/render/audio/gpio/i2c/spi`, builds the venv, converts
the menu artwork to Blinka-safe 24-bit BMPs (`prepare_assets.py` — Blinka's
`OnDiskBitmap` garbles 32-bit BMPs), writes `/etc/asound.conf`, and installs
the (disabled) kiosk service.

## 3. Dev mode vs Demo mode — the single toggle

The `trex-talker.service` unit is your switch:

```bash
# DEV mode (default after setup): service disabled, you run by hand —
cd ~/trex-talker/pi_blinka
SDL_VIDEODRIVER=kmsdrm ../.venv/bin/python code.py

# DEMO mode (kiosk autostart on tty1 at boot):
sudo systemctl disable getty@tty1        # let the app own tty1 / DRM master
sudo systemctl enable --now trex-talker

# back to DEV:
sudo systemctl disable --now trex-talker
sudo systemctl enable getty@tty1
```

Check what the board auto-detected:

```bash
~/trex-talker/.venv/bin/python ~/trex-talker/pi_blinka/platform_detect.py
```

### Remote / headless testing helpers

- **Virtual keyboard** (`pi_blinka/vkbd.py`): a uinput keyboard driven by
  `echo KEY_RIGHT > /tmp/keys.fifo` over SSH — exercises the merged-keyboard
  path without touching the hardware. Start it BEFORE the app (the app
  enumerates keyboards at startup).
- **Frame dumps** (no HDMI capture needed): `touch /tmp/dumpreq` saves the
  rendered logical frame to `/tmp/frame.png`; `touch /tmp/outreq` saves a GPU
  readback of the exact composed HDMI frame of each output (scale + pillarbox
  included) to `/tmp/frame_out<N>.png`. Both hooks live in `display_backend.py`.

### Second-monitor mirror

With `"mirror_display": True` (the PI_BLINKA default), the app presents the
same frame on a second HDMI monitor when one is connected at startup, and
falls back to single-display automatically when absent (hot-plug after start
is not detected — restart the service). Each output gets its own integer
scale/pillarbox for its mode. Bonus on rigs where the primary monitor has no
EDID: a second monitor that advertises audio can make HDMI sound work
(`aplay -l` card order maps HDMI-A-1 → `vc4hdmi0`, HDMI-A-2 → `vc4hdmi1`).

**If one monitor shows frozen console text while the other shows the app**,
that output's buffer flips are not reaching scan-out. Check from a shell —
each active CRTC's `fb=` ID must KEEP CHANGING while the app runs:

```bash
for i in 1 2 3; do sudo cat /sys/kernel/debug/dri/*/state \
  | grep -A1 "crtc=pixelvalve" | grep "fb="; sleep 0.4; done
```

A frozen `fb=` means a hidden/broken SDL window on that display. Known cause
(fixed in `display_backend.py`): any second `pygame.display.set_mode()` call —
e.g. PyGameDisplay's internal one — leaves the primary window unable to flip
once the mirror window exists. The backend overrides `_initialize()` so
`set_mode()` runs exactly once, and re-shows all windows if SDL ever emits
WINDOWHIDDEN/WINDOWMINIMIZED.

## 4. Snapshot a golden image (once it's dialed in)

For the demo, clone the proven card so a dead SD at the booth is a 5-minute
re-flash:

- **Off-Pi (card in a laptop reader):** `sudo dd if=/dev/sdX of=trex-talker.img bs=4M status=progress`
  then shrink with [`pishrink`](https://github.com/Drewsif/PiShrink).
- **On the Pi (to a USB stick):** `rpi-clone` or the SD Card Copier.

Re-flash with Raspberry Pi Imager (choose "Use custom").

## Troubleshooting

| Symptom | Fix |
|---|---|
| Black screen under the service / `kmsdrm` can't init | HDMI may be DRM index 1 — uncomment `Environment=SDL_KMSDRM_DEVICE_INDEX=1` in the unit (`/etc/systemd/system/trex-talker.service`), `daemon-reload`, restart. Confirm `getty@tty1` is disabled. |
| Works by hand, fails as a service | KMSDRM-from-systemd needs DRM master; ensure `getty@tty1` is disabled and `PAMName=login` is present. Fallback: console-autologin + launch from `~/.bash_profile` on tty1. |
| Rainbow splash then black, both connectors `disconnected` in `/sys/class/drm` | Hotplug detect isn't asserting — force the mode with the `e` suffix: `video=HDMI-A-2:1280x720M@60e` in `cmdline.txt`. Try `HDMI-A-1` vs `HDMI-A-2` (check which port the cable is in). |
| No HDMI 720p / wrong mode | Confirm `video=HDMI-A-2:1280x720M@60e` is on the single line in `/boot/firmware/cmdline.txt` (use the connector your monitor is on). KMS ignores old `config.txt` `hdmi_mode`. |
| Menu images render as colorful garble | Blinka `OnDiskBitmap` mis-decodes **32-bit** BMPs. Re-save as 24-bit RGB: `pi_blinka/prepare_assets.py lcd_images` (setup_pi.sh does this). |
| Screen frozen / keys lag seconds | You're rendering the displayio tree at PHYSICAL size and/or full-area every frame — Python-side rendering costs ~9 s/frame at 1280×720 vs ~0.2 s per highlight move at logical 320×240 with damage tracking. `display_backend.py` already renders logical-size + GPU-scales; don't "simplify" that away. |
| Garbled output via `pygame.display.flip()` | Known SDL2 KMSDRM software-present bug. `display_backend.py` presents through the GPU renderer (`pygame._sdl2.video`) instead — and `Texture.update()` garbles too; only `Texture.from_surface()` is clean. |
| No / one-sided audio | `aplay -l` to see card names; the fan-out `/etc/asound.conf` assumes `Headphones` + `vc4hdmiN`. If HDMI rejects 22.05 kHz, the `plughw:` wrapper resamples — verify with `speaker-test -D default -c2`. |
| "Unknown error 524" opening ANY vc4hdmi device | The vc4 driver refuses HDMI audio on a connector with **no audio-capable EDID** — e.g. a `video=...e` forced mode when hotplug-detect is broken (`/sys/class/drm/.../edid` is 0 bytes). The app walks default → vc4hdmi1 → vc4hdmi0 and then disables sound gracefully. On a monitor that asserts HPD and advertises audio this resolves itself. |
| Keyboard not read | Confirm you're in the `input` group (`groups`); re-login after `setup_pi.sh`. |
| Pi 400 has no analog out | Expected — Pi 400 has no 3.5 mm jack. Audio is HDMI or a USB dongle there; the dual fan-out only applies on the Pi 4. |

## What runs at boot

`trex-talker.service` launches the **full app** via `pi_blinka/run_app.py`
(the `PI_BLINKA` variant — HDMI display + evdev keyboard wired into `machine.py`).

To run instead the standalone **HDMI+keyboard smoke test** (no menu system), point
`ExecStart` at `pi_blinka/code.py` with `WorkingDirectory=__DIR__/pi_blinka`, or
just run it by hand:

```bash
cd ~/trex-talker/pi_blinka
SDL_VIDEODRIVER=kmsdrm ../.venv/bin/python code.py     # POC: grid + sound, no menus
# full app:
SDL_VIDEODRIVER=kmsdrm ../.venv/bin/python run_app.py  # PI_BLINKA variant
```

> Audio is wired (BlinkaAudioPlayer) so the app boots, but HDMI + keyboard are the
> focus of this integration; audio/animation polish is the next step.
