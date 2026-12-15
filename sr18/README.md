# Alesis SR18

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Alesis (2007–) |
| I2 | Model(s) covered | the SR18 drum machine. **The Akai XR20 is the same board ("LD32") and very probably the same firmware**: one image carries both identities and picks one from a sensed hardware flag [code] |
| I3 | Firmware studied | **V1.02** (the only update ever released, 1 Oct 2008; the file is dated 26 July 2008). Firmware addresses here are **image offsets** in that build. SDRAM code runs at image offset − 0x14, and about 32 KB runs in L1 instruction SRAM ([hardware.md](hardware.md)) |
| I4 | Units examined | one SR18. **The undocumented SysEx has now been sent to it and verified** (15 Dec 2026), and its firmware reports **V1.02** in its own backup header, matching the image studied |
| I5 | Findings as of | 15 Dec 2026 |

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | complete from the reference manual; the chart is wrong in several places. **Factory defaults measured on a reset unit** — the manual states none | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | the SysEx surface is mapped completely, **the 63 property IDs are recovered**, and the parameter interface is **verified on a unit** | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | CPU confirmed from the code (Blackfin); storage split known; the runtime map **placed for every section but one** (code, two data sections, both L1 instruction banks), though the boot loader that scatters them isn't in the file | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | the update file's format decoded; **the backup/restore format solved, the saved setup mapped byte by byte, and used to write a configuration built off line into a unit**; the boot loader itself isn't in the file | [boot-and-firmware.md](boot-and-firmware.md) |

## Main findings

1. **An undocumented "set any parameter" SysEx command**, `SYX_CMD_CONTROL_BATCH` (`F0 00 00 0E 2D 07 …`), and a
   streaming variant (`02`), reaching **63 properties whose IDs are now known**: pads, mixer, envelopes, filter,
   setup, and the whole reverb, compressor and EQ chain. **Not gated** (the backup commands need RESTORE mode;
   these don't), and **verified on a unit** [measured 15 Dec 2026].
2. **A configuration can be built off line and restored into the unit.** The backup is a small filesystem: each
   block carries a header (type, id, sequence, length), and every file ends in a checksum that, if not updated,
   gets an edited config silently discarded at the next boot [measured 15 Dec 2026]. **The saved setup is mapped
   byte by byte** — channels, note receive and transmit, note maps, pad notes, clock and thru, record settings,
   display and Pattern Play pads — and an edit made from the map reproduces the unit's own save exactly [code;
   measured 15 Dec 2026].
3. **Factory defaults measured**, which the manual never gives — including that **Perc ships on channel 10, the
   same as Drums** [measured 15 Dec 2026]; the firmware's own defaults routine agrees with every saved value [code].
4. **It is a debug build**: asserts are compiled in with file, line and expression, which give away the source tree
   (about 70 `.c` files) and the command names. A malformed message may therefore halt the unit with an assert on
   its LCD [code; inferred].
5. **No read path at all.** Nothing in the SysEx surface replies with memory or parameters, and the only bulk send
   is the documented whole-memory backup of the serial flash. Factory patterns, kits and samples can't be got out
   over MIDI [code].
6. **The running firmware refuses the update command** (`03`), so a stray message can't start a flash write; only
   the boot loader takes updates [code].
7. **The update file uses an unusual packing**: a continuous MSB-first bitstream of 7-bit groups, not either common
   group-of-eight scheme [code: the file].
8. **It does follow MIDI Start** despite its chart [measured 26 Nov 2026].

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).
