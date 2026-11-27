# T-Rex Talk V3 -- Project Overview Notes

## What It Is

T-Rex Talk is an open-source AAC (Augmentative and Alternative Communication) device that helps people communicate by pressing pictures on a screen. When pressed, the device speaks a word or phrase aloud. The project is MIT licensed and designed so teachers and parents can customize it by editing simple text files -- no programming needed.

Created by Michael Kadie, who built his first speech boards for children with special needs in the early 1990s.

## Supported Hardware (V3.0, March 2026)

- CYD_PLUS (ESP32-S3): 320x240 color touch screen, ES8311 codec audio
- Fruit Jam (RP2350B): 160x128 color LCD, rotary encoder, TLV320 DAC
- OLED Badge (Pico 2): 128x32 mono OLED, rotary encoder, direct I2S
- Feather RP2350: 320x240 color LCD, 8 physical I2C buttons + encoder

All run CircuitPython (10.1.4 for CYD/FruitJam, 9.2.x for Badge/Feather).

## Architecture

Modular Python codebase with clean separation:

- code.py: Entry point
- machine.py: Main orchestrator
- hardware_config.py: All device variants in one file, DEFAULT_VARIANT selects active
- display_manager.py: Handles ILI9341, ST7735R, SSD1306 displays
- audio_player.py: MP3/WAV with speed control (25-200%)
- input_manager.py: Touch, encoder, I2C button expanders
- sleep_manager.py: Light sleep (ESP32), software idle (RP2350)
- menu_parser.py: INI-style .menu file reader
- action.py: Press actions (sound, image, vibrate, light, navigate)
- config_reader.py: Parses config.txt user settings

## Menu System

HyperCard-like metaphor -- users navigate between "cards" (menus), each showing selectable items.

- .menu files use INI-style format (key = value, [sections], # comments)
- Types: grid (fixed position buttons), list (scrollable, sorted), builder (future - spell words)
- Supports submenus with back navigation (stack-based)
- Images: BMP format, 80x120px for buttons, 320x240 for backgrounds
- Sounds: MP3 at 44100 Hz, under 5 seconds recommended
- Text descriptions for OLED devices (21 char max)

## Key Features

- Emergency push: Hold button at boot for instant help message (~1.2s)
- Emergency hold: Hold 3 seconds while active
- config.txt: Volume, sleep timeout, playback speed, encoder direction
- Playback speed: Adjustable for pre-verbal learners
- Multi-language: Thai/English bilingual support tested
- NeoPixel feedback animations during playback
- SD card auto-installer for production deployment

## Deployment

Three methods:
1. SD Card Auto-Installer (recommended for production)
2. deploy.sh script (developer, USB connected)
3. Manual file copy

## Future / Planned Features

- Builder mode for spelling (letter-by-letter TTS)
- QR code integration (physical cards to digital)
- Word prediction
- Frequency-based sorting
- Vibration/haptic feedback (hardware needed)
- Keyboard mode for literate users
- Lock mode to prevent pocket activation
- Web interface for menu editing (listed in help_wanted.md)

## PhD Vision

Research direction: proving that high-impact, low-cost, hyper-personalized AAC is most effective when open and collaborative. Three pillars:
1. From stop-gap solutions (dog buttons) to bespoke systems
2. Collaborative global "toolbox" of designs
3. Clinical seminar model bridging maker culture and academic rigor

## Content Needs (from help_wanted.md)

- Symbol/icon/emoji design for pre-literate users
- Combinational symbol systems (liquid + brown = chocolate milk)
- Sound recordings in different languages
- Menu templates for common vocabulary sets

## Hardware Notes

- CYD_PLUS has a 70mA floor when USB-powered (ESP32-S3 + charger IC)
- Battery operation could achieve ~2-5mA in light sleep
- MSPM0 L-series design notes exist for ultra-low-power monitoring (3.1uA standby)

## Repo Location

Local: C:\Users\live\OneDrive\assistive\trextalkv3
GitHub: (open source, MIT license)
Schedule: https://docs.google.com/document/d/1B_Ffg2c_vWS-k63qlIgnEBgbQ5qvtrQ6X7UFEZSzED0/edit?usp=sharing
