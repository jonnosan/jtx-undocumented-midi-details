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
| K1 | Each group of 8 bytes on the wire is **one high-bit carrier followed by seven payload bytes**, the carrier holding bit 7 of each of the next seven, **most significant first**: carrier bit 6 belongs to the first payload byte, bit 0 to the seventh. 80 packed bytes → 70 data bytes | measured 15 Dec 2026 |
| K2 | This is **not** the eighth-byte-carries scheme used by several other makers. The firmware file itself (F4 above) uses a third scheme again — a continuous MSB-first bitstream — so this device uses two different packings in two places | measured 15 Dec 2026 |

**How the packing was settled**: by a test the data could fail. Under the eighth-byte scheme **no** checksum form
held for a single packet; under the first-byte scheme a complemented sum held for **all twelve** packets across two
captures. Prefer a check that can fail over one that merely looks plausible.

**But a sum cannot settle the carrier's bit order**, because moving high bits between the bytes of one group leaves
their sum unchanged. Three tests that can, all from captures of a unit holding drum sets, patterns and a setup:

- **Text** never carries bit 7. Of 1,110 letters in runs of letters, MSB-first gives **0** a high bit; LSB-first
  gives 177.
- **Sequence numbers** run 0 to 80 in order under MSB-first, against 0–11, then 140, 141, 158, 42… under LSB-first.
- **Block indices** form clean runs (0–5, 228–233, 700–731…).

### Inside a 70-byte packet

| ID | Byte | Field | Tag |
|---|---|---|---|
| S1 | 0 | sequence number, from 0 | measured 15 Dec 2026 |
| S2 | 1 | zero in all 93 packets seen | measured 15 Dec 2026 |
| S3 | **2** | **checksum**: chosen so all 70 bytes sum to **0xFF** (mod 256) | measured 15 Dec 2026 |
| S4 | 3 | zero in all 93 packets seen | measured 15 Dec 2026 |
| S5 | 4–5 | **flash block index**, little-endian (the setup of a factory-reset unit sits in **700, 701, 702**) | measured 15 Dec 2026 |
| S6 | 6–69 | the **64 bytes** of that flash block | measured 15 Dec 2026 |

**Which byte is the checksum could not be decided arithmetically.** "Byte 2 is the complement of the sum of the
rest" and "byte 69 is the complement of the sum of bytes 0–68" are **the same statement** — both reduce to "all 70
sum to 0xFF" — so the data cannot choose between them. It was settled by behaviour: byte 69 holds steady per
sequence number across every dump, while byte 2 moves to absorb any change. Worth remembering generally: a
relation that no data could falsify has told you nothing.

### Inside a flash block: a header, then part of a file

Each 64-byte block is a 4-byte little-endian header, then up to 60 bytes of one file. The header's fields are as the
filesystem code reads them, where it asserts `block->Hdr.Type == filenode->Type` and the like:

| ID | Bits | Field | Tag |
|---|---|---|---|
| H1 | 0–3 | `Type`; `0xF` is a free block. Seen: **1 setup**, **2 pattern** (named, e.g. `USER 99`), **3** (28 bytes), **4 drum set** (named, 353 bytes), **5** (33 bytes) | code; measured 15 Dec 2026 (types seen) |
| H2 | 4–10 | `Id`: the item's number | code |
| H3 | 11–22 | `Sequence`: the block's place in its file, from 0 | code |
| H4 | 23–28 | `NBytes`: data bytes in this block, 60 when full | code |
| H5 | 29–31 | not read by that code; bit 31 is set in every block seen | measured 15 Dec 2026 |

| ID | Fact | Tag |
|---|---|---|
| F1 | **A file is its blocks in `Sequence` order**, `NBytes` of each. All 16 files in our captures reassemble with no gap | code; measured 15 Dec 2026 |
| F2 | **Every file ends in a checksum byte**: the complement of the sum of the bytes before it. Checked on all 16 files, of five types | measured 15 Dec 2026 |
| F3 | **Blocks are allocated, not fixed.** A factory-reset unit kept its setup in blocks 700–702; the same unit before the reset held a pattern there and the setup in 753–755. Find a file by `Type` and `Id`, never by block number | measured 15 Dec 2026 |

### What the dump contains

| ID | Fact | Tag |
|---|---|---|
| D1 | The dump reflects **saved** state only. A setting changed but not saved does not appear | measured 15 Dec 2026 |
| D2 | A unit with nothing saved sends the header and the end with **no `05` packets at all** | measured 15 Dec 2026 |
| D3 | The saved System and Record Setup is **one 129-byte file** (`Type` 1, `Id` 0) across three blocks: 128 bytes of settings and the checksum | code; measured 15 Dec 2026 |

### The saved setup, byte by byte

The firmware writes the setup with one function that zeroes 128 bytes and copies each setting into place, and reads
it back with one that refuses a file whose first byte isn't 1. **Every byte not listed is a written zero.**
"Factory" is what the firmware's defaults routine writes, and every value equals a factory-reset unit's dump.
"pN" is the System Setup page in the manual, whose order the firmware's parameter list follows.

