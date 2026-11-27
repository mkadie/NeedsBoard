# SPDX-FileCopyrightText: Copyright (c) 2025 Tim Cocks for Adafruit Industries
#
# SPDX-License-Identifier: MIT
"""
`adafruit_fruitjam.peripherals`
================================================================================

Hardware peripherals for Adafruit Fruit Jam


* Author(s): Tim Cocks

Implementation Notes
--------------------

**Hardware:**

* `Adafruit Fruit Jam <https://www.adafruit.com/product/6200>`_

**Software and Dependencies:**

* Adafruit CircuitPython firmware for the supported boards:
  https://circuitpython.org/downloads

# * Adafruit's Bus Device library: https://github.com/adafruit/Adafruit_CircuitPython_BusDevice

"""

import os
import time

import adafruit_sdcard
import adafruit_tlv320
import audiobusio
import audiocore
import board
import busio
import digitalio
import displayio
import framebufferio
import picodvi
import pwmio
import storage
import supervisor
from adafruit_simplemath import map_range
from digitalio import DigitalInOut, Direction, Pull
from neopixel import NeoPixel

__version__ = "1.7.2"
__repo__ = "https://github.com/adafruit/Adafruit_CircuitPython_FruitJam.git"

VALID_DISPLAY_SIZES = {(360, 200), (720, 400), (320, 240), (640, 480)}
# 320 default lowered from 16 to 8 in this vendored copy: on the patched
# CircuitPython that adds a 320x240 + 8bpp -> 1280x720 ×3 pillarbox path,
# this means request_display_config(320, 240) auto-routes to native 720p
# HDMI output (RGB332, 256 colors, centered with 160 px black bars).
# On stock CircuitPython this just gives 8bpp at the existing 640x480
# raster — still works, just RGB332 instead of RGB565.
COLOR_DEPTH_LUT = {
    360: 16,
    320: 8,
    720: 8,
    640: 8,
}


def request_display_config(width=None, height=None, color_depth=None):
    """
    Request a display size configuration. If the display is un-initialized,
    or is currently using a different configuration it will be initialized
    to the requested width and height.

    This function will set the initialized display to ``supervisor.runtime.display``

    :param width: The width of the display in pixels. Leave unspecified to default
      to the ``CIRCUITPY_DISPLAY_WIDTH`` environmental variable if provided. Otherwise,
      a ``ValueError`` exception will be thrown.
    :param height: The height of the display in pixels. Leave unspecified to default
      to the appropriate height for the provided width.
    :param color_depth: The color depth of the display in bits.
      Valid values are 1, 2, 4, 8, 16, 32. Larger resolutions must use
      smaller color_depths due to RAM limitations. Default color_depth for
      720 and 640 width is 8, and default color_depth for 320 and 360 width
      is 16.
    :return: None
    """
    # if user does not specify width, use default configuration
    if width is None and (width := os.getenv("CIRCUITPY_DISPLAY_WIDTH")) is None:
        raise ValueError("No CIRCUITPY_DISPLAY_WIDTH specified in settings.toml.")

    # check that we have a valid display size
    if (height is not None and (width, height) not in VALID_DISPLAY_SIZES) or (
        height is None and width not in [size[0] for size in VALID_DISPLAY_SIZES]
    ):
        raise ValueError(f"Invalid display size. Must be one of: {VALID_DISPLAY_SIZES}")

    # if user does not specify height, use matching height
    if height is None:
        height = next((h for w, h in VALID_DISPLAY_SIZES if width == w))

    # if user does not specify a requested color_depth
    if color_depth is None:
        # use the maximum color depth for given width
        color_depth = COLOR_DEPTH_LUT[width]

    requested_config = (width, height, color_depth)

    if requested_config != get_display_config():
        displayio.release_displays()
        fb = picodvi.Framebuffer(
            width,
            height,
            clk_dp=board.CKP,
            clk_dn=board.CKN,
            red_dp=board.D0P,
            red_dn=board.D0N,
            green_dp=board.D1P,
            green_dn=board.D1N,
            blue_dp=board.D2P,
            blue_dn=board.D2N,
            color_depth=color_depth,
        )
        supervisor.runtime.display = framebufferio.FramebufferDisplay(fb)


