# TT-606: boot and firmware

**Not studied beyond the manual.** No firmware image was read.

## Firmware images

| ID | Item | Detail | Tag |
|---|---|---|---|
| F1 | OS | RezOSDrum (v1.0 on the unit examined) | documented; measured |
| F2 | Distribution | updates travel as SysEx (the manual's MIDI chart) | documented |

## Boot sequence

Not studied.

## Firmware update

| ID | Topic | Detail | Tag |
|---|---|---|---|
| U1 | Route | SysEx over MIDI | documented |
| U2 | Protection | the restore path is guarded by TAP held (see [midi-undocumented.md](midi-undocumented.md)); whether updates are guarded the same way is not known | measured (restore); open (update) |

## Open questions

| ID | Question |
|---|---|
| Q1 | The update file's format and the CPU |
