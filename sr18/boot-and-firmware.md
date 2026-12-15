# SR18: boot and firmware

## Firmware images

| ID | Item | Detail | Tag |
|---|---|---|---|
| F1 | Releases | units shipped with V1.01 or V1.02; **V1.02 (1 Oct 2008) is the only update ever released**: SysEx data exchange between two SR18s, and stability | reported |
| F2 | Distribution | a 223 KB zip holding one file, `ld32-app-1.02.syx`, offered by Alesis behind a name-and-email form; the file itself was never archived publicly | reported |
| F3 | The file | **1,707 SysEx messages**, each `F0 00 00 0E 2D 03 <232 bytes> F7`. `2D` and `03` are constant throughout (product and message type, presumably) | code |
| F4 | **Packing** | each payload byte contributes its **low 7 bits, most significant first, to one continuous big-endian bitstream**, which is cut into 8-bit bytes: 232 × 7 / 8 = 203 bytes per message. Neither common group-of-eight scheme (high bits first or last) decodes: they give plausible-looking noise with no strings | code |
| F5 | Block | 192 bytes of image, a **little-endian load address**, five zero bytes, a constant `05`, one checksum byte. The checksum is not a sum, an XOR or any common CRC-8 (13 polynomials with all init/reflect/xor-out variants over four spans) | code |
| F6 | Image | addresses run 0x00020000 to 0x0006FFD0 in steps of 0xC0, no gaps or overlaps; the last message carries 80 bytes. So **327,632 bytes loaded at 0x20000**, a staging area. The boot loader below 0x20000 is **not** in the file | code |
| F7 | **Image format** | a **Blackfin BF53x boot stream** of 260 blocks, each with a 10-byte header giving its runtime address, byte count and flags; the boot loader scatters them into SDRAM and L1 SRAM. The runtime map is in [hardware.md](hardware.md) | code |
| F8 | Build | a **debug build**: asserts with `__FILE__`, line and expression, `__func__` names, about 70 source files (`midi/`, `sequence/`, `song/`, `pattern/`, `program/`, `property/`, `page/`, `ui/`, `voices/`, `effects/`, `drivers/`, `file/`, `panel/`, `message/`, `tables/`, `utils/`) | code |
| F9 | Hidden modes | **no test, factory or diagnostic mode**. The only hidden things are a power-on version page (B3 below) and three effect-edit pages that no code can reach ([midi-undocumented.md](midi-undocumented.md)) | code |

## Boot sequence

The boot loader isn't in the update file; the application's own start-up was read from the code (runtime
addresses: main start-up 0x38AC, first page 0x15E2A). Key codes are the scanner's bit index + 1; their names come from
the manual's key combinations and from the page each code opens elsewhere in the firmware [code; inferred for
ERASE and REC].

| ID | Held at power-on | What it does | Tag |
|---|---|---|---|
| B1 | SAVE/COPY (key 0x18) | mounts the filesystem in **RESTORE** mode and shows `RESTORE MIDI`: the only mode in which `04`/`05`/`06` are accepted | code; documented |
| B2 | SAVE/COPY + ERASE (0x18 + 0x12) | LCD `SYSTEM` / `REINIT`, then the serial-flash filesystem is wiped (0x105F2) and mounts empty: the **factory reset** | code; documented |
| B3 | **SYSTEM SETUP** (0x19) | a read-only page titled **`HIDDEN`** with two sub-pages: `VERSION`, the application version (`V1.02`), and **`SOUNDROM`**, the version string from the sample flash's table header. The `SOUNDROM` page is undocumented | code, untested; reported (the version page) |
| B4 | REC | the boot loader's download mode ("Download Ready"); a blank screen instead means a hardware fault. Not in this image | reported |
| B5 | Footswitch | two inputs are sampled into the key state at boot and on every scan; that they are the footswitch jacks, and how the polarity the manual mentions is learned, is not traced | inferred |

No other key is tested during start-up: every call of the key-held test (0x1305E) outside these two routines is in a
page handler at run time [code].

**A failed assert halts the unit** (0x37E0): it loops forever, scrolling `Assert` and the failing `file.c:line
expression` on the LCD. A power cycle is the only way out [code].

## The whole-memory backup and restore

The manual documents only that Setup page 17 "SEND OUT MIDI?" dumps patterns and songs, and that powering on with
SAVE/COPY held restores them. The format below was worked out from captures and the firmware, and **used to build a
configuration off line and write it into a unit**. Code addresses in this section are **runtime**.

