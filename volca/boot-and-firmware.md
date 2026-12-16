# Korg volca bass and volca beats: boot and firmware

## Firmware images

The firmware update is **not** a MIDI file. Each System Updater ships a 16-bit 44.1 kHz mono WAV that is **played
into the SYNC IN jack**. The SYNC IN comparator (see [hardware.md](hardware.md)) turns the audio into digital
edges, so the receiver reads edge *timing*, not audio samples. Sizes and hashes are in [sources.md](sources.md).

### Audio modulation (measured from the maker's WAVs, 16 Dec 2026)

A near-square full-scale carrier where **one cycle = one bit**:

| ID | Symbol | Cycle length @44.1 kHz | Frequency | Bit |
|---|---|---|---|---|
| B1 | short | 10 samples | 4410 Hz | 1 (mark / idle) |
| B2 | long | 20 samples | 2205 Hz | 0 |

The stream opens with a long all-ones leader and closes with an all-ones trailer; demodulation is exact (bass: no
off-length cycles; beats: every packet checksum good). This is the [Korg monotribe-lineage audio format](https://blog.gg8.se/wordpress/2011/12/04/korg-monotribe-firmware-20-analysis/),
distinct from the QAM format of the volca sample, fm, kick and drum.

### Packet format

Each packet is an idle gap of ones, a single 0 start bit, then payload bytes LSB-first.

| ID | Packet | Layout | Tag |
|---|---|---|---|
| B3 | header | `A9` + `KORG SYSTEM FILE` + fields + checksum (sum of the preceding payload bytes, low 8 bits) | measured from the files |
| B4 | data | `A9` + 256 data bytes + `55 55 55` + checksum (sum of the 256 data bytes, low 8 bits) | measured from the files |
| B5 | fill | `4E v ~v`: stands for one 256-byte packet filled with byte v | measured from the files; format from [Emil's decoder source](https://uglyduck.vajn.icu/ep/archive/2018/01/MIDI_Note_Velocity_for_Korg_Volca_FM.html) |
| B6 | footer | the last `A9` packet: one CRC-16 per 1,024-byte block of the image (reflected polynomial `0x8408`, initial value `0xFFFF`), then one byte = the sum of those CRC bytes. The packet closes with `FF FF FF` and has no checksum byte | measured from the files (every CRC matches); format from the same source |

Header fields after the magic, by the struct in that decoder source: a 4-byte device id (`B2 2F 00 FF` bass,
`A8 2F 00 FF` beats: its first two bytes are the product word found in every pattern), a block code, a count,
and the version as two bytes (`01 02`, `01 04`).

| ID | Stream | Data packets | Fill packets | Footer | Image |
|---|---|---|---|---|---|
| B7 | volca bass 1.02 | 208 | 48 (`00` over `0xB800`–`0xDFFF`, `30` over `0xF700`–`0xFEFF`) | 129 bytes | 65,536 bytes |
| B8 | volca beats 1.04 | 128 | none | 65 bytes | 32,768 bytes |

The image is the data and fill packets in order. A decoder must expand the fill packets in place and must not
append the footer: skipping the fills still yields a plausible-looking bass image, correct only below `0xB800`.

## Boot sequence

Power-on key combinations on the volca bass. The combinations are from Korg's documents; their detection is not
in the image read. What each mode does once entered is code. The beats' update and global-setting entries are in
its owner's manual and update guide; its test-mode entry was not found.

| ID | Combination | Mode | Tag |
|---|---|---|---|
| B9 | FUNC + PLAY | firmware-update mode (display "UPdt") | documented (update guide); the receiver is code |
| B10 | REC | show the running system version | reported |
| B11 | Play + Rec + VCO2 | factory test mode | documented (service manual); the test table is code |

### SYNC-IN modes

The two SYNC-IN edge interrupt handlers (`0x0000266c`, `0x000026cc`) share a mode byte (sync state struct
`0x20000450`) with exactly three states, so every use of the SYNC input is accounted for (bass addresses; the beats has the
same three modes):

| ID | Mode | Use | Tag |
|---|---|---|---|
| B12 | 0 | advance the sequencer one step (normal running) | code |
| B13 | 2 | capture inter-edge intervals — the firmware-update BFSK demodulation | code |
| B14 | 3 | count edges — the factory SYNC-jack self-test (below) | code |

There is no further SYNC data channel in normal operation.

### Factory test mode

A factory test mode is documented in the service manual and matched in the firmware (a test-function pointer
table around image `0xaea4`). Entry: power on holding **Play + Rec + VCO2**; the inspection number shows on the
7-segment display.

| ID | No. | Inspection |
|---|---|---|
| B15 | 0 | pins, ROM and panel self-check |
| B16 | 1 | LEDs and buttons |
| B17 | 2 | the rotary switch |
| B18 | 3 | knob ADCs |
| B19 | 4 | SYNC in/out loopback |
| B20 | 5 | audio |
| B21 | 6 | audio board |
| B22 | 7 | battery |
| B23 | 8 | tuner |
| B24 | 14 | touch-sensor readout |
| B25 | 15 | power-off |

Inspection 4 (`0x000097cc`) uses SYNC mode 3: it drives SYNC OUT and counts the resulting SYNC-IN edges through a
loopback jig, checking one input edge per output pulse. (code; service manual for the entry and inspection list)

## Firmware update

The update receiver is part of the running application on both models (bass `0x0000369c`), not a separate
bootloader. In update mode it:

- switches the SYNC-IN edge interrupts into interval-capture mode (timing the edges is the demodulation);
- matches the incoming header against `KORG SYSTEM FILE` and the header fields;
- runs a **version check** against the running version (a no-downgrade gate; whether an equal version is refused
  was not traced);
- writes the received image to flash in 256-byte blocks, stepping the step LEDs as progress.

The block write goes through a flash-program primitive called by pointer. The key-combination detection is not
in the image, so a small power-on stub outside it is inferred. On the beats, the second flash bank (factory
patterns: code; PCM data: reported) is not part of the system update.

The bass application also contains a programmer for its touch controller: it clocks the 8 KB image at `0xE000`
into that chip and shows `PEnd` on the display. How it is entered was not traced. (code)

### Custom firmware (feasibility only)

The WAV format and the receiver's gates (header magic, header fields, a version gate, per-packet checksums) are
known; the block CRCs are in the stream, but their check was not traced in the receiver. A crafted image is
therefore plausible in principle, and public projects do exactly that: for the bass
[REWORKD](https://github.com/labestiaroot/vbassreworkd) and
[a velocity and legato patch](https://github.com/mpasserini/volca-bass-custom-firmware), for the beats
[BEATROOTS](https://github.com/pauloricca/beatroots). Here the final verify/commit step and the exact version
gate were not traced, so this is a feasibility note, not a method. No image signature was found beyond the CRCs.

## Open questions

- The final verify/commit path of the updater (the public custom firmwares show that a rebuilt stream with
  correct checksums and CRCs is accepted: reported by those projects).
- The contents of the small boot/bank-select stub outside the application image.
- The beats' factory test mode entry, and how the bass touch-controller programmer is entered.
