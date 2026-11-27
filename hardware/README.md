# Hardware

Hardware design notes for T-Rex Talk. The device variants themselves
(CYD_PLUS, Fruit Jam, OLED Badge, ...) are defined in software in
`hardware_config.py`; see `HISTORY.md` for which variants shipped in each
release.

| Path | What it is |
|------|------------|
| `MSPM0_Notes.md` | MSPM0 (L-series) low-power digital I/O monitoring design notes |
| `UltraLowPowerNotes` | Ultra-low-power notes |
| `Battery_Amp_Power.md` | Battery / amplifier / power notes |
| `mspm0_seesaw/MSPM0_Seesaw_1616.md` | MSPM0G3507 drop-in replacement for the Adafruit ATtiny1616 Seesaw breakout (board rev 4.0) |
| `mspm0_seesaw/netlists/` | Netlist spreadsheets for that board, rev 1.0 (unsuffixed) through rev 4.0 |

## Two separate version numbers

- **T-Rex Talk release** (`v3.0`, `v3.1`, ...) is the product version. It
  matches git tags and the `release/*` / `dev/*` branches (see
  `docs/VERSIONING.md`).
- **Board revision** is a per-PCB number in a netlist file name. For
  example, `MSPM0G3507_Seesaw_AAC_Netlist_v3.1.xlsx` is Seesaw board
  rev 3.1, not T-Rex Talk 3.1.
