# TASCAM Studio Bridge

**Investigation in progress.** This is what has been found so far; the control channel below is only partly mapped.

| ID | Item | Value |
|---|---|---|
| I1 | Maker | TASCAM (TEAC) |
| I2 | Model(s) covered | the Studio Bridge: a 24-track SD-card recorder and 24 × 24 USB audio interface. It is one of a family (US-16x08, Model 12 / 16 / 24 / 2400) that shares a USB control channel; its firmware is a variant of the Model 24 recorder's |
| I3 | Firmware studied | the unit runs **V1.00** (build 17, 19 Aug 2024); the official **V1.01** update file (2 Apr 2026) was examined, not installed. The USB control channel was read from TASCAM's own Mac settings-panel app (ModelMixer Settings Panel V2.20) and Update Manager V1.00 |
| I4 | Units examined | one Studio Bridge on V1.00, probed over USB on 14 Dec 2026 with someone at the unit |
| I5 | Findings as of | 15 Dec 2026 |

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | complete from the owner's and DAW-control manuals; the chart is wrong about Start/Stop | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | **in progress**: an undocumented USB control channel, its four safe read queries mapped and measured; record-arm state readable; transport and key press not yet found. TEAC's control SysEx is ignored on MIDI IN | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | **partial**: CPU not identified; USB identity and interfaces measured; no memory map | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | update file format partly decoded (header, load addresses, the panel's character set); update path from the manual | [boot-and-firmware.md](boot-and-firmware.md) |

## Main findings

1. **An undocumented USB control channel** (vendor requests `0x1D` out / `0x1E` in on the ordinary USB cable),
   the same one the Linux kernel's US-16x08 mixer driver uses. Four queries answer on the Studio Bridge: identity
   and firmware version, sample rate, a per-channel level and arm stream, and **the 24 tracks' record-arm and
   recording state** [measured 14 Dec 2026].
2. **The channel can freeze the unit.** Probing beyond those four queries hung it completely, and a MIDI Start left
   its MIDI OUT shortly before; a power cycle restored it unharmed [measured 14 Dec 2026]. Read the hazard note in
   [midi-undocumented.md](midi-undocumented.md) before trying anything.
3. **It does send Start/Stop**, although its MIDI chart says it doesn't: a drum machine on its MIDI OUT starts with
   its PLAY [measured 26 Nov 2026].
4. **It ignores TEAC's own control SysEx on MIDI IN** (the Update Manager's `F0 4E 50 23 00 …` wrapping of the same
   messages) [measured 14 Dec 2026]. USB is the only way in found so far.
5. **Its USB MIDI port is four cables**, not one: cable 0 is the real MIDI port, 1–3 are DAW control [measured].
6. **The firmware's text is in the panel's own character set**, not ASCII; a partial map is given
   [code: the update image].

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).
