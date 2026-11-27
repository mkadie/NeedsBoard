"""HDMI display backend for Raspberry Pi (Adafruit Blinka + PyGame/KMSDRM).

Presents the existing displayio UI on an HDMI screen under Raspberry Pi OS.

Why this is more than a thin wrapper
------------------------------------
On the Pi's KMSDRM console (no X/Wayland), SDL2's *software* present path is
broken: the surface content is correct in memory, but `pygame.display.flip()`
shears/garbles it on the way to the DRM scan-out (a known SDL2 KMSDRM issue,
e.g. libsdl-org/SDL#8579 — invisible on uniform fills, garbled on real images).
Additionally, Blinka_Displayio_PyGameDisplay only blits the displayio frame on
dirty-state changes and then keeps flipping a double-buffered display, which
alternates a stale buffer onto the screen.

Performance: render logical, scale on the GPU
---------------------------------------------
Blinka's displayio renders pixel-by-pixel in Python: ~9 s/frame at 1280x720 on
a Pi 400 (measured), vs ~0.8 s full / ~0.2 s per highlight move at 320x240.
So the displayio tree is rendered at the LOGICAL resolution only, and the GPU
scales the result up (nearest-neighbor = crisp integer pixel-tripling) while
pillarboxing. Damage tracking is restored (PyGameDisplay forces full-area
redraws; BusDisplay's group-tracked areas make idle frames free).

Working pipeline (each piece verified on hardware via an HDMI capture):
  1. PyGameDisplay renders the displayio tree into an OFF-SCREEN 320x240
     surface (its render is correct; only its presentation is broken).
  2. That surface is presented every frame through the SDL **GPU renderer**
     (`pygame._sdl2.video` Window/Renderer/Texture), scaled to the HDMI frame
     — clean and stable.
  3. PyGameDisplay's internal `pygame.display.flip()` is disabled via a small
     subclass (a software flip errors/conflicts once a Renderer owns the
     window, and was the source of the garbling anyway).

Hardware transparency
---------------------
The app draws at a LOGICAL resolution (e.g. 320x240 — the existing menu/asset
size). `LogicalDisplay` hides the physical HDMI mode + integer pixel-scale +
pillarbox: the app sets a 320x240 root_group and never sees the 1280x720 mode
or the x3 scale. Re-target a monitor by changing only the config here.

Requires (Raspberry Pi OS Lite, KMSDRM console):
    sudo apt install python3-pygame libegl-dev
    pip install adafruit-blinka adafruit-blinka-displayio \
                blinka-displayio-pygamedisplay numpy
"""

import os

import displayio
import pygame
import busdisplay
from pygame._sdl2.video import Window, Renderer, Texture
from blinka_displayio_pygamedisplay import PyGameDisplay


class _OffscreenPyGameDisplay(PyGameDisplay):
    """PyGameDisplay that composites displayio into its (off-screen) surface
    WITHOUT calling pygame.display.flip() — presentation belongs to the GPU
    renderer, and a software flip both garbles KMSDRM scan-out and is invalid
    once a Renderer owns the window."""

    def _initialize(self, init_sequence):
        # Do NOT let PyGameDisplay call pygame.display.set_mode(): the extra
        # window-create/re-create breaks multi-display scan-out on KMSDRM (the
        # primary window's presents stop flipping once a second fullscreen
        # window exists). make_display() creates the one real window itself;
        # the displayio core renders into the off-screen buf assigned after
        # construction (self._pygame_screen).
        pygame.init()  # pylint: disable=no-member

    def _refresh_display(self):
        # blit displayio -> surface (no flip)
        return busdisplay.BusDisplay._refresh_display(self)

    def _get_refresh_areas(self):
        # PyGameDisplay forces a FULL-area redraw every refresh (~0.8 s at
        # 320x240 in Python). Use BusDisplay's group damage tracking instead:
        # idle frames render nothing, a highlight move redraws ~2 cells.
        return busdisplay.BusDisplay._get_refresh_areas(self)


