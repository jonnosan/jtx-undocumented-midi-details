# Behringer DSP1000P: hardware

From the code (the REV 1.0a program EPROM) and the board. There is no schematic; chip roles come from how the
firmware drives them.

## Specifications

| ID | Item | Value | Tag |
|---|---|---|---|
| H1 | Host processor | an 8051-family MCU, **8032-class** (256 bytes on-chip RAM, runs from the external program EPROM) | code (the SFR use, the 256-byte RAM use, external code fetch) |
| H2 | Clock | 12 MHz (Timer 1 reload `0xFF` gives the 31250-baud MIDI rate; Timer 0 ≈ a 1 ms tick) | code |
| H3 | Program memory | a 32 KB EPROM, socketed, 28-pin DIP, labelled "DSP1000P REV 1.0a" | code (the image); the socket observed |
| H4 | CPU RAM | 256 bytes on-chip; **no external RAM** (every `MOVX` is memory-mapped I/O, never a RAM) | code |
| H5 | Non-volatile store | a 1 KB I²C serial EEPROM, bit-banged, holding all 100 presets and the settings (0x000–0x3FF) | code |
| H6 | Audio engine | a **TI TMS57002** audio DSP, driven over a host port on the CPU's external bus; identified from the code (the tests under [DSP programs](#dsp-programs)), not read off the chip. The sibling DSP2024P's chip is a TMS57002 too | code (the part identified from the code, not seen) |
| H7 | Display | a 2½-digit 7-segment LED readout plus two 8-LED L/R level ladders and per-button LEDs, all multiplexed from one segment buffer | code |
| H8 | Panel input | a 10-button key matrix on port P1 and a quadrature data wheel on the two external-interrupt pins | code |
| H9 | MIDI | DIN in/out/thru on a small opto-isolated interface board, on the CPU's UART | code; the board observed |

## The data-line scramble

The EPROM's **data lines D3 and D4 are crossed** between the chip and the CPU, so every byte read straight off
the chip has bits 3 and 4 exchanged; swapping them back gives plain 8051 code (the reset vector then lands on
`MOV SP,#0xD0` and `LCALL` becomes the commonest opcode). The address lines are not crossed. The sibling
DSP2024P has the same scramble [code].

## Chips

| ID | Part | Role | Address | Tag |
|---|---|---|---|---|
| C1 | 8051-family MCU (8032-class) | the host: panel, MIDI, DSP and EEPROM control | — | code |
| C2 | 32 KB EPROM ("REV 1.0a") | the program | code space `0x0000`–`0x7FFF` | code |
| C3 | TI TMS57002 audio DSP | all audio processing; 1M words of DRAM delay memory | external bus, host port at XDATA `0x00`/`0x10`/`0x20` | code (identified from the code, not seen) |
| C4 | 1 KB I²C serial EEPROM | presets and settings | two bit-banged GPIO lines | code |
| C5 | a display latch | segment and strobe outputs | XDATA `0x30` (digit strobe) / `0x31` (segments) | code |

## Memory map

| ID | Space | Range / address | Contents | Tag |
|---|---|---|---|---|
| M1 | code | `0x0000`–`0x7FFF` | the 32 KB program: 8051 code `0x0000`–`0x6376` (the per-effect parameter routines take most of `0x3300` up), **unused `0x6377`–`0x6B1B`** (1,957 bytes, filled with `0x00` rather than `0xFF`, reached by no code), then the DSP programs `0x6B1C`–`0x7FFF` | code |
| M2 | internal RAM | `0x00`–`0xFF` | the only CPU RAM: a 16-byte MIDI receive ring at `0x80`–`0x8F`, working and preset buffers up to `0xB2`–`0xFF`, the stack at `0xD0+`, the display segment buffer at `0x44`–`0x4B` with a blink overlay at `0x4C`–`0x53`, the key latch at `0x12`/`0x13` | code |
| M3 | external (MOVX) | XDATA `0x00` / `0x10` / `0x20` | the DSP host port: `0x00` status (bit 0 read-busy, bit 1 write-ready), `0x10` data, `0x20` command: `0xFE` read a word, `0xEA` write parameter words, `0x62` load coefficients, `0x66` load a program, `0x6F` / `0xEF` end a load | code |
| M4 | external (MOVX) | XDATA `0x30` / `0x31` | the display latch: `0x30` the one-hot digit strobe, `0x31` the segment byte | code |
| M5 | I²C | device at a fixed address | the 1 KB EEPROM: 100 presets and the settings, `0x000`–`0x3FF` | code |

The CPU's A15 line (port P2 bit 7) is used to select the external peripherals (the firmware sets `P2 = 0x80`); it
is not an address line into the 32 KB EPROM [code; inferred].

## Keys

The ten keys are a matrix: a key's code is its row bit (high nibble) plus its column bit (low nibble), latched in
internal RAM `0x12` (current) / `0x13` (new press). Two keys in one row read as the OR of their codes, which is
how the combinations arise [code]:

