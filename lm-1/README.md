# Linn LM-1 Drum Computer

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Linn Electronics |
| I2 | Model(s) covered | LM-1 versions 1, 2 and 3. Its successor, the [LinnDrum](../linndrum/), is often called the "LM-2" but was not sold under that name (reported: [Wikipedia](https://en.wikipedia.org/wiki/LinnDrum)) |
| I3 | Firmware studied | v3.1, identified and hashed; its first instructions and memory use looked at, not disassembled |
| I4 | Units examined | none |
| I5 | Findings as of | 26 Dec 2026 |
| I6 | Study level | documents only |
| I7 | Released | 1980 (reported: [Wikipedia](https://en.wikipedia.org/wiki/Linn_LM-1)) |
| I8 | Latest official firmware | 3.1, the newest in the maker's parts list (documented) |

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | none: no MIDI. Clock, tape sync and footswitch sockets restated instead | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | none; the firmware has not been read for other hidden functions | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | complete at block level, from the service manual's text and schematics | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | versions, the memory test, chip swaps | [boot-and-firmware.md](boot-and-firmware.md) |
| S5 | File and filesystem formats | storage and the tape signal; the data layout is not decoded | [file-formats.md](file-formats.md) |
| S6 | Menu map | the main modes, from the manual; no script can navigate it | [menu-map.md](menu-map.md) |

## Main findings

| ID | Finding | Tag |
|---|---|---|
| F1 | Every drum has its **own clock, counter, sample chips and converter**, so each has its own pitch knob and output, and samples are never mixed digitally | documented |
| F2 | Version 1 has **no filters**, only smoothing. Versions 2 and 3 add a CEM3320 low-pass with a decaying cutoff on the bass and on the toms and congas | documented |
| F3 | Version 1 can sound ten drums at once, versions 2 and 3 nine: the redesign put toms and congas on one generator | documented |
| F4 | The samples are 8-bit **companded** (AM6070, µ-law), closer to 13 bits in range than to linear 8 | documented (the part); reported ([ivop/am6070towav](https://github.com/ivop/am6070towav)) |
| F5 | The hi-hat loops its sample all the time; an analogue envelope opens and closes it | documented |

Side by side with its successors: [LM-1, LinnDrum and Linn 9000 compared](../compare-linn-lm1-linndrum-9000.md).

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).
