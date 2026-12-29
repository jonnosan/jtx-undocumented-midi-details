# DEVICE

| ID | Item | Value |
|---|---|---|
| I1 | Maker | |
| I2 | Model(s) covered | |
| I3 | Firmware studied | build names and versions; addresses in this folder are for BUILD |
| I4 | Units examined | what was tried on real hardware, and when |
| I5 | Findings as of | date |
| I6 | Study level | tried on a unit / firmware read / documents only (the highest that applies) |
| I7 | Released | year, with a tag and a link, or "not found" |
| I8 | Latest official firmware | version and date, with a tag and a link, or "not found" |
| I9 | Program storage | where the program lives and how it is held: mask ROM in the CPU, EPROMs (socketed?), flash, or loaded from disk at each boot; with a tag, or "not known" |
| I10 | Update path | how the maker's updates get in: EPROM swap, a disk or card, an update file over MIDI or USB, none; with a tag, or "not known" |
| I11 | Tools to start with | the disassembler setting for the CPU, an emulator for the whole device if there is one, file tools; with a tag, or "not known" |
| I12 | Hazards | what can harm the unit or its data while you work: ungated memory writes, dumps that overwrite, a loader on a power-on key, an unrecoverable flash; with a tag, or "not known" |
| I13 | How a custom build gets in | the route a build of your own would take (a boot disk, new EPROMs, an update file) and whether it can be undone; with a tag, or "not known" |

Rows I9 to I13 are the device's firmware starter: the wiki shows each one's first clause, up to the first `;`, in a box
at the top of the device page, so keep that clause short (at most 100 characters) and put the detail after the `;`.

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | complete / partial / none found | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | | [boot-and-firmware.md](boot-and-firmware.md) |
| S5 | File and filesystem formats | | [file-formats.md](file-formats.md) |
| S6 | Menu map | complete / pages only / partial; can a script navigate it | [menu-map.md](menu-map.md) |

## Main findings

Short list, most useful first, each with its provenance tag.

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).