### On the wire

A dump is one `04` header, then one `05` message per occupied flash block, then one `06` end. **Only the panel starts
a dump** (System Setup page 17); there is no MIDI trigger ([midi-undocumented.md](midi-undocumented.md), N4) [code].

| ID | Message | Detail | Tag |
|---|---|---|---|
| W1 | `F0 00 00 0E 2D 04 … F7` | 21 bytes: two NUL-terminated strings, the **firmware and boot versions** (`V1.02`, `V1.06d` on the unit read) | measured 15 Dec 2026 |
| W2 | `F0 00 00 0E 2D 05 <80 packed bytes> F7` | 87 bytes: **70 data bytes** 7-bit packed | measured 15 Dec 2026 |
| W3 | `F0 00 00 0E 2D 06 <3 packed bytes> F7` | 10 bytes: a packed u16, the number of `05` packets, checked against the packets received | measured 15 Dec 2026; code |

### The 7-bit packing: groups of eight, first byte carries

| ID | Fact | Tag |
|---|---|---|
| K1 | Each group of 8 bytes on the wire is **one high-bit carrier followed by seven payload bytes**, the carrier holding bit 7 of each of the next seven, **most significant first**: carrier bit 6 belongs to the first payload byte, bit 0 to the seventh. 80 packed bytes → 70 data bytes | measured 15 Dec 2026 |
| K2 | This is **not** the eighth-byte-carries scheme used by several other makers. The firmware file itself (F4 above) uses a third scheme again — a continuous MSB-first bitstream — so this device uses two different packings in two places | measured 15 Dec 2026 |

**How the packing was settled**: by a test the data could fail. Under the eighth-byte scheme **no** checksum form
held for a single packet; under the first-byte scheme a complemented sum held for **all twelve** packets across two
captures.

**A sum cannot settle the carrier's bit order**, because moving high bits between the bytes of one group leaves
their sum unchanged. Three tests that can, all from captures of a unit holding drum kits, patterns and a setup:

- **Text** never carries bit 7. Of 1,110 letters in runs of letters, MSB-first gives **0** a high bit; LSB-first
  gives 177.
- **Packet numbers** run 0 to 80 in order under MSB-first, against 0–11, then 140, 141, 158, 42… under LSB-first.
- **Block indices** form clean runs (0–5, 228–233, 700–731…).

### Inside a 70-byte packet

| ID | Byte | Field | Tag |
|---|---|---|---|
| S1 | 0–1 | **packet number**, u16 little-endian, from 0. The restore refuses a packet whose number isn't its own count of packets so far, so byte 1 is non-zero only from the 257th packet on | code; measured 15 Dec 2026 (byte 1 zero in all 93 packets seen) |
| S2 | **2** | **checksum**: chosen so all 70 bytes sum to **0xFF** (mod 256) | measured 15 Dec 2026; code |
| S3 | 3 | zero in all 93 packets seen | measured 15 Dec 2026 |
| S4 | 4–5 | **flash block index** the dump read the block from, little-endian. **The restore ignores it** and writes packet *n* to flash block *n*, so a restored filesystem is packed into blocks 0 upward wherever the dump found it | measured 15 Dec 2026; code |
| S5 | 6–69 | the **64 bytes** of that flash block | measured 15 Dec 2026 |

**Which byte is the checksum could not be decided arithmetically.** "Byte 2 is the complement of the sum of the
rest" and "byte 69 is the complement of the sum of bytes 0–68" are **the same statement** — both reduce to "all 70
sum to 0xFF" — so the data cannot choose between them. Behaviour does: byte 69 holds steady per packet number across
every dump, while byte 2 moves to absorb any change; and the restore's check (0xD59C) is on the sum of all 70.

### The restore path

| ID | Step | What the firmware does | Tag |
|---|---|---|---|
| P1 | `04` | starts the restore (only in RESTORE mode) and zeroes its two counters (0xD716); reads none of the message's bytes | code |
| P2 | each `05` | K1-decodes 70 bytes (0xD850); requires all 70 to sum to 0xFF and bytes 0–1 to equal the packets received so far (0xD59C); requires that count to be below the filesystem's block count and writes bytes 6–69 to flash block *count* (0xD7CA) | code |
| P3 | `06` | K1-decodes a u16 and fails (error 5) unless it equals the packets received (0xD77C) | code |
| P4 | next power-on | the mount checks every block and file and frees what breaks the rules below (H1–H6, F1–F2) | code |

