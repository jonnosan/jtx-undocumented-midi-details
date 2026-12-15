# SR18: boot and firmware

## Firmware images

| ID | Item | Detail | Tag |
|---|---|---|---|
| F1 | Releases | units shipped with V1.01 or V1.02; **V1.02 (1 Oct 2008) is the only update ever released**: SysEx data exchange between two SR18s, and stability | reported |
| F2 | Distribution | a 223 KB zip holding one file, `ld32-app-1.02.syx`, offered by Alesis behind a name-and-email form; the file itself was never archived publicly | reported |
| F3 | The file | **1,707 SysEx messages**, each `F0 00 00 0E 2D 03 <232 bytes> F7`. `2D` and `03` are constant throughout (product and message type, presumably) | code |
| F4 | **Packing** | each payload byte contributes its **low 7 bits, most significant first, to one continuous big-endian bitstream**, which is cut into 8-bit bytes: 232 × 7 / 8 = 203 bytes per message. Neither common group-of-eight scheme (high bits first or last) decodes: they give plausible-looking noise with no strings | code |
| F5 | Block | 192 bytes of image, a **little-endian load address**, five zero bytes, a constant `05`, one checksum byte. The checksum is not a sum, an XOR or any common CRC-8 (13 polynomials with all init/reflect/xor-out variants over four spans) | code |
| F6 | Image | addresses run 0x00020000 to 0x0006FFD0 in steps of 0xC0, no gaps or overlaps; the last message carries 80 bytes. So **327,632 bytes loaded at 0x20000**. The boot loader below 0x20000 is **not** in the file | code |
| F7 | Build | a **debug build**: asserts with `__FILE__`, line and expression, `__func__` names, about 70 source files (`midi/`, `sequence/`, `song/`, `pattern/`, `program/`, `property/`, `page/`, `ui/`, `voices/`, `effects/`, `drivers/`, `file/`, `panel/`, `message/`, `tables/`, `utils/`) | code |
| F8 | Hidden modes | none found: no test, diagnostic, service, debug or calibration strings | code |

## Boot sequence

The boot loader isn't in the update file, so this is from the manual and owners' reports.

| ID | Held at power-on | Effect | Tag |
|---|---|---|---|
| B1 | SYSTEM SETUP (about 5 s) | shows the firmware version | reported |
| B2 | REC | the boot loader's download mode ("Download Ready"); a blank screen instead means a hardware fault | reported |
| B3 | SAVE/COPY | ready to receive a whole-memory restore (documented SysEx) | documented |
| B4 | SAVE/COPY + ERASE | factory reset: erases all user data | documented |

At run time the application is scattered into RAM by the boot loader (see [hardware.md](hardware.md)) [code].

## Firmware update

| ID | Topic | Detail | Tag |
|---|---|---|---|
| U1 | Route | hold REC at power-on (B2), then send the `.syx` from a computer (Alesis named MIDI-OX and SysEx Librarian) | reported |
| U2 | What it writes | the application flash only; patterns and sounds are on other chips | code; inferred |
| U3 | Safety | the running application ignores command `03`, so only the boot loader can take update blocks | code |
| U4 | **Risk** | owners on three separate forums report units left stuck or dead after this update, including one who sent it as a rescue to a blank-screen unit, saw every expected message, and stayed bricked | reported |

## Open questions

| ID | Question |
|---|---|
| Q1 | The block checksum (only needed to send a file, so left alone) |
| Q2 | The boot loader: not in the file; possibly the 24 unexplained bytes at image offset 0 are a section table it reads |
| Q3 | Whether the XR20's release is the same image (no second image is known to exist) |
