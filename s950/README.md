# Akai S950

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Akai (Akai Professional) |
| I2 | Model(s) covered | S950 MIDI Digital Sampler, 3U rack, with and without the IB-109 SCSI board. It is an updated [S900](../s900/), whose SysEx document, sample dump and disk format it shares |
| I3 | Firmware studied | none read. ROM versions 1.0a, 1.2a and 1.2b are known from others' work; no addresses in this folder are ours, they are [MAME's](https://github.com/mamedev/mame/blob/master/src/mame/akai/s900.cpp) |
| I4 | Units examined | none |
| I5 | Findings as of | 28 Dec 2026 |
| I6 | Study level | documents only |
| I7 | Released | 1988 (reported: [MAME](https://github.com/mamedev/mame/blob/master/src/mame/akai/s900.cpp), [polynominal.com](https://polynominal.com/akai-s950)) |
| I8 | Latest official firmware | ROM 1.2b, needed by the SCSI board (reported: [polynominal.com](https://polynominal.com/akai-s950), [MAME](https://github.com/mamedev/mame/blob/master/src/mame/akai/s900.cpp)); no dates found |

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | the chart and the manual's MIDI pages; for SysEx, Akai points to the S900 document, which is restated in the [S900 folder](../s900/midi-documented.md) | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | none found; the S900's reported service messages are untried here | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | chips, banked memory and options, from [MAME](https://github.com/mamedev/mame/blob/master/src/mame/akai/s900.cpp) and reviews | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | ROM versions, the boot disk route, two third-party systems | [boot-and-firmware.md](boot-and-firmware.md) |
| S5 | File and filesystem formats | the S900 filesystem plus high-density floppies, from [akaiutil](https://sourceforge.net/projects/akaiutil/) | [file-formats.md](file-formats.md) |
| S6 | Menu map | functions, MIDI and DISK pages from the manual; the edit pages only in outline; no script can navigate it | [menu-map.md](menu-map.md) |

## Main findings

| ID | Finding | Tag |
|---|---|---|
| F1 | **The S900's features, disk OS updates included, are in ROM**: timestretch up to 999%, pre-trigger recording, automatic start point, crossfade looping, load while playing; velocity crossfade is gone | documented; reported ([Music Technology, Jan 1989](https://www.muzines.co.uk/articles/akai-s950-digital-sampler/16)) |
| F2 | **It speaks the S900's pre-standard sample dump**, not the MIDI Sample Dump Standard; Akai claims dumps at twice the usual speed | documented |
| F3 | **The MIDI port's clock is a programmable timer channel**, not a fixed divider as on the S900, which is a plausible way to run MIDI faster than 31,250 baud between two S950s | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/akai/s900.cpp)); the link to double speed inferred |
| F4 | Memory is banked: four 64 KB windows into up to 15 MB; the OS handles any multiple of 512 K words up to 7,680 K words, far beyond Akai's two 512 K-word boards | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/akai/s900.cpp)) |
| F5 | It reads S900 disks and S1000 disks (the extra bits ignored), double or high density | documented; reported ([Music Technology, Jan 1989](https://www.muzines.co.uk/articles/akai-s950-digital-sampler/16)) |
| F6 | A third-party system boots from floppy in place of the ROM OS: [S950FX](https://s950fx.com) turns it into a real-time 12-bit processor | reported ([S950FX](https://s950fx.com)) |
| F7 | SCSI came by the IB-109 board, with ROM 1.2b | reported ([polynominal.com](https://polynominal.com/akai-s950)) |

Across models: [Akai samplers compared](../compare-akai-s-series.md); [sampler disk formats and their tools](../topic-sampler-disk-formats.md).

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).
