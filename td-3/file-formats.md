# Behringer TD-3: file and filesystem formats

What the TD-3 stores for the user, read from firmware 1.3.7. It has no removable media: patterns, settings and
the pitch-CV calibration live in an on-board serial EEPROM. The firmware image and its update format are in
[boot-and-firmware.md](boot-and-firmware.md); how patterns travel over SysEx is in
[midi-undocumented.md](midi-undocumented.md). Below is the stored data.

## Storage

| ID | Medium | Holds | Reached by |
|---|---|---|---|
| M1 | 64 KB on-chip program flash | the firmware (not user data) | the update file (boot-and-firmware.md) |
| M2 | I2C serial EEPROM (bus address 0xA0) | the 64 patterns, the settings block and the pitch-CV calibration | the running firmware; patterns also over SysEx (midi-undocumented.md) |

## Formats

The EEPROM map (addresses are byte offsets within the EEPROM):

| ID | EEPROM address | Contents | Tag |
|---|---|---|---|
| E1 | 0x0000–0x0FFF | 64 patterns, 64 bytes apart: address = (group × 16 + A/B × 8 + pattern) × 0x40; 56 bytes used | code |
| E2 | 0x3080 | settings block (12 bytes), first byte 0xA5 | code |
| E3 | 0x3081 / 0x3082 | in-channel / out-channel | code; measured |
| E4 | 0x3083–0x308B | transpose, bend, priority, (unused), multi-trigger, trigger polarity, accent threshold, trigger rate, clock source | code |
| E5 | 0x3100 | calibration: a marker byte 0x6A and five 16-bit PWM values for 1–5 V | code |

A pattern's own 56 used bytes (step pitches, gates, accents, slides and length) are stored but their internal
layout has not been decoded from this image.
