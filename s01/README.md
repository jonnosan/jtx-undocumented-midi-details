# Akai S01

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Akai (Akai Electric Co.) |
| I2 | Model(s) covered | S01 MIDI digital sampler, a 2U rack unit |
| I3 | Firmware studied | none; no version number is given in anything read |
| I4 | Units examined | none |
| I5 | Findings as of | 28 Dec 2026 |
| I6 | Study level | documents only |
| I7 | Released | 1992: the MIDI chart is dated September 1992 (documented), reviews appeared in November and December 1992 (reported: [Music Technology](https://www.muzines.co.uk/articles/akai-s01-sampler/2362), [Recording Musician](https://www.muzines.co.uk/articles/steal-of-the-century/3001)); [Vintage Synth Explorer](https://www.vintagesynth.com/akai/s01) gives 1993 |
| I8 | Latest official firmware | not found |
| I9 | Program storage | Probably two 27C256 EPROMs, 32 KB each (inferred: an owner's dump is described that way); the CPU is not known ([hardware.md](hardware.md#P2)) |
| I10 | Update path | not known: no maker's update was found; changing the program would mean changing EPROMs ([boot-and-firmware.md](boot-and-firmware.md#U1), inferred) |
| I11 | Tools to start with | not known: the CPU is not identified ([Q1](boot-and-firmware.md#Q1)); no emulator or file-level disk tool is known; [HxC Floppy Emulator](https://hxc2001.com/floppy_drive_emulator/) takes its floppies as raw images (reported) |
| I12 | Hazards | A received bulk dump presumably overwrites memory (inferred); the manual gives no warning; no firmware was read and no test mode is documented ([menu-map.md](menu-map.md#K2)) |
| I13 | How a custom build gets in | Likely new program EPROMs, if that is what the chips are (inferred: [U1](boot-and-firmware.md#U1)); untried |

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | the MIDI chart and the bulk dump procedure restated; the S01's own SysEx format was never published | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | none found: the SysEx format is the main gap | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | specifications and sockets only; no chip is identified | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | not known beyond the program being in two EPROMs (inferred) | [boot-and-firmware.md](boot-and-firmware.md) |
| S5 | File and filesystem formats | what the disks hold; not decoded | [file-formats.md](file-formats.md) |
| S6 | Menu map | the play, edit, record and dump modes and the seven-column parameter matrix; no script can navigate it | [menu-map.md](menu-map.md) |

## Main findings

| ID | Finding | Tag |
|---|---|---|
| F1 | The S01 has **its own SysEx format** under model byte `57`, for a sample file or all other settings, besides MIDI Sample Dump Standard; it answers a dump request; the manual refers readers to an Akai dealer for the formats | documented (owner's manual) |
| F2 | 8 voices, 8 samples in memory, 16-bit at a fixed 32 kHz, mono; 1 MB, 2 MB with the EXM01 board | documented; reported ([Music Technology](https://www.muzines.co.uk/articles/akai-s01-sampler/2362)) |
| F3 | It loads samples (not programs) from S1000 and S1100 disks. Whether it reads S900 and S950 samples, the two 1992 reviews disagree | reported ([Recording Musician](https://www.muzines.co.uk/articles/steal-of-the-century/3001), [Music Technology](https://www.muzines.co.uk/articles/akai-s01-sampler/2362)) |
| F4 | No SCSI, no filter, no LFO, one mono output; the display is three LED digits and a lit matrix of parameters | reported ([Music Technology](https://www.muzines.co.uk/articles/akai-s01-sampler/2362), [Vintage Synth Explorer](https://www.vintagesynth.com/akai/s01)) |
| F5 | Two MIDI inputs chosen by a front-panel switch | documented; reported ([Music Technology](https://www.muzines.co.uk/articles/akai-s01-sampler/2362)) |

The S01 shares no known hardware with the [S1000](../s1000/) or [S3000](../s3000/) families beyond reading their disks.

Across models: [Akai samplers compared](../compare-akai-s-series.md); [sampler disk formats and their tools](../topic-sampler-disk-formats.md).

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).
