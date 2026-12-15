# Alesis SR18

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Alesis (2007–) |
| I2 | Model(s) covered | the SR18 drum machine. **The Akai XR20 is the same board ("LD32") and very probably the same firmware**: one image carries both identities and picks one from a sensed hardware flag [code] |
| I3 | Firmware studied | **V1.02** (the only update ever released, 1 Oct 2008; the file is dated 26 July 2008). All firmware addresses in this folder are image offsets in that build (which equal the runtime code addresses) |
| I4 | Units examined | one SR18, used in the studio from late Nov 2026; **none of the undocumented SysEx has been sent to any unit**, and its firmware version hasn't been read |
| I5 | Findings as of | 15 Dec 2026 |

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | complete from the reference manual; the chart is wrong in several places | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | the SysEx surface is mapped completely (six command bytes, none documented as bytes; two are an undocumented parameter interface); the **property IDs** those commands take are not yet recovered. All from the code, untried | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | CPU confirmed from the code (Blackfin); storage split known; the runtime map only partly (sections scattered by a boot loader that isn't in the file) | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | the update file's format decoded (an unusual 7-bit packing); the boot loader itself isn't in the file | [boot-and-firmware.md](boot-and-firmware.md) |

## Main findings

1. **An undocumented "set any parameter" SysEx command**, `SYX_CMD_CONTROL_BATCH` (`F0 00 00 0E 2D 07 …`), and a
   streaming variant (`02`), reaching a table of about 63 properties: pads, mixer, envelopes, filter, setup, and the
   whole reverb, compressor and EQ chain. **Not gated** (the backup commands need RESTORE mode; these don't) [code].
2. **It is a debug build**: asserts are compiled in with file, line and expression, which give away the source tree
   (about 70 `.c` files) and the command names. A malformed message may therefore halt the unit with an assert on
   its LCD [code; inferred].
3. **No read path at all.** Nothing in the SysEx surface replies with memory or parameters, and the only bulk send
   is the documented whole-memory backup of the serial flash. Factory patterns, kits and samples can't be got out
   over MIDI [code].
4. **The running firmware refuses the update command** (`03`), so a stray message can't start a flash write; only
   the boot loader takes updates [code].
5. **The update file uses an unusual packing**: a continuous MSB-first bitstream of 7-bit groups, not either common
   group-of-eight scheme [code: the file].
6. **It does follow MIDI Start** despite its chart [measured 26 Nov 2026].

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).
