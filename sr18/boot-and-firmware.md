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

## The whole-memory backup and restore — **format solved, and verified both ways** (15 Dec 2026)

The manual documents only that Setup page 17 "SEND OUT MIDI?" dumps patterns and songs, and that powering on with
SAVE/COPY held restores them. The format below was worked out from captures and the firmware, and then **used to
build a configuration off line and write it into a unit**.

### On the wire

A dump is one `04` header, then one `05` message per occupied flash block, then one `06` end.

| ID | Message | Detail | Tag |
|---|---|---|---|
| W1 | `F0 00 00 0E 2D 04 … F7` | 21 bytes: two NUL-terminated strings, the **firmware and boot versions** (`V1.02`, `V1.06d` on the unit read) | measured 15 Dec 2026 |
| W2 | `F0 00 00 0E 2D 05 <80 packed bytes> F7` | 87 bytes: **70 data bytes** 7-bit packed | measured 15 Dec 2026 |
| W3 | `F0 00 00 0E 2D 06 <2-byte count> F7` | 10 bytes; the count is checked against the packets received | measured 15 Dec 2026 |

### The 7-bit packing — **groups of eight, first byte carries**

| ID | Fact | Tag |
|---|---|---|
| K1 | Each group of 8 bytes on the wire is **one high-bit carrier followed by seven payload bytes**, the carrier holding bit 7 of each of the next seven, least significant first. 80 packed bytes → 70 data bytes | measured 15 Dec 2026 |
| K2 | This is **not** the eighth-byte-carries scheme used by several other makers, and an earlier version of this page said it was. **That was wrong.** The firmware file itself (F4 above) uses a third scheme again — a continuous MSB-first bitstream — so this device uses two different packings in two places | measured 15 Dec 2026 |

**How the packing was settled**: by a test the data could fail. Under the eighth-byte scheme **no** checksum form
held for a single packet; under the first-byte scheme a complemented sum held for **all twelve** packets across two
captures. Prefer a check that can fail over one that merely looks plausible.

### Inside a 70-byte packet

| ID | Byte | Field | Tag |
|---|---|---|---|
| S1 | 0 | sequence number, from 0 | measured 15 Dec 2026 |
| S2 | 1 | zero in every packet seen | measured 15 Dec 2026 |
| S3 | **2** | **checksum**: chosen so all 70 bytes sum to **0xFF** (mod 256) | measured 15 Dec 2026 |
| S4 | 3 | zero in every packet seen | measured 15 Dec 2026 |
| S5 | 4–5 | **flash block index**, little-endian (572, 701 and 702 seen on one unit) | measured 15 Dec 2026 |
| S6 | 6–69 | the **64 bytes** of that flash block | measured 15 Dec 2026 |

**Which byte is the checksum could not be decided arithmetically.** "Byte 2 is the complement of the sum of the
rest" and "byte 69 is the complement of the sum of bytes 0–68" are **the same statement** — both reduce to "all 70
sum to 0xFF" — so the data cannot choose between them. It was settled by behaviour: byte 69 holds steady per
sequence number across every dump, while byte 2 moves to absorb any change. Worth remembering generally: a
relation that no data could falsify has told you nothing.

### What the dump contains

| ID | Fact | Tag |
|---|---|---|
| D1 | The dump reflects **saved** state only. A setting changed but not saved does not appear | measured 15 Dec 2026 |
| D2 | A unit with nothing saved sends the header and the end with **no `05` packets at all** | measured 15 Dec 2026 |
| D3 | On one unit the saved System Setup occupied **three blocks, 192 bytes**: the three per-layer MIDI channels and the 12-pad note maps for Drums and Perc all sit in one of them | measured 15 Dec 2026 |

### Restoring, and the trap in it

Power on holding SAVE/COPY; the display reads `RESTORE MIDI`. Send the header, the packets and the end.

| ID | Fact | Tag |
|---|---|---|
| R1 | The display **counts each packet** (`restore 1`, `restore 2`, …) and then shows `CLEANUP` with a rising counter before returning to `RESTORE MIDI` | measured 15 Dec 2026 |
| R2 | Replaying a unit's own dump restores it correctly, verified by reading the value back from the panel after a power cycle | measured 15 Dec 2026 |
| R3 | **A packet count on the display does not mean the configuration was kept.** An edited config can be counted and cleaned up, and then **silently discarded at the next boot**, leaving the unit at factory defaults with nothing saved | measured 15 Dec 2026 |
| R4 | **The cause of R3: the configuration is protected across blocks.** Editing one byte in one block is not enough — a byte in a *different* block has to be adjusted by the opposite amount, exactly as the unit itself does when it saves the same edit. With both adjusted, an edited config is accepted **and kept** | measured 15 Dec 2026 |

**So a configuration can be built off line and written to a unit.** The chain that worked: capture a dump, unpack
the packets, edit a setting, adjust the cross-block guard byte, recompute each packet's checksum, repack, and send
in RESTORE mode. It was proven by setting a MIDI channel to a value the unit had never held and reading it back
from the panel after a power cycle.

**If you try this**: always power cycle and read the value back. Nothing on the wire reports failure — the device
never replies to any of these three commands — and the display's packet count will look identical either way.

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