def get_display_config():
    """
    Get the current display size configuration.

    :return: display_config: Tuple containing the width, height, and color_depth of the display
      in pixels and bits respectively.
    """

    display = supervisor.runtime.display
    if display is not None:
        display_config = (display.width, display.height, display.framebuffer.color_depth)
        return display_config
    else:
        return (None, None, None)


class Peripherals:
    """Peripherals Helper Class for the FruitJam Library

    :param audio_output: The audio output interface to use 'speaker' or 'headphone'
    :param safe_volume_limit: The maximum volume allowed for the audio output. Default is 0.75.
        Using higher values can damage some speakers, change at your own risk.
    :param sample_rate: The sample rate to play back audio data in hertz. Default is 11025.
    :param bit_depth: The bits per sample of the audio data. Supports 8 and 16 bits. Default is 16.
    :param i2c: The I2C bus the audio DAC is connected to. Set as False to disable audio.

    Attributes:
        neopixels (NeoPxiels): The NeoPixels on the Fruit Jam board.
            See https://circuitpython.readthedocs.io/projects/neopixel/en/latest/api.html
    """

    def __init__(  # noqa: PLR0913, PLR0912
        self,
        audio_output: str = "headphone",
        safe_volume_limit: float = 0.75,
        sample_rate: int = 11025,
        bit_depth: int = 16,
        i2c: busio.I2C = None,
    ):
        self.neopixels = NeoPixel(board.NEOPIXEL, 5) if "NEOPIXEL" in dir(board) else None

        self._buttons = None
        if "BUTTON1" in dir(board) and "BUTTON2" in dir(board) and "BUTTON3" in dir(board):
            self._buttons = [
                DigitalInOut(pin) for pin in (board.BUTTON1, board.BUTTON2, board.BUTTON3)
            ]
            for switch in self._buttons:
                switch.direction = Direction.INPUT
                switch.pull = Pull.UP

        if i2c is None:
            i2c = board.I2C()
        if i2c is False:
            self._dac = None
        else:
            while not i2c.try_lock():
                time.sleep(0.01)
            dac_present = 0x18 in i2c.scan()
            i2c.unlock()

            if dac_present:
                # On the patched 720p CircuitPython, clk_sys runs at 124 MHz
                # (PLL/3) instead of the stock 150 MHz, so PWM at exactly
                # 15 MHz isn't achievable for I2S_MCLK. We try MCLK PWM first
                # for best quality; if the achieved PWM frequency isn't
                # exactly 15_000_000, we deinit the PWM and fall back to BCLK
                # mode (mclk_freq=0) on the TLV320 — the codec generates its
                # own clocks from the I2S bit clock instead. Audio quality is
                # degraded (especially at 22050 Hz and below per the library
                # docs), but playback works.
                self._mclk_out = None
                self._dac = None
                try:
                    mclk_freq_for_dac = 0  # default: BCLK mode
                    if "I2S_MCLK" in dir(board):
                        try:
                            self._mclk_out = pwmio.PWMOut(
                                board.I2S_MCLK, frequency=15_000_000, duty_cycle=2**15
                            )
                            if self._mclk_out.frequency == 15_000_000:
                                mclk_freq_for_dac = 15_000_000
                            else:
                                # PWM couldn't hit exactly 15 MHz (clk_sys
                                # not divisible by 15) — drop MCLK and use
                                # BCLK mode on the codec.
                                print("[peripherals] MCLK PWM is %d Hz, not 15 MHz; using BCLK mode" %
                                      self._mclk_out.frequency)
                                self._mclk_out.deinit()
                                self._mclk_out = None
                        except Exception as pwm_e:
                            print("[peripherals] MCLK PWM setup failed:", pwm_e)
                            self._mclk_out = None
                    self._dac = adafruit_tlv320.TLV320DAC3100(i2c)
                    self._dac.configure_clocks(
                        sample_rate=sample_rate,
                        bit_depth=bit_depth,
                        mclk_freq=mclk_freq_for_dac,
                    )
                except (ValueError, RuntimeError) as e:
                    print("[peripherals] DAC init failed, audio disabled:", e)
                    if self._mclk_out is not None:
                        try:
                            self._mclk_out.deinit()
                        except Exception:
                            pass
                    self._mclk_out = None
                    self._dac = None
            else:
                self._dac = None

        if "I2S_BCLK" in dir(board) and "I2S_WS" in dir(board) and "I2S_DIN" in dir(board):
            self._audio = audiobusio.I2SOut(board.I2S_BCLK, board.I2S_WS, board.I2S_DIN)
        else:
            self._audio = None

        if not (0.0 <= safe_volume_limit <= 1.0):
            raise ValueError("safe_volume_limit must be between 0.0 and 1.0")
        self.safe_volume_limit = safe_volume_limit

        self.audio_output = audio_output
        self._apply_volume(0.35)

        self._sd_mounted = False
        sd_pins_in_use = False
        SD_CS = board.SD_CS
        # try to Connect to the sdcard card and mount the filesystem.
        try:
            # initialze CS pin
            cs = digitalio.DigitalInOut(SD_CS)
        except ValueError:
            # likely the SDCard was auto-initialized by the core
            sd_pins_in_use = True

            # if placeholder.txt file does not exist
            if "placeholder.txt" not in os.listdir("/sd/"):
                self._sd_mounted = True

        if not sd_pins_in_use:
            try:
                # if sd CS pin was not in use
                # try to initialize and mount the SDCard
                sdcard = adafruit_sdcard.SDCard(
                    busio.SPI(board.SD_SCK, board.SD_MOSI, board.SD_MISO), cs
                )
                vfs = storage.VfsFat(sdcard)
                storage.mount(vfs, "/sd")
                self._sd_mounted = True
            except OSError:
                # sdcard init or mounting failed
                self._sd_mounted = False

        self._mp3_decoder = None
        self.wavfile = None

    @property
    def button1(self) -> bool:
        """
        Return whether Button 1 is pressed
        """
        return self._buttons is not None and not self._buttons[0].value

    @property
    def button2(self) -> bool:
        """
        Return whether Button 2 is pressed
        """
        return self._buttons is not None and not self._buttons[1].value

    @property
    def button3(self) -> bool:
        """
        Return whether Button 3 is pressed
        """
        return self._buttons is not None and not self._buttons[2].value

    @property
    def any_button_pressed(self) -> bool:
        """
        Return whether any button is pressed
        """
        return self._buttons is not None and True in [not button.value for button in self._buttons]

    @property
    def dac(self) -> adafruit_tlv320.TLV320DAC3100:
        """
        The instance of the ``adafruit_tlv320.TLV320DAC3100`` driver class.
        Can be used for lower level DAC control.
        """
        return self._dac

    @dac.setter
    def dac(self, value: adafruit_tlv320.TLV320DAC3100) -> None:
        if self._dac is not None:
            self._dac.reset()
            del self._dac
        self._dac = value
        self._apply_audio_output()
        self._apply_volume()

    @property
    def audio(self) -> audiobusio.I2SOut:
        """
        Instance of ``audiobusio.I2SOut`` ready to play audio through the TLV320 DAC.
        """
        return self._audio

    @audio.setter
    def audio(self, value: audiobusio.I2SOut) -> None:
        if self._audio is not None:
            self._audio.stop()
            self._audio.deinit()
            del self._audio
        self._audio = value

    def sd_check(self) -> bool:
        """
        Whether the SD card is mounted.
        :return: True if SD is mounted, False otherwise
        """
        return self._sd_mounted

    def play_file(self, file_name, wait_to_finish=True):
        """Play a wav file.

        :param str file_name: The name of the wav file to play.
        :param bool wait_to_finish: flag to determine if this is a blocking call

        """
        if self._audio is not None:
            # can't use `with` because we need wavefile to remain open after return
            self.wavfile = open(file_name, "rb")
            wavedata = audiocore.WaveFile(self.wavfile)
            self._audio.play(wavedata)
            if not wait_to_finish:
                return
            while self._audio.playing:
                pass
            self.wavfile.close()

    def play_mp3_file(self, filename: str):
        """
        Play a mp3 audio file.

        :param str filename: The name of the mp3 file to play.
        """
        if self._audio is not None:
            if self._mp3_decoder is None:
                from audiomp3 import MP3Decoder  # noqa: PLC0415, import outside top-level

                self._mp3_decoder = MP3Decoder(filename)
            else:
                self._mp3_decoder.open(filename)

            self._audio.play(self._mp3_decoder)
            while self._audio.playing:
                pass

    def stop_play(self):
        """Stops playing a wav file."""
        if self._audio is not None:
            self._audio.stop()
            if self.wavfile is not None:
                self.wavfile.close()

    @property
    def volume(self) -> float:
        """
        The volume level of the Fruit Jam audio output. Valid values are 0.0 - 1.0.
        """
        return self._volume

    @volume.setter
    def volume(self, volume_level: float) -> None:
        """
        :param volume_level: new volume level 0.0 - 1.0
        :return: None
        """
        if not (0.0 <= volume_level <= 1.0):
            raise ValueError("Volume level must be between 0.0 and 1.0")

        if volume_level > self.safe_volume_limit:
            raise ValueError(
                f"""Volume level must be less than or equal to
safe_volume_limit: {self.safe_volume_limit}. Using higher values could damage speakers.
To override this limitation set a larger value than {self.safe_volume_limit}
for the safe_volume_limit with the constructor or property."""
            )

        self._apply_volume(volume_level)

    @property
    def audio_output(self) -> str:
        """
        The audio output interface. 'speaker' or 'headphone'
        :return:
        """
        return self._audio_output

    @audio_output.setter
    def audio_output(self, audio_output: str) -> None:
        """
        :param audio_output: The audio interface to use 'speaker' or 'headphone'.
        :return: None
        """
        if audio_output not in {"headphone", "speaker"}:
            raise ValueError("audio_output must be either 'headphone' or 'speaker'")
        self._apply_audio_output(audio_output)

    def _apply_audio_output(self, audio_output: str = None) -> None:
        """
        Assign the output of the dac based on the desired setting.
        """
        if audio_output is not None:
            self._audio_output = audio_output
        if self._dac is not None:
            self._dac.headphone_output = self._audio_output == "headphone"
            self._dac.speaker_output = self._audio_output == "speaker"

    def _apply_volume(self, volume_level: float = None) -> None:
        """
        Map the basic volume level to a db value and set it on the DAC.
        """
        if volume_level is not None:
            self._volume = volume_level
        if self._dac is not None:
            db_val = map_range(self._volume, 0.0, 1.0, -63, 23)
            self._dac.dac_volume = db_val

    def deinit(self) -> None:
        """
        Deinitializes Peripherals and releases any hardware resources for reuse.
        """
        if self.neopixels is not None:
            self.neopixels.deinit()
            self.neopixels = None

        if self._buttons is not None:
            for button in self._buttons:
                button.deinit()
            self._buttons = None

        if self._audio is not None:
            self._audio.stop()
            self._audio.deinit()
            self._audio = None

        if self._dac is not None:
            self._dac.reset()
            self._dac = None
            if self._mclk_out is not None:
                self._mclk_out.deinit()
                self._mclk_out = None

        if self._mp3_decoder is not None:
            self._mp3_decoder.deinit()
            self._mp3_decoder = None
