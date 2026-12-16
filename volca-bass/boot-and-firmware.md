# Korg volca bass: boot and firmware

## Firmware images

The firmware update is **not** a MIDI file. The System Updater ships a 16-bit 44.1 kHz mono WAV
(`volcabass_sys_0102.wav`, ~181 s) that is **played into the SYNC IN jack**. The SYNC IN comparator (see
[hardware.md](hardware.md)) turns the audio into digital edges, so the loader reads edge *timing*, not audio
samples. Sizes and hashes are in [sources.md](sources.md).

### Audio modulation (measured from the maker's WAV, 16 Dec 2026)

A near-square full-scale carrier where **one cycle = one bit** (self-clocking BFSK):

| ID | Symbol | Cycle length @44.1 kHz | Frequency | Bit |
|---|---|---|---|---|
| B1 | short | 10 samples | 4410 Hz | 1 (mark / idle) |
| B2 | long | 20 samples | 2205 Hz | 0 |

The stream opens with a long all-ones leader (~9999 bits) and closes with an all-ones trailer; the demodulation is
exact (zero off-length cycles across the whole file). This is the [Korg monotribe-lineage audio format](https://blog.gg8.se/wordpress/2011/12/04/korg-monotribe-firmware-20-analysis/), distinct
from the volca sample's SYRO (QAM) format.

### Packet format (decoded)

Each packet is `[idle 1s gap][single 0 start bit][payload bytes, LSB-first]`.

| ID | Packet | Layout | Tag |
|---|---|---|---|
| B3 | header | `A9` + `KORG SYSTEM FILE` + fields + checksum (checksum = sum of all preceding payload bytes & 0xFF) | measured-from-file |
| B4 | data | `A9` + 256 data bytes + `55 55 55` + checksum (checksum = sum of the 256 data bytes & 0xFF) | measured-from-file |
| B5 | final | `A9` + data + `FF FF FF` (end marker, no checksum) | measured-from-file |

The flat concatenation of every data packet is the firmware image. Each data packet is followed by an idle gap
(the carrier), which is the per-page flash-write delay; a run of `0xFF` inside a packet's data (erased flash) is
part of the payload, not a packet boundary. Progress is shown on the 16 step LEDs; a complete update is ~3 min.

## Boot sequence

Power-on key combinations (code; the entries are matched in the firmware):

| ID | Combination | Mode | Tag |
|---|---|---|---|
| B6 | FUNC + PLAY | firmware-update mode (display "UPdt") | code |
| B7 | REC | show the running system version | code |
| B8 | Play + Rec + VCO2 | factory test mode | code; service manual |

### SYNC-IN modes

The two SYNC-IN edge interrupt handlers (`0x0000266c`, `0x000026cc`) share a mode byte (sync state struct
`0x20000450`) with exactly three states, so every use of the SYNC input is accounted for:

| ID | Mode | Use | Tag |
|---|---|---|---|
| B9 | 0 | advance the sequencer one step (normal running) | code |
| B10 | 2 | capture inter-edge intervals — the firmware-update BFSK demodulation | code |
| B11 | 3 | count edges — the factory SYNC-jack self-test (below) | code |

There is no further SYNC data channel in normal operation.

### Factory test mode

A factory test mode is documented in the service manual and matched in the firmware (a test-function pointer
table around image `0xaea4`). Entry: power on holding **Play + Rec + VCO2**; the inspection number shows on the
7-segment display.

| # | Inspection | # | Inspection |
|---|---|---|---|
| 0 | Internal (Pin, ROM, Panel) | 6 | Audio PCB |
| 1 | LED and button check | 7 | Battery |
| 2 | Rotary switch check | 8 | Tuner function |
| 3 | AD and knob inspection | 14 | Electrostatic sensor display |
| **4** | **Synchronization function** | 15 | Power-off test |
| 5 | Audio check | | |

Inspection 4 (`0x000097cc`) uses SYNC mode 3: it drives SYNC OUT and counts the resulting SYNC-IN edges through a
loopback jig, checking one input edge per output pulse. (code; service manual for the entry and inspection list)

## Firmware update

The update receiver is part of the running application (`0x0000369c`), not a separate bootloader. In update mode
it:

- switches the SYNC-IN edge interrupts into interval-capture mode (timing the edges = the BFSK demodulation);
- matches the incoming header against `KORG SYSTEM FILE` and the header fields;
- runs a **version / no-downgrade check** (it will not re-flash an equal-or-older version);
- writes the received image in 256-byte blocks to flash at `0x10000`, stepping the step LEDs as progress.

The block-write goes through a flash-program primitive called via a pointer (`0x0000a4e2`); a small power-on
boot/bank-select stub and the key-combination detection are outside the updatable application image.

### Custom firmware (feasibility only)

Because both the WAV format and the receiver's gates (header magic, header fields, version ≥ current, per-packet
checksums) are known, a crafted image is plausible in principle; the final verify/commit step and the exact
version gate were not traced, so this is a feasibility note, not a method. No image signature was found.

## Open questions

- Whether the updater accepts an arbitrary crafted payload (the final verify/commit path).
- The contents of the small boot/bank-select stub outside the application image.