class LogicalDisplay:
    """Logical displayio surface that hides scale/pillarbox/HDMI mode and
    presents via the SDL GPU renderer (see module docstring).

    Quacks like the displayio Display the app expects: .width/.height (logical),
    .root_group, .refresh(), and check_quit(). Anything else delegates to the
    underlying PyGameDisplay.
    """

    def __init__(self, pyg, buf, outputs, logical_w, logical_h):
        self._pyg = pyg                # _OffscreenPyGameDisplay (renders to buf)
        self._buf = buf                # off-screen LOGICAL-size render target
        self._w = logical_w
        self._h = logical_h
        # outputs: [(Window, Renderer, scale), ...] — primary first, then any
        # mirrors. Window refs are kept so SDL windows aren't GC-closed.
        # Per output: center the integer-scaled logical area (pillarbox).
        self._outputs = []
        for win, ren, scale in outputs:
            out_w, out_h = ren.get_viewport().size
            dst = pygame.Rect(
                (out_w - logical_w * scale) // 2,
                (out_h - logical_h * scale) // 2,
                logical_w * scale,
                logical_h * scale,
            )
            self._outputs.append((win, ren, dst))
        self._logical_root = None

    @property
    def width(self):
        return self._w

    @property
    def height(self):
        return self._h

    @property
    def root_group(self):
        return self._logical_root

    @root_group.setter
    def root_group(self, group):
        self._logical_root = group
        self._pyg.root_group = group   # rendered 1:1 at logical size
        self._present()

    def _present(self):
        """Composite displayio -> off-screen buf (damage-tracked, logical
        size), then GPU-scale onto the HDMI frame. Safe (and intended) to
        call every main-loop tick — an idle tick costs ~no CPU."""
        try:
            self._pyg._refresh_display()       # displayio -> buf (no flip)
        except Exception as e:                 # pragma: no cover
            print("display render error:", e)
        # Debug screenshot hook: `touch /tmp/dumpreq` -> exact rendered frame
        # lands in /tmp/frame.png (works headless; no HDMI capture needed).
        if os.path.exists("/tmp/dumpreq"):
            try:
                os.remove("/tmp/dumpreq")
                pygame.image.save(self._buf, "/tmp/frame.png")
                print("frame dumped to /tmp/frame.png")
            except Exception as e:             # pragma: no cover
                print("frame dump error:", e)
        # Debug hook: `touch /tmp/outreq` -> GPU readback of the exact
        # composed frame of each output lands in /tmp/frame_out<N>.png.
        dump_out = os.path.exists("/tmp/outreq")
        if dump_out:
            os.remove("/tmp/outreq")
        for i, (_win, ren, dst) in enumerate(self._outputs):
            try:
                # NOTE: Texture.update() garbles (same stride bug family as
                # the software path); creating the texture from the surface is
                # clean. Textures are renderer-bound, so one per output.
                # tex.draw scales logical -> physical on the GPU (nearest
                # filter = crisp integer scaling), pillarboxed via dstrect.
                tex = Texture.from_surface(ren, self._buf)
                ren.clear()                    # black pillarbox bars
                tex.draw(dstrect=dst)
                if dump_out:
                    try:
                        path = "/tmp/frame_out%d.png" % i
                        pygame.image.save(ren.to_surface(), path)
                        print("output frame dumped to", path)
                    except Exception as e:     # pragma: no cover
                        print("output dump error:", e)
                ren.present()
            except Exception as e:             # pragma: no cover
                print("display present error (output %d): %s" % (i, e))

    def refresh(self, *args, **kwargs):
        """displayio-compatible refresh: re-render + present. Called by the app
        on content changes; also called every loop tick via service()."""
        self._present()

    def check_quit(self):
        # Watch for the mirror window being hidden/minimized (SDL focus
        # handling on KMSDRM can drop an unfocused fullscreen window, which
        # hands its display back to the console) and immediately re-show it.
        try:
            events = pygame.event.get((pygame.WINDOWMINIMIZED,
                                       pygame.WINDOWHIDDEN))
            if events:
                # Re-show EVERY output: SDL hides the PRIMARY window when
                # the mirror is created, not just the other way around.
                for win, _ren, _dst in self._outputs:
                    try:
                        win.restore()
                        win.show()
                    except Exception as e:
                        print("window re-show failed:", e)
                print("all output windows re-shown")
        except Exception:
            pass
        try:
            return self._pyg.check_quit()
        except Exception:
            return False

    def __getattr__(self, name):
        # Delegate anything not overridden to the underlying PyGameDisplay.
        if name in ("_pyg", "_buf", "_outputs"):
            raise AttributeError(name)
        return getattr(self._pyg, name)