### Inside a flash block: a header, then part of a file

The filesystem is the whole serial flash in 64-byte blocks (mount at 0x2128). Each block is a 4-byte little-endian
header, then up to 60 bytes of one file. The header's fields are as the filesystem code reads and asserts them
(0x1970, which asserts `block->Hdr.Type == filenode->Type` and the like):

| ID | Bits | Field | Tag |
|---|---|---|---|
| H1 | 0–3 | `Type`: **1 setup, 2 pattern, 3 song, 4 drum kit, 5 bass program**; 0 is never opened in V1.02; 6 or more is invalid; `0xF` is a free block | code; measured 15 Dec 2026 (all five types seen in a dump) |
| H2 | 4–10 | `Id`: the item's number, 0–99 | code |
| H3 | 11–22 | `Sequence`: the block's place in its file, from 0 | code |
| H4 | 23–28 | `NBytes`: data bytes in this block, 60 when full | code |
| H5 | 29–30 | must be 0 | code |
| H6 | 31 | carried, never used: nothing tests or sets it, the allocator (0x1848) and block writer (0x13F4) keep it, and a freed block is written all ones. So it is the erased flash's 1; every block seen has it set, and a restore may carry either value | code; measured 15 Dec 2026 |

| ID | Fact | Tag |
|---|---|---|
| F1 | **A file is its blocks in `Sequence` order**, `NBytes` of each. All 16 files in our captures reassemble with no gap | code; measured 15 Dec 2026 |
| F2 | **Every file ends in a checksum byte**: the complement of the sum of the bytes before it, so a whole file sums to 0xFF. Checked on all 16 files, of five types | code; measured 15 Dec 2026 |
| F3 | **The mount's rules** (block check 0x2050, file check 0x1D22): a block is valid if `Type` < 6, `Id` < 100, `NBytes` ≤ 60, `Sequence` is below the filesystem's block count and bits 29–30 are zero; a file is valid if its blocks run `Sequence` 0, 1, 2… with every block but the last full and its bytes sum to 0xFF. **A block or file that fails is freed, silently** (0x1DD0), and a counter is bumped | code |
| F4 | **Blocks are allocated, not fixed.** A factory-reset unit kept its setup in blocks 700–702; the same unit before the reset held a pattern there and the setup in 753–755. Find a file by `Type` and `Id`, never by block number | measured 15 Dec 2026 |

| ID | Type | File | Written / read by | Size (bytes) |
|---|---|---|---|---|
| T1 | 1 | the **setup** (`Id` 0) | `setupfile.c`: write 0xF8B8, read 0xFA2E | 129 |
| T2 | 2 | a **user pattern**, 00–99 | `pattfile.c`: write 0x83B2, read 0x7F7C | 59 + 6 per note + 4 per bend |
| T3 | 3 | a **song**, 00–99 | `songfile.c`: write 0x11042, read 0x112B0 | 28 + 3 per step + 4 per tempo change |
| T4 | 4 | a user Drum Set's **drum kit**: 24 pads, 12 drums then 12 perc | `programfile.c`: write 0xACF4, read 0xAF6A | 353 |
| T5 | 5 | a user Drum Set's **bass program**: 1 pad | the same code | 33 |

The firmware's word for a kit or a bass sound is a *program*; a pattern names one of each. **The layouts below were
checked against a unit's whole dump** (a setup, 2 patterns, a song, 7 drum kits and a bass program): every file is
rebuilt byte for byte from its decoded fields, checksums included, and every pattern event lies inside its
pattern's length, in time order, with a non-zero velocity [code; checked 15 Dec 2026 dump]. That proves the layouts
account for every byte; the field *names* carry the tags given per row.

### What the dump contains

| ID | Fact | Tag |
|---|---|---|
| D1 | The dump reflects **saved** state only. A setting changed but not saved does not appear | measured 15 Dec 2026 |
| D2 | A unit with nothing saved sends the header and the end with **no `05` packets at all** | measured 15 Dec 2026 |
| D3 | The saved System and Record Setup is **one 129-byte file** (`Type` 1, `Id` 0) across three blocks: 128 bytes of settings and the checksum | code; measured 15 Dec 2026 |
| D4 | **Not in any file**: the factory patterns, kits and samples (on the parallel flash) | code |

### The saved setup, byte by byte

