# Novation Drum Station (DrumStation, D-Station)

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Novation |
| I2 | Model(s) covered | the 1U Drum Station rack module: the "classic" first version (1995/96), the V2 (1997, orange lettering) and the D-Station (2002, a new panel on the same design). One owner's manual covers them all |
| I3 | Firmware studied | **none read.** The hardware and addresses in this folder come from [MAME's driver](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp), which uses a program ROM labelled v1.2 |
| I4 | Units examined | none for this write-up: nothing was sent to a unit |
| I5 | Findings as of | 20 Dec 2026 |

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | complete: the owner's manual and its 1996 addendum, restated (notes, CC map, program change, SysEx save, clock) | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | not yet studied (no firmware read); the SysEx header seen in one program dump | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | chips and the CPU's data-space map, as [MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp) models them | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | ROMs and versions; the power-on version display; no field update | [boot-and-firmware.md](boot-and-firmware.md) |
| S5 | File and filesystem formats | the stored data described; no layout decoded | [file-formats.md](file-formats.md) |
| S6 | Menu map | complete at the level of modes and utility pages, from the owner's manual; no script can navigate it | [menu-map.md](menu-map.md) |

## Main findings

| ID | Finding | Tag |
|---|---|---|
| F1 | **MAME emulates the unit** (working since 26 Oct 2026). Its driver gives the main chips: a **Panasonic MN1880-family CPU** (8 MHz), an **Analog Devices ADSP-2181 DSP** whose program the CPU loads over the DSP's IDMA port, a 32 KB program ROM, a 512 KB sample ROM, an **Atmel AT28C64 EEPROM** for user data and four **AD1859 DACs** | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |
| F2 | The CPU's data-space I/O map: IDMA latches at `0x8000`/`0x8800`, a control latch at `0x9000`, key and switch row select at `0x9800`, LEDs at `0xA000`, display segments at `0xA800`, the EEPROM at `0xB000`–`0xB7FF` | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |
| F3 | The SysEx program dump uses **Novation's manufacturer ID `00 20 29`**; one dump begins `F0 00 20 29 02 01 22 07` | inferred (from one dump file, [Zoe Blade's](https://notebook.zoeblade.com/Downloads/SysEx_files/Novation_DrumStation.syx)) |
| F4 | Every byte after that header is `00`–`0F`, so the program data looks **split into 4-bit halves** | inferred (same file) |
| F5 | The OS version shows when AUDITION is held at power-on; the final version is **1.3**, in ROM, with no update over MIDI | documented |
| F6 | No test or service mode, factory-reset key combination, SysEx specification or service manual has been published that we could find | inferred (searched 20 Dec 2026) |

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).
