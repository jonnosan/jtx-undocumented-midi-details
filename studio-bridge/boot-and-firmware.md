# Studio Bridge: boot and firmware

## Firmware images

| ID | Item | Detail | Tag |
|---|---|---|---|
| F1 | Releases | V1.00 (first) and V1.01 (2 Apr 2026: fixes a white-screen start-up hang and a key lock-up after the DATE/TIME screen) | documented (release notes) |
| F2 | Image file | `StudioBrg_0018.101`, 2,525,216 bytes, inside TASCAM's update zip | code |
| F3 | Header | magic `M24R_A`; build number at 0x0A; date at 0x0C (big-endian year, month, day); file size at 0x14 (big-endian 32-bit); then a table of **little-endian** load addresses (0xFFC00000, 0xFF900000…) | code |
| F4 | Content | **not encrypted or compressed**: 6.4 bits/byte with many zero bytes, and blocks shared unchanged with the Model 24 image, so any scrambling would have to be position-independent | code; inferred |
| F5 | Text | **in the panel's own character set**, not ASCII, which is why a plain `strings` finds nothing. About 180 menu words decode with the map below | code |
| F6 | Version on the unit | read over USB (control id `31`): V1.00, build 17, 19 Aug 2024 20:01:05 | measured 14 Dec 2026 |

**The character set** (ASCII → stored byte), found by matching the letter patterns of menu words (LOAD NEXT SONG,
MIDI TIMECODE, DAW CONTROLLER each match at exactly one place) and extending through the decoded text [code]. It is
not a bit permutation or an affine map: upper case, lower case and digits each sit in their own run, so it is a
font's own index order, and missing letters can be placed by their position in a run.

| ID | Chars | | | | | | | | | | | |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T1 | ` ` 10 | `$` 15 | `.` 16 | `/` B9 | `0` A0 | `1` A8 | `2` A9 | `3` A3 | `4` AF | `6` A1 | `7` A2 | `:` A5 |
| T2 | `A` 3C | `B` 3D | `C` 3E | `D` 3F | `E` 31 | `F` 32 | `G` 33 | `I` 35 | `L` 38 | `M` 39 | `N` 3A | `O` 3B |
| T3 | `R` BC | `S` BD | `T` BE | `U` BF | `W` B2 | `X` B3 | `a` 8B | `c` 8D | `d` 8E | `e` 8F | `g` 82 | `i` 84 |
| T4 | `n` 86 | `o` 87 | `r` 56 | `s` 58 | `t` 59 | `u` 5A | `v` 5B | `y` 5E | | | | |

## Boot sequence

Not studied: the CPU is not identified, so the image has not been disassembled.

## Firmware update

| ID | Topic | Detail | Tag |
|---|---|---|---|
| U1 | Route | the update installs from the SD card's `UTILITY` folder (TASCAM's update guide in the zip) | documented |
| U2 | Over USB | the control channel has firmware-update commands: the settings panel's library lists ids `21`–`28` (update and checksum), and the Update Manager names the steps (`setUpdateMode`, `WriteStart`, `DataTransfer`, `DataCheck`, `getstatus`, `getbuf`); which id is which step is not read out. Never send these | code (host apps) |
| U3 | Recovery | no recovery path is known | — |

## Open questions

| ID | Question |
|---|---|
| Q1 | The CPU (an RX module or `rx-elf` binutils would test the RX guess) |
| Q2 | The rest of the character map |
| Q3 | The handlers for USB MIDI, DIN MIDI and the control channel, once the CPU is known |