The firmware writes the setup with one function (0xF8B8) that zeroes 128 bytes and copies each setting into place
from the RAM struct `Setup`, and reads it back with one (0xFA2E) that refuses a file whose first byte isn't 1.
**Every byte not listed is a written zero.** "Factory" is what the firmware's defaults routine (0xF4EE) writes, and
every value equals a factory-reset unit's dump. "pN" is the System Setup page in the manual, whose order the
firmware's parameter list follows; "Rec pN" a Record Setup page.

| ID | Byte | Setting | Values | Factory | Tag |
|---|---|---|---|---|---|
| T1 | `0x00` | format | must be 1 | 1 | code |
| T2 | `0x01` | CLOCK IN (p5) | 0 off, 1 on | 0 | code |
| T3 | `0x02` | CLOCK OUT (p6) | 0 off, 1 on | 0 | code |
| T4 | `0x03` | MIDITHRU (p7) | 0 off, 1 on | 0 | code |
| T5 | `0x04` | program change receive (p8) | 0 off, 1 on | 0 | code |
| T6 | `0x09` / `0x1D` / `0x31` | Drums / Perc / Bass **MIDI channel** (p1) | 0 = omni (receives all, sends on 1), 1–16 | 10 / 10 / 1 | code; measured 15 Dec 2026 |
| T7 | `0x0A` / `0x1E` / `0x32` | **note receive** (p2) | 0 off, 1 on (V1, velocity as sent), 2 on (V2: v above 50 becomes 50 + (v − 50) × 77/38, capped at 127) | 1 / 1 / 1 | code |
| T8 | `0x0B` / `0x1F` / `0x33` | **note transmit** (p3) | 0 off, 1 on | 0 / 0 / 0 | code; measured 15 Dec 2026 (nothing sent after a reset) |
| T9 | `0x0C` / `0x20` / `0x34` | **note map mode** (p10) | 0 normal, *n* = multi-drum-set group (*n* − 1)×10 to +9; not for Bass | 0 | code |
| T10 | `0x11`–`0x1C` / `0x25`–`0x30` / `0x39`–`0x44` | **pad → MIDI note**, 12 pads (p4); pads 1–6 are the bottom row | MIDI note | the manual's tables; Bass all 0 (stored, not used) | code; measured 15 Dec 2026 (pad rows) |
| T11 | `0x49` | record quantize (Rec p1) | 0 off (one tick); 1 = 1/4, 2 = 1/4 triplet, 3 = 1/8, 4 = 1/8T, 5 = 1/16, 6 = 1/16T, 7 = 1/32, 8 = 1/32T (96, 64, 48, 32, 24, 16, 12, 8 ticks at 96 per quarter) | 5 (1/16) | code |
| T12 | `0x4A` | swing (Rec p3) | 0 off (50%), 1 54%, 2 58%, 3 62% | 0 | code |
| T13 | `0x4B` | click (Rec p4) | 0 off; 1–6 as T11's scale (1/4 … 1/16T) | 1 (1/4) | code |
| T14 | `0x4C` | click volume (Rec p5) | 0–99 | 70 | code |
| T15 | `0x4D` | pad velocity (Rec p6) | 0 SOFT, 1 MEDIUM, 2 LOUD (three strike curves), 3–10 FIXED1–FIXED8 (velocity 16 × *n*, FIXED8 = 127) | 1 MEDIUM (2 LOUD on an XR20) | code |
| T16 | `0x4E` | gate (Rec p2: step-entered note length) | 0–99 (%) | 80 | code |
| T17 | `0x53` | backlight (p13) | 0 off, 1–9, 10 full | 10 | code |
| T18 | `0x54` | LEDs (p12) | 0 off, 1 on | 1 | code; inferred (page) |
| T19 | `0x55` | low-battery warning (p15) | percent, 0–99 | 70 | code; measured 15 Dec 2026 (factory value; not written by the defaults routine) |
| T20 | `0x56` | tempo mode (p9) | 0 per pattern, 1 global | 0 | code; inferred (value order) |
| T21 | `0x57` | drum-set mode (p11) | 0 manual, 1 per pattern | 1 | code; inferred (value order) |
| T22 | `0x68`–`0x7F` | **Pattern Play pad assignments**, 12 × (pattern number, flags): flags bit 0 = preset pattern (else user), bit 1 = part B (else A) | pad *k* → preset pattern *k*, part A | code |
| T23 | `0x80` | file checksum | complement of the sum of `0x00`–`0x7F` | — | code; measured 15 Dec 2026 |

