# Squarp Pyramid

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Squarp Instruments |
| I2 | Model(s) covered | Pyramid (legacy; not the Hapax or Hermod). The unit examined is an MK1, the one whose touchpad is flush with the case |
| I3 | Firmware studied | **PyraOS 4.03** (10 October 2023, the last listed), read off line. Addresses in this folder are for 4.03 |
| I4 | Units examined | one MK1: project files saved and loaded and MIDI output logged, 29 November to 7 December 2026. Everything tagged code is **untried** on the unit |
| I5 | Findings as of | 17 December 2026 |

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | complete: Squarp's chart V4.0, the settings, and where the code adds detail | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | complete for input: no hidden commands; the TURBO MIDI message decoded | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | processor, ports and memory from the code; no schematic | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | power-on keys complete; the boot loader itself not read | [boot-and-firmware.md](boot-and-firmware.md) |
| S5 | File and filesystem formats | project files decoded; effect automation from the code only | [file-formats.md](file-formats.md) |

## Main findings

- **The project file `core.pyr` is plain text**, one `KEY:VALUE` per line, and the notes are standard MIDI files beside
  it, so a whole project (tracks, sequences, chain, routing) can be written on a computer. A project built that way
  loaded on the unit with its lengths, outputs and tempo right. [measured, 5 December 2026; key list from code]
- **Loading a project brings the SETTINGS menu's values with it**: `core.pyr` holds a copy of the MIDI, CV, pedal and
  touchpad settings. [code; not every key traced]
- **A factory self-test at power-on**: hold encoder 1 for the whole test, or encoder 2, 3 or 4 to start at a later part.
  The same start-up check holds the documented CV calibration (encoder 5) and default settings (FX, which **also erases
  the CV calibration**). [code]
- **TURBO MIDI, decoded**: the Pyramid announces each speed change on MIDI A with a SysEx message carrying Elektron's
  manufacturer ID, then changes speed without waiting for an answer. An x8 speed that the manual doesn't list can
  be set from a project file, but not from the menu. [code]
- **No SysEx command of its own, and no way to load a project over MIDI**: received SysEx is passed on or dropped. The
  documented controls (PYRAMiDi, assigned notes and CCs, clock and transport) are all there is. [code]
- **Song Position is only good for position 0**, which returns to the start; any other position is ignored. [code]

Provenance tags are explained in the [top-level README](../README.md#provenance).

## Sources

[sources.md](sources.md).
