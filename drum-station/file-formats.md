# Novation Drum Station: file and filesystem formats

What user data the device stores. The firmware is in [boot-and-firmware.md](boot-and-firmware.md); the SysEx dump
is in [midi-documented.md](midi-documented.md) and [midi-undocumented.md](midi-undocumented.md).

## Storage

| ID | Medium | Holds | Reached by | Tag |
|---|---|---|---|---|
| M1 | AT28C64 EEPROM (8 KB) | the 15 user programs, the MIDI channels and the auto-trigger tempo | the panel's WRITE; SysEx dumps | documented (what is kept); reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) (the chip) |
| M2 | Program ROM | the 25 factory programs | read-only | inferred |

There is no card or disk. Programs leave the unit only as SysEx (documented).

## Formats

| ID | Item | What is known | Tag |
|---|---|---|---|
| F1 | Program | every knob of both kits plus the per-program utility settings (front cut, velocity routing, note off, GM kit, output set, assign banks, distortion). Byte layout not decoded | documented (contents) |
| F2 | Globals | MIDI receive and transmit channels, auto-trigger tempo (global, not per program). MAME's hand-made defaults put a MIDI channel (10) at EEPROM offsets `0x07FB` and `0x07FE` and the auto-trigger tempo at `0x07FC`; the factory EEPROM is not dumped, so these are MAME's guesses | documented (contents); reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) (offsets) |
| F3 | SysEx program | the stored program, apparently one 4-bit half per byte; not decoded | inferred |