Every pad velocity is one of 16, 32 … 112, 127: the pads' eight loudness levels [code]. **Not saved**: the selected
layer and pad, the selected drum set for each layer, and the three layer mutes [code]. So a restored setup sets the
System and Record Setup pages and the Pattern Play pads, and nothing else.

**The map is proven against the unit**: editing the Perc channel from 10 to 9 in a captured dump, recomputing the
file checksum and the packet checksums, reproduces — **byte for byte, all five messages** — the dump the unit itself
sent after the same change was saved at its panel [measured 15 Dec 2026].

### Pattern file (type 2)

A 34-byte header [code]:

| ID | Bytes | Field | Tag |
|---|---|---|---|
| A1 | 0 | format, 1 (the reader rejects anything else) | code |
| A2 | 1 / 2 / 3 | beats per bar / beat unit (4, 8 or 16) / length in bars. Length in ticks = beats × 384 × bars ÷ unit, at most 12,288 | code; inferred (the names of the first and third) |
| A3 | 4–5 | tempo, BPM | code |
| A4 | 6–9, 23–33 | zero | code |
| A5 | 10–17 | name, 8 characters | code |
| A6 | 18–19 / 20–21 | the **drum kit** / **bass program** it uses: bit 15 = preset, bits 0–14 = number | code |
| A7 | 22 | transpose, signed, −12…+12 | code |

Then **12 tracks**: drums, perc, bass, each as A, A fill, B, B fill. Each track is a u16 event count, then its events
in time order, each opening with a u16 whose bits 2–15 are the **time in ticks, 96 per quarter note** and bits 0–1
a tag [code]. Then the file checksum.

| ID | Tag | Event | Bytes | Tag (provenance) |
|---|---|---|---|---|
| E1 | 1 | **note**: tag word, pad, velocity (> 0), u16 length in ticks. On drums and perc "pad" is the pad index 0–11; on the bass it is a MIDI note | 6 | code; inferred (bass: from the values and the bass-only note + transpose range check) |
| E2 | 2 | **bass pitch bend**: tag word, signed u16; legal only on the bass track. The voice scales it by 200/8192, so ±8192 ≈ ±200 cents | 4 | code; inferred (the unit) |
| E3 | 0 | a note without its length; read, never written by V1.02 | 4 | code |

The length grows every tick while a recorded pad is held [code]. Step-entered notes in a dump have lengths of 19–21
ticks, the factory gate of 80 % of a 24-tick 1/16 [measured 15 Dec 2026 dump].

### Song file (type 3)

A 23-byte header: format 1 (byte 0), name (1–8), **tempo** in BPM (9; 120 for a new song, clamped 30–300 on read —
saved as one byte, so a song tempo above 255 would not survive a save [code, untested]), zero (10–22). Then a u16
step count and **3 bytes per step**, a pattern reference:

