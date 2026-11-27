"""USB-keyboard input backend for Raspberry Pi 4 (Linux/evdev).

Drop-in replacement for the USB-HID-keyboard path of InputManager
(input_manager.py) on the Blinka target. Reads ALL attached USB keyboards as a
single merged event stream — the Open Sause demo's two HMI "keyboard" devices
send separate keystrokes and don't need to be told apart, so merging is both
correct and simpler than per-device handling.

Mirrors the InputManager surface the app uses:
    poll()              -> grid index (int) on activation, else None
    selected_index      -> current highlighted cell (arrow-key navigation)
    encoder_button_held -> always False (no encoder on this target)

Key map matches input_manager._handle_key():
    arrows  -> move selection      Enter/Space/KP-Enter -> activate selection
    1..9    -> activate cell 0..8   0 -> activate cell 9

Permissions: reading /dev/input/event* requires membership in the `input`
group (no sudo needed):  sudo usermod -aG input $USER  (then re-login).

Install:  pip3 install evdev
"""

import select

import evdev
from evdev import ecodes


# evdev keycode -> 0-based cell index for the number-row + keypad digits
# (KEY_1 -> 0 ... KEY_9 -> 8, and the keypad equivalents).
_NUMBER_KEYS = {}
for _row in (
    [ecodes.KEY_1, ecodes.KEY_2, ecodes.KEY_3, ecodes.KEY_4, ecodes.KEY_5,
     ecodes.KEY_6, ecodes.KEY_7, ecodes.KEY_8, ecodes.KEY_9],
    [ecodes.KEY_KP1, ecodes.KEY_KP2, ecodes.KEY_KP3, ecodes.KEY_KP4,
     ecodes.KEY_KP5, ecodes.KEY_KP6, ecodes.KEY_KP7, ecodes.KEY_KP8,
     ecodes.KEY_KP9]):
    for _i, _kc in enumerate(_row):
        _NUMBER_KEYS[_kc] = _i
_ZERO_KEYS = (ecodes.KEY_0, ecodes.KEY_KP0)          # -> cell 9
_ACTIVATE = (ecodes.KEY_ENTER, ecodes.KEY_KPENTER, ecodes.KEY_SPACE)


class EvdevKeyboardInput:
    """Merged-keyboard input over Linux evdev. InputManager-compatible poll()."""

    def __init__(self, config, display_manager=None, i2c=None):
        self._config = config
        self._cols = config.get("button_cols", 4)
        self._max_index = self._cols * config.get("button_rows", 2)
        self._selected_index = 0
        self.encoder_button_held = False           # plain attr, like the host
        self._grab = config.get("evdev_grab", False)

        self._devices = self._find_keyboards()
        self._by_fd = {d.fd: d for d in self._devices}
        if self._grab:
            for d in self._devices:
                try:
                    d.grab()                       # stop the console seeing keys
                except OSError as e:
                    print("evdev grab failed on %s: %s" % (d.path, e))
        print("evdev keyboards: %d device(s) [%s]" % (
            len(self._devices), ", ".join(d.name for d in self._devices)))

    @staticmethod
    def _find_keyboards():
        """Return every input device that looks like a key/text keyboard."""
        kbs = []
        for path in evdev.list_devices():
            try:
                dev = evdev.InputDevice(path)
            except OSError:
                continue
            keys = dev.capabilities().get(ecodes.EV_KEY, [])
            # Heuristic: a real keyboard reports letters + Enter.
            if ecodes.KEY_ENTER in keys and ecodes.KEY_A in keys:
                kbs.append(dev)
        return kbs

    def poll(self):
        """Return a grid index on activation, else None. Non-blocking."""
        if not self._by_fd:
            return None
        ready, _, _ = select.select(list(self._by_fd), [], [], 0)
        for fd in ready:
            dev = self._by_fd[fd]
            try:
                for event in dev.read():
                    if event.type != ecodes.EV_KEY or event.value != 1:
                        continue                   # key-down edges only
                    idx = self._handle_key(event.code)
                    if idx is not None:
                        return idx
            except BlockingIOError:
                pass
            except OSError:
                # Device unplugged — drop it and keep running.
                self._by_fd.pop(fd, None)
        return None

    def _handle_key(self, code):
        if code == ecodes.KEY_UP:
            self._move(-self._cols)
        elif code == ecodes.KEY_DOWN:
            self._move(self._cols)
        elif code == ecodes.KEY_LEFT:
            self._move(-1)
        elif code == ecodes.KEY_RIGHT:
            self._move(1)
        elif code in _ACTIVATE:
            return self._selected_index
        elif code in _NUMBER_KEYS:
            idx = _NUMBER_KEYS[code]
            if idx < self._max_index:
                return idx
        elif code in _ZERO_KEYS:
            if 9 < self._max_index:
                return 9
        return None

    def _move(self, delta):
        self._selected_index = (self._selected_index + delta) % self._max_index

    @property
    def selected_index(self):
        return self._selected_index

    def reset_button_latch(self):
        """No-op — InputManager API parity (no hardware button latch here)."""
        return

    def deinit(self):
        for d in self._by_fd.values():
            try:
                if self._grab:
                    d.ungrab()
                d.close()
            except OSError:
                pass