def make_display(config):
    """Create a hardware-transparent displayio Display for the Pi.

    Honored config keys: screen_width/height (logical, the app's draw size),
    hdmi_width/height (physical mode), framebuffer_pixel_scale (integer scale).
    With `auto_profile`, the physical keys are filled per board by
    platform_detect.py unless explicitly set.

    Returns a LogicalDisplay (drop-in displayio.Display). The caller MUST call
    service(display) once per main-loop iteration to keep the screen presented.
    """
    from platform_detect import resolve_profile
    config = resolve_profile(config)

    displayio.release_displays()

    logical_w = config["screen_width"]
    logical_h = config["screen_height"]
    hdmi_w = config.get("hdmi_width", logical_w)
    hdmi_h = config.get("hdmi_height", logical_h)
    scale = config.get("framebuffer_pixel_scale", 1)

    # Crisp integer scaling (no bilinear smear on the tripled pixels).
    os.environ.setdefault("SDL_RENDER_SCALE_QUALITY", "0")
    # Never minimize an unfocused fullscreen window: only one window can hold
    # focus, and a minimized KMSDRM window releases its display back to the
    # console (symptom: mirror monitor shows boot text once events are pumped).
    os.environ.setdefault("SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS", "0")

    # The displayio core is LOGICAL-size (windowed init so FULLSCREEN doesn't
    # override the dims to the desktop size) ...
    pyg = _OffscreenPyGameDisplay(width=logical_w, height=logical_h)
    # ... but the real window must be the FULLSCREEN HDMI frame: on the KMSDRM
    # console a non-fullscreen surface is never scanned out.
    pygame.display.set_mode((hdmi_w, hdmi_h), pygame.FULLSCREEN)
    buf = pygame.Surface((logical_w, logical_h))
    pyg._pygame_screen = buf               # displayio renders off-screen
    pyg.auto_refresh = False

    # GPU presentation path (the only one that presents cleanly on KMSDRM).
    win = Window.from_display_module()
    ren = Renderer.from_window(win)
    outputs = [(win, ren, scale)]

    # Mirror: if a second display is connected (and mirror_display isn't
    # disabled), open a fullscreen window on it and present the same frame.
    # Any failure here falls back to single-display — never fatal.
    if config.get("mirror_display", True):
        try:
            sizes = pygame.display.get_desktop_sizes()
            if len(sizes) > 1:
                m_w, m_h = sizes[1]
                # pygame 2.6 Window has no display_index arg, and guessing
                # global coords fails on KMSDRM — use SDL's magic position
                # SDL_WINDOWPOS_CENTERED_DISPLAY(1) to pin it to display 1.
                centered_d1 = 0x2FFF0000 | 1
                win2 = Window("T-Rex Talker (mirror)", size=(m_w, m_h),
                              position=(centered_d1, centered_d1),
                              fullscreen=True)
                ren2 = Renderer(win2)
                win2.show()                # ensure it's mapped, not minimized
                # Creating the second fullscreen window HIDES the primary on
                # KMSDRM (its presents stop flipping -> frozen console pixels
                # on that monitor). Re-assert the primary window.
                win.show()
                m_scale = max(1, min(m_w // logical_w, m_h // logical_h))
                outputs.append((win2, ren2, m_scale))
                print("Mirror display: %dx%d x%d on display %d" %
                      (m_w, m_h, m_scale,
                       getattr(win2, "display_index", -1)))
        except Exception as e:
            print("Mirror display unavailable (%s) — single display" % e)

    try:
        pygame.mouse.set_visible(False)    # hide cursor for kiosk
    except Exception:
        pass

    print("Blinka display: %dx%d logical x%d -> %dx%d centered in %dx%d HDMI "
          "(logical displayio render + GPU scale/present, %d output(s))" % (
              logical_w, logical_h, scale,
              logical_w * scale, logical_h * scale, hdmi_w, hdmi_h,
              len(outputs)))
    return LogicalDisplay(pyg, buf, outputs, logical_w, logical_h)


def service(display):
    """Pump events + present one frame. Call once per main-loop iteration.
    Returns False if the user requested quit (window close), True otherwise."""
    if display.check_quit():
        return False
    display.refresh()
    return True