| ID | Code | Key | ID | Code | Key or combination |
|---|---|---|---|---|---|
| K1 | `0x28` | EFFECT | K8 | `0x41` | ENGINE R |
| K2 | `0x24` | VARIATION | K9 | `0x22` | IN/OUT |
| K3 | `0x18` | EDIT A | K10 | `0x21` | STORE |
| K4 | `0x14` | EDIT B | K11 | `0x43` | ENGINE L + R (couple) |
| K5 | `0x12` | EQ LO | K12 | `0x13` | EQ LO + EQ HI (Mix; held longer, toggles the Mix mode) |
| K6 | `0x11` | EQ HI | K13 | `0x23` | IN/OUT + STORE (held: the MIDI menu) |
| K7 | `0x42` | ENGINE L | K14 | `0x29` | EFFECT + STORE (at power-on: factory reset) |

The keys were named from what each one's handler changes (the effect number, the variation, each Edit and EQ
value, the engine side) and from the combinations the manual documents [code].

## DSP programs

The DSP is loaded over the host port: a coefficient table (256 words of 4 bytes, stored sparse as runs of
`[index, count, data]`, the rest zero) and a program (258 words of 3 bytes). Six effect programs fill the end of
the EPROM [code]:

| ID | Program at | Effects |
|---|---|---|
| D1 | `0x7CFA` | the reverbs (1–9, 12 gated, 13 reverse) |
| D2 | `0x79F4` | 10 delay, 11 echo, 17 pitch, 18 flanger, 19 chorus, 20 tremolo & delay, 30–32 (pitch, flanger or chorus / echo) |
| D3 | `0x76EE` | 16 vocoder |
| D4 | `0x73E8` | 21–29 (an effect with a reverb, in series or split L/R) |
| D5 | `0x70E2` | 14 vocal distortion |
| D6 | `0x6DDC` | 15 rotary speaker |

Three short 64-word programs sit below them: one loaded at boot (`0x6D1C`), one before every effect change
(`0x6C1C`), and one that turns the DSP's memory into a 1 KB buffer during a dump receive (`0x6B1C`) [code].

### Which DSP

The chip was not read by eye. The programs and the traffic identify it as a **TI TMS57002**, tested against
[MAME's TMS57002 core](https://github.com/mamedev/mame/tree/master/src/devices/cpu/tms57002):

| ID | Test | Result | Tag |
|---|---|---|---|
| W1 | host protocol | the TMS57002's exactly: a program load is 3-byte words whose first two are the status registers ST0/ST1 (hence 258 = 2 + 256), a coefficient load is 4-byte words, and a live update is an address byte then 4 bytes (the parameter write) | code |
| W2 | timing | the TMS57002 runs its 256 instructions once per sample: 12 MHz / 256 = 46.875 kHz, the same rate the delay-time arithmetic gives on its own | code |
| W3 | setup | every program block starts with the same ST0/ST1, decoding to a coherent setup: 1M words of DRAM delay memory, room for both 5.1 s delay lines | code |
| W4 | decoding | all 1,536 words of the six effect programs decode as TMS57002 instructions, none unknown | code |
| W5 | cross-check | 148 of the 151 coefficient slots the CPU writes as parameters are read by the matching program (the other three sit behind a computed coefficient pointer), each by the expected instruction: the delay times by `rde` (read delay memory at that address), the feedback amounts by `mac` (multiply-accumulate) | code |

So the parameter addresses below are TMS57002 coefficient-memory slots.

## DSP parameters

Each effect has a routine per panel parameter (variation, Edit A, Edit B, EQ low, EQ high and mix, for the left
and the right engine), found through three per-effect tables in the firmware; each writes fixed DSP parameter
addresses. A parameter word is 4 bytes, most significant first, written after the `0xEA` command and the address
[code]. Decoded so far:

| ID | Effects | Parameter | DSP address | Value | Tag |
|---|---|---|---|---|---|
| DP1 | 10 delay, 11 echo | delay time, left / right (variation + Edit A) | `0x4B` / `0x4C` | the delay length **in samples at 46.875 kHz**: a per-variation base (0 to 210,000 samples) plus Edit A × 234.375 (5 ms), doubled for variations 11–32 (10 ms). The right value also carries `0x40000` | code; the sample rate inferred (12 MHz / 256, which makes every step and range in the manual exact) |
| DP2 | 10 delay, 11 echo | a gain dip around a time change | `0xD2` / `0xD3` | eight steps down and back up, so a change doesn't click | code |
| DP3 | 10 delay / 11 echo | feedback (Edit B), left and right | `0x04`, `0x08` / `0x05`, `0x07` | not decoded | code |
| DP4 | the D2 effects and 15 rotary | EQ low / high, left and right | `0xB4` / `0xB7`, `0xBC` / `0xBF` | not decoded | code |
| DP5 | the D2 effects and 15 rotary | mix, left / right | `0xC8`–`0xC9` / `0xCA`–`0xCB` | two words, faded in steps | code |

One beat of delay at a given tempo is therefore 46875 × 60 / BPM samples [inferred].

## Interrupts

| ID | Vector | Handler | Tag |
|---|---|---|---|
| I1 | reset | sets up the stack, timers, UART and the DSP, then runs the main loop | code |
| I2 | external 0 | the data wheel: a quadrature decode (step on one pin, direction on the other) | code |
| I3 | timer 0 (~1 ms) | multiplexes the 8 display banks and scans the key matrix every ~8 ms | code |
| I4 | serial (UART) | MIDI: transmit from a 4-byte ring, receive with status parsing, channel/message filtering and real-time drop, into the 16-byte ring | code |

## Sources

No schematic or service manual was used; everything here is from the firmware and the board (details in
[sources.md](sources.md)).