| ID | Bits | Field | Tag |
|---|---|---|---|
| G1 | u16 bits 0–13 | **fill start**, in ticks from the step's start; 0 = no fill. Clamped to 1 … the pattern's length and compared with the play position | code; inferred (that the fill plays from there to the step's end) |
| G2 | u16 bit 14 | part **B** (else A) | code |
| G3 | u16 bit 15 | **preset** pattern (else user): the number is clamped to 0–124 when set, 0–99 when not | code |
| G4 | byte 2 | pattern number | code |

Then a u16 tempo-change count and 4 bytes each: the step index, the beat within the step, and a u16 whose bits 0–8
are the tempo in BPM (30–300) [code]. Then the file checksum.

### Drum kit and bass program files (types 4 and 5)

A 16-byte header [code]: byte 0 format, 3 (1 and 2 are also read; in format 1 the tune and assign mode were stored
doubled); 1, zero; 2, the pad count (bits 0–5: 24 for a kit, 1 for a bass program); 3, bytes per pad (14 for a kit,
16 for a bass program); 4, the **EQ/compressor preset** (0 off, *n* = the *n*-th); 5, the **reverb type** (0 off);
6 and 7, two levels 0–99 (by the manual's Drum Set page 2, the layer volumes: drums and perc in a kit, the bass in a
bass program [inferred]); 8–15, the name. Then the pad records (drums are pads 1–12, perc 13–24) and the file
checksum. Each field is the byte its `PROGRAM_*` property writes in the pad's voice record
([midi-undocumented.md](midi-undocumented.md), S3), packed as follows [code]:

| ID | Byte | Field (property) | Values |
|---|---|---|---|
| K1 | 0–7 | **sound, by name** (`PROGRAM_SOUND`) | 8 characters |
| K2 | 8 | level (`MIXLVL`) bits 0–6; **output** (`MIXDEST`) bit 7 | 0–99; 0 Main, 1 Aux |
| K3 | 9 | **pan** (`MIXPAN`) bits 0–6; **EQ/comp on** (`MIXEQ`) bit 7 | 0–100, 50 centre; the panel's seven positions are 0, 17, 33, 50, 67, 83, 100 |
| K4 | 10–11 | u16: reverb send (`MIXFXLVL`) bits 0–6; **assign mode** (`ASNMODE`) bits 7–10; **tune** (`TUNE`) bits 11–15 | 0–99; 0 single, 1 multi, 2–9 group 1–8; signed semitones −12…+12 |
| K5 | 12 | filter (`FILTFREQ`) | 0–99 |
| K6 | 13 | decay (`AMPLDCY`) | 0–99 |
| K7 | 14, 15 | attack, release (`AMPLATK`, `AMPLREL`) — **bass program only** | 0–99 |

The value names (single/multi/group, the pan positions) are the panel's own value tables [code].

### Restoring, and the trap in it

Power on holding SAVE/COPY; the display reads `RESTORE MIDI`. Send the header, the packets and the end.

| ID | Fact | Tag |
|---|---|---|
| R1 | The display **counts each packet** (`restore 1`, `restore 2`, …) and then shows `CLEANUP` with a rising counter before returning to `RESTORE MIDI` | measured 15 Dec 2026 |
| R2 | Replaying a unit's own dump restores it correctly, verified by reading the value back from the panel after a power cycle | measured 15 Dec 2026 |
| R3 | **A packet count on the display does not mean the configuration was kept.** A restored file whose checksum (F2) is wrong is counted and cleaned up, and then **silently freed at the next boot** by the mount (F3), leaving the unit with nothing saved | measured 15 Dec 2026; code |
| R4 | With the file checksum recomputed, an edited setup is accepted **and kept**: a MIDI channel set to a value the unit had never held read back from the panel after a power cycle | measured 15 Dec 2026 |
| R5 | A restore replaces all user memory: patterns and songs by the manual, and with them the kits and setup, which are files in the same filesystem | documented; inferred (kits, setup) |

**So a configuration can be built off line and written to a unit.** The chain: capture a dump (or start from
nothing), unpack the packets, reassemble the files, edit or add fields, recompute each file's checksum, put the bytes
into blocks with valid headers, number the packets from 0, recompute each packet's checksum, repack, and send in
RESTORE mode with an `06` count that matches. A setup built this way is proven on a unit; a built pattern, song or
kit has not yet been restored.

**If you try this**: always power cycle and read the result back. Nothing on the wire reports failure — the device
never replies to any of these three commands — and the display's packet count looks identical either way.

## Firmware update

| ID | Topic | Detail | Tag |
|---|---|---|---|
| U1 | Route | hold REC at power-on (B4), then send the `.syx` from a computer (Alesis named MIDI-OX and SysEx Librarian) | reported |
| U2 | What it writes | the application flash only; patterns and sounds are on other chips | code; inferred |
| U3 | Safety | the running application ignores command `03`, so only the boot loader can take update blocks | code |
| U4 | **Risk** | owners on three separate forums report units left stuck or dead after this update, including one who sent it as a rescue to a blank-screen unit, saw every expected message, and stayed bricked | reported |

## Open questions

| ID | Question |
|---|---|
| Q1 | The update file's block checksum (only needed to send a file, so left alone) |
| Q2 | The boot loader: not in the file |
| Q3 | Whether the XR20's release is the same image (no second image is known to exist) |
| Q4 | Whether a pattern, song or kit built off line restores and plays as built; the layouts are proven only on files the unit wrote |
| Q5 | The range of bass notes the pattern player accepts: the firmware checks a bass note plus transpose against bounds not yet read |
| Q6 | Which serial-flash size a unit has (1 MB inferred, [hardware.md](hardware.md)); the MEM FREE page after a restore of known size would tell |
| Q7 | The `SOUNDROM` page (B3) and the effect of a song tempo above 255 BPM, both read from code only |
