# Studio Bridge: file and filesystem formats

The Studio Bridge defines no stored user-data format of its own. Its settings live in an on-board EEPROM, set
field by field over the vendor USB control channel; in card mode it presents an inserted SD card to the host as
USB mass storage and reads or writes nothing of its own on it. The firmware LDR image is in
[boot-and-firmware.md](boot-and-firmware.md); the vendor control channel is in
[midi-undocumented.md](midi-undocumented.md).

## Storage

| ID | Medium | Holds | Reached by | Tag |
|---|---|---|---|---|
| M1 | settings EEPROM | the unit's settings | the vendor USB control channel; a test-mode EEPROM read/write test | code |
| M2 | SD card (card mode) | whatever the host writes — the bridge passes it through as USB mass storage and imposes no format | a host over USB | documented; measured 14 Dec 2026 |

## Formats

The device stores no file in a format it defines:

- **Settings** are read and written one field at a time over the vendor control channel ([midi-undocumented.md](midi-undocumented.md)); there is no bulk settings file.
- In **card mode** the SD card is the host's filesystem, handed through unchanged.
- The **firmware LDR image** format (byte-substituted Blackfin boot stream) is in [boot-and-firmware.md](boot-and-firmware.md).