| ID | Byte | Setting | Values | Factory | Tag |
|---|---|---|---|---|---|
| T1 | `0x00` | format | must be 1 | 1 | code |
| T2 | `0x01` | CLOCK IN (p5) | 0 off, 1 on | 0 | code |
| T3 | `0x02` | CLOCK OUT (p6) | 0 off, 1 on | 0 | code |
| T4 | `0x03` | MIDI THRU (p7) | 0 off, 1 on | 0 | code |
| T5 | `0x04` | program change receive (p8) | 0 off, 1 on | 0 | code |
| T6 | `0x09` / `0x1D` / `0x31` | Drums / Perc / Bass **MIDI channel** (p1) | 0 = omni (receives all, sends on 1), 1–16 | 10 / 10 / 1 | code |
| T7 | `0x0A` / `0x1E` / `0x32` | **note receive** (p2) | 0 off, 1 on with velocity as sent, 2 on with velocity scaled: v above 50 becomes 50 + (v − 50) × 77/38, capped at 127 | 1 / 1 / 1 | code |
| T8 | `0x0B` / `0x1F` / `0x33` | **note transmit** (p3) | 0 off, 1 on | 0 / 0 / 0 | code; measured 15 Dec 2026 (nothing sent after a reset) |
| T9 | `0x0C` / `0x20` / `0x34` | **note map mode** (p10) | 0 normal, n = multi-drum-set group (n − 1)×10 to +9; not for Bass | 0 | code |
| T10 | `0x11`–`0x1C` / `0x25`–`0x30` / `0x39`–`0x44` | **pad → MIDI note**, 12 pads (p4); pads 1–6 are the bottom row | MIDI note | the manual's tables; Bass all 0 (its map is stored but not used) | code; measured 15 Dec 2026 (pad rows) |
| T11 | `0x49` | record quantize | 0 off (one tick); 1–8 apparently as the manual's keypad | 5 (1/16) | code; inferred (1–8) |
| T12 | `0x4A` | swing | 0 off (50%), 1 54%, 2 58%, 3 62% | 0 | code |
| T13 | `0x4B` | click rhythm | 1 = quarter note, apparently | 1 | code; inferred (encoding) |
| T14 | `0x4C` | click volume | 0–99 | 70 | code |
| T15 | `0x4D` | velocity sensitivity | encoding not read | 1 (2 on an XR20) | code |
| T16 | `0x4E` | gate (bass step-edit note length) | 0–99 | 80 | code |
| T17 | `0x53` | backlight (p13) | 0 off, 1–9, 10 full | 10 | code |
| T18 | `0x54` | LEDs (p12) | 0 off, 1 on | 1 | code; inferred (page) |
| T19 | `0x55` | low-battery warning (p15) | percent, 0–99 | 70 | code; measured 15 Dec 2026 (factory value; not written by the defaults routine) |
| T20 | `0x56` | tempo mode (p9) | 0 per pattern, 1 global | 0 | code; inferred (value order) |
| T21 | `0x57` | drum-set override (p11) | 0 manual, 1 per pattern | 1 | code; inferred (value order) |
| T22 | `0x68`–`0x7F` | **Pattern Play pad assignments**, 12 × (pattern number, flags); flags bit 1 = part B, else A | pad *k* → pattern *k*, flags 1 | code; inferred (flag bits) |
| T23 | `0x80` | file checksum | complement of the sum of `0x00`–`0x7F` | — | measured 15 Dec 2026 |

**Not saved**: the selected layer and pad, the selected drum set for each layer, and the three layer mutes [code].

**The map is proven against the unit**: editing the Perc channel from 10 to 9 in a captured dump, recomputing the
file checksum and the packet checksums, reproduces — **byte for byte, all five messages** — the dump the unit itself
sent after the same change was saved at its panel [measured 15 Dec 2026].

### Restoring, and the trap in it

Power on holding SAVE/COPY; the display reads `RESTORE MIDI`. Send the header, the packets and the end.

| ID | Fact | Tag |
|---|---|---|
| R1 | The display **counts each packet** (`restore 1`, `restore 2`, …) and then shows `CLEANUP` with a rising counter before returning to `RESTORE MIDI` | measured 15 Dec 2026 |
| R2 | Replaying a unit's own dump restores it correctly, verified by reading the value back from the panel after a power cycle | measured 15 Dec 2026 |
| R3 | **A packet count on the display does not mean the configuration was kept.** An edited config can be counted and cleaned up, and then **silently discarded at the next boot**, leaving the unit at factory defaults with nothing saved | measured 15 Dec 2026 |
| R4 | **The cause of R3: the file checksum.** Editing a setting without updating the setup file's last byte (F2) gets the config discarded at boot; the unit itself moves that byte by the opposite amount whenever it saves an edit. With it updated, an edited config is accepted **and kept** | measured 15 Dec 2026 |

**So a configuration can be built off line and written to a unit.** The chain that worked: capture a dump, unpack
the packets, reassemble the setup file, edit a setting, recompute the file's checksum, put the bytes back into their
blocks, recompute each packet's checksum, repack, and send in RESTORE mode. It was proven by setting a MIDI channel to a value the unit had never held and reading it back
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
| Q2 | The boot loader: not in the file. (The image's first 20 bytes are register-initialisation pairs, not a section table: see [hardware.md](hardware.md) [code]) |
| Q4 | The other file types in a backup — patterns, drum sets, songs (types 2–5) — not yet mapped |
| Q5 | Block-header bits 29–31; the click, velocity and quantize encodings; Pattern Play flag bit 0 |
| Q3 | Whether the XR20's release is the same image (no second image is known to exist) |
