"""Audio backend for Raspberry Pi 4 + Adafruit Blinka (Linux/ALSA).

Drop-in replacement for AudioPlayer (audio_player.py) on the Blinka target.
Mirrors the public API the rest of the app calls — play(), playing, stop(),
set_volume(), set_playback_speed(), plus set_audio_route()/poll_headset_detect()
as no-ops — so machine.py needs no changes beyond choosing this class.

Blinka has no audiomp3/audiocore/audiobusio, so playback goes through ALSA:
  - .wav -> pygame.mixer.Sound
  - .mp3 -> pygame.mixer.music (SDL_mixer streams MP3 reliably)
Both block until the clip finishes, matching AudioPlayer.play()'s contract.

Playback-speed note: audio_player.py implements speed by rewriting the decoder
sample_rate, which has no pygame equivalent. We reproduce it by pre-rendering a
tempo-shifted temp file with `sox` when speed != 100 and sox is installed; if
sox is missing we play at normal speed and warn (the pre-verbal-learner
slow-speech feature degrades gracefully rather than crashing).

Install (Raspberry Pi OS):
    sudo apt install python3-pygame sox libsox-fmt-mp3
"""

import os
import time
import shutil
import subprocess
import tempfile

import pygame


class BlinkaAudioPlayer:
    """Plays MP3/WAV through ALSA via pygame.mixer. AudioPlayer-compatible."""

    def __init__(self, config, i2c=None, storage=None, peripherals=None):
        self._config = config
        self._storage = storage
        self._volume = config.get("volume", 80)            # 0..100
        self._playback_speed = config.get("playback_speed", 100)
        self._rate = config.get("codec_sample_rate", 22050)
        self._sox = shutil.which("sox")
        self._tmpdir = tempfile.mkdtemp(prefix="trex_audio_")

        # Audio is best-effort: if ALSA can't open a device, disable audio
        # rather than crash the app. "Unknown error 524" = the vc4 HDMI audio
        # driver refusing a connector with no (audio-capable) EDID — e.g. a
        # forced video= mode on a dev rig, or the wrong HDMI port — so walk
        # the candidates: ALSA default first, then each HDMI card.
        self._enabled = False
        for dev in (None, "plughw:vc4hdmi1", "plughw:vc4hdmi0"):
            if dev is None:
                os.environ.pop("AUDIODEV", None)
            else:
                os.environ["AUDIODEV"] = dev      # SDL reads this at init
            try:
                pygame.mixer.init(frequency=self._rate)
                self._enabled = True
                print("Blinka audio ready: ALSA %s via pygame.mixer @ %d Hz "
                      "(sox=%s)" % (dev or "default", self._rate,
                                    bool(self._sox)))
                break
            except Exception as e:
                print("Blinka audio: %s failed (%s)" % (dev or "default", e))
        if not self._enabled:
            print("Blinka audio DISABLED (no ALSA device would open) — "
                  "sounds will be skipped")

    # ---- path + speed helpers ------------------------------------------
    def _resolve(self, sound_file):
        if self._storage:
            return self._storage.resolve_path(sound_file)
        return sound_file

    def _speed_adjusted(self, path):
        """Return a path to play, applying playback speed if needed.

        Uses `sox tempo` (pitch-preserving) into a temp WAV when speed != 100.
        Falls back to the original file (normal speed) if sox is unavailable.
        """
        if self._playback_speed == 100:
            return path
        if not self._sox:
            print("Audio: sox missing — ignoring %d%% speed" %
                  self._playback_speed)
            return path
        tempo = self._playback_speed / 100.0
        out = os.path.join(self._tmpdir, "spd_%d.wav" % (self._playback_speed,))
        try:
            subprocess.run(
                [self._sox, path, out, "tempo", "%.3f" % tempo],
                check=True, capture_output=True)
            return out
        except Exception as e:
            print("Audio: sox tempo failed (%s) — normal speed" % e)
            return path

    # ---- playback ------------------------------------------------------
    def play(self, sound_file):
        """Play an MP3/WAV file. Blocks until playback finishes."""
        if not self._enabled:
            return
        path = self._speed_adjusted(self._resolve(sound_file))
        print("Audio: playing", path)
        vol = max(0.0, min(1.0, self._volume / 100.0))
        try:
            if path.lower().endswith(".wav"):
                snd = pygame.mixer.Sound(path)
                snd.set_volume(vol)
                channel = snd.play()
                is_busy = channel.get_busy if channel else (lambda: False)
            else:  # mp3 (and anything else SDL_mixer streams)
                pygame.mixer.music.load(path)
                pygame.mixer.music.set_volume(vol)
                pygame.mixer.music.play()
                is_busy = pygame.mixer.music.get_busy
            while is_busy():
                time.sleep(0.01)
            print("Audio: done")
        except Exception as e:
            print("Audio: ERROR:", e)

    @property
    def playing(self):
        if not self._enabled:
            return False
        return (pygame.mixer.music.get_busy()
                or pygame.mixer.get_busy())

    def stop(self):
        if not self._enabled:
            return
        pygame.mixer.music.stop()
        pygame.mixer.stop()

    def set_playback_speed(self, speed):
        self._playback_speed = max(25, min(200, speed))

    def set_volume(self, volume):
        self._volume = max(0, min(100, volume))

    # ---- Fruit-Jam-only API kept as no-ops for drop-in compatibility ----
    def set_audio_route(self, route):
        return

    def poll_headset_detect(self):
        return False
