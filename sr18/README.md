# Alesis SR18

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Alesis (2007–) |
| I2 | Model(s) covered | the SR18 drum machine. **The Akai XR20 is the same board ("LD32") and very probably the same firmware**: one image carries both identities and picks one from a sensed hardware flag [code] |
| I3 | Firmware studied | **V1.02** (the only update ever released, 1 Oct 2008; the file is dated 26 July 2008). The decoded image is a **Blackfin boot stream** whose 260 block headers give every block's runtime address, so the whole runtime memory map is known ([hardware.md](hardware.md)). Addresses in these pages are either **image offsets** in that build or **runtime** addresses; each table or section says which. For SDRAM code, runtime = image offset − 0x14 below image 0x10016 and − 0x1E above it |
| I4 | Units examined | one SR18. **The undocumented SysEx has been sent to it and verified** (15 Dec 2026), and its firmware reports **V1.02** in its own backup header, matching the image studied |
| I5 | Findings as of | 16 Dec 2026 |

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | complete from the reference manual; the chart is wrong in several places. **Factory defaults measured on a reset unit** (the manual states none). **Every received message type traced through the firmware**, so what each one does, and under which setting, is known from the code | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | the SysEx surface is mapped completely, **the 63 property IDs are recovered** and the parameter interface is **verified on a unit**. **There is no remote front panel**: no key injection and no screen read, read from the code | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | CPU confirmed from the code (Blackfin; the L1 layout fits an ADSP-BF531); **the full runtime map from the boot-stream headers**; storage split, MIDI receive path, key matrix and message bus located | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | the update file's format and the boot-stream image decoded; **every power-on key read from the code**; **the backup filesystem and all five backup file types (setup, pattern, song, drum kit, bass program) decoded**, and a configuration built off line written into a unit. The boot loader itself isn't in the file | [boot-and-firmware.md](boot-and-firmware.md) |
| S5 | File and filesystem formats | complete: the filesystem and all five file types | [file-formats.md](file-formats.md) |
| S6 | Menu map | complete for the panel, from the code and the manual; no remote navigation, but MIDI can start, stop and set most values | [menu-map.md](menu-map.md) |

## Main findings

1. **An undocumented "set any parameter" SysEx command**, `SYX_CMD_CONTROL_BATCH` (`F0 00 00 0E 2D 07 …`), and a
   streaming variant (`02`), reaching **63 properties whose IDs are known**: pads, mixer, envelopes, filter, setup,
   and the whole reverb, compressor and EQ chain. **Not gated** (the backup commands need RESTORE mode; these
   don't), and **verified on a unit** [measured 15 Dec 2026]. Its reason for existing is in the firmware too: hidden
   effect-edit pages, unreachable in this build, send the same message [code].
2. **The whole user memory can be read from a backup and built off line.** The backup is a raw image of a small
   flash filesystem; its block headers, the per-file checksum and the mount's validity rules are read from the code,
   and **all five file types are decoded**: the setup byte by byte, patterns (12 tracks of note and bass-bend
   events at 96 ticks per quarter), songs (steps and tempo changes), and drum kits and bass programs (per-pad sound,
   level, output, pan, sends, tune, envelope). The layouts rebuild every file of a unit's dump byte for byte [code;
   checked against a dump 15 Dec 2026]. A setup built this way was **restored into a unit and kept** [measured 15
   Dec 2026]; a built pattern, song or kit has not yet been restored.
3. **No remote front panel, and no MIDI path to pattern or song selection.** Keys reach the firmware only from the
   key-matrix scanner, and nothing transmits the display. Received MIDI can play notes, select kits (Program
   Change), run the transport and SPP (with CLOCK IN on), bend the bass, and set properties; Song Select is
   ignored and only CC 0/32 are read [code].
4. **The chart is wrong in both directions**: Start/Stop/Continue are received (with CLOCK IN on) [code; Start
   measured 26 Nov 2026], and so is **Song Position Pointer**, while stopped [code]. And a **firmware bug** takes
   MTC quarter frames as program changes on channel 2 [code, untested].
5. **Factory defaults measured**, which the manual never gives — including that **Perc ships on channel 10, the
   same as Drums** [measured 15 Dec 2026]; the firmware's own defaults routine agrees with every saved value [code].
6. **It is a debug build**: asserts are compiled in with file, line and expression, which give away the source tree
   (about 70 `.c` files) and the command names. A failed assert halts the unit, scrolling the failing expression on
   its LCD until it is power cycled [code].
7. **No read path at all.** Nothing in the SysEx surface replies with memory or parameters, and the only bulk send
   is the whole-memory backup, which **only the panel starts** [code]. Factory patterns, kits and samples can't be
   got out over MIDI [code].
8. **Power-on keys**: besides the documented restore and factory reset, holding SYSTEM SETUP shows a hidden version
   page with an **undocumented second page giving the sound ROM's version**; there is no test or diagnostic mode
   [code].
9. **The update file uses an unusual packing**: a continuous MSB-first bitstream of 7-bit groups, not either common
   group-of-eight scheme; and the running firmware refuses the update command (`03`), so only the boot loader takes
   updates [code].

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).
