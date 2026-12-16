# Alesis QuadraVerb Plus

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Alesis |
| I2 | Model(s) covered | the **QuadraVerb Plus**: the original QuadraVerb's hardware with the later "Plus" OS EPROM, which adds resonators, a ring modulator, sampling, multi-tap delay and auto-pan/tremolo. Everything the original does still applies [documented] |
| I3 | Firmware studied | the **Plus** OS EPROM, builds **v2.03** and **v2.00** (64 KB each, a 27C512). v2.03 was read in full; the two differ in about 73 % of their bytes, so v2.00 is a recompile rather than a patch. Addresses in this folder are for v2.03 |
| I4 | Units examined | the firmware was read off line, in Ghidra's 8051 module. **Nothing in the undocumented findings here has been tried on a unit** |
| I5 | Findings as of | 16 Dec 2026 |

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | complete from the owner's manual and the Plus addendum; the SysEx program format is the one [Bob Page documented in 1989](https://discmaster.textfiles.com/view/5646/audioversion4.94knowledgemediaresourcelibraryoctober1994.iso/unix/midi_doc/qdrvrbsy) | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | the firmware's MIDI dispatcher reads Note On and Note Off, which is the mechanism behind playing the Plus Resonators from MIDI notes; the note-number → resonator-pitch mapping is not yet decoded | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | CPU (Intel MCS-51 / 8051), the 64 KB OS EPROM, and the reverb DSP + program store in external data space (MOVX); no schematic | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | the socketed EPROM, the 8051 reset, and why a custom build means burning a new 27C512 | [boot-and-firmware.md](boot-and-firmware.md) |
| S5 | File and filesystem formats | the documented program dump only | [file-formats.md](file-formats.md) |

## Main findings

1. **The Plus firmware receives MIDI notes, and that is how the Resonators are played.** The MIDI message
   dispatcher (around `0x6E00`) branches on the status byte and handles Note On (`0x90`, handler at `0x6A90`) and
   Note Off (`0x80`) as well as Program Change, Control Change and SysEx. The addendum documents the Resonators only
   as effects that "generate a pitch"; the firmware shows the pitch is driven by note-on [code].
2. **The exact note → resonator-pitch mapping is still open**: it lives in the `0x6A90` handler and has not been
   decoded [code; open].
3. **The CPU is an Intel MCS-51 (8051/8031-class) MCU** running from a 64 KB EPROM (a 27C512) that holds the whole
   8051 code space; reset at `0x0000` is `LJMP 0x11B9`; about 412 functions were recovered [code].
4. **The reverb engine and the program/parameter store are a memory-mapped peripheral**, reached from the 8051's
   external data space by MOVX (428 sites, in the `0xF000`+ region) [code].
5. **The SysEx program format is the long-known one** [reverse-engineered by Bob Page in 1989](https://discmaster.textfiles.com/view/5646/audioversion4.94knowledgemediaresourcelibraryoctober1994.iso/unix/midi_doc/qdrvrbsy): 147-byte programs,
   packed 7 data bytes → 8 MIDI bytes as a continuous MSB-first bitstream. The firmware's `0xF0` handler implements
   it [documented; code].
6. **The "Plus" is itself an EPROM swap** into original QuadraVerb hardware. There is no in-field loader (no MIDI
   firmware update), so a custom build would mean burning a new 27C512 [code; inferred].

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).
