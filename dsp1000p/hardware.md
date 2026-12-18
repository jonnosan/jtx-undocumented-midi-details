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
| H6 | Audio engine | a separate DSP, driven over a host port on the CPU's external bus; not identified on this unit (the sibling DSP2024P uses a TI TMS57002) | code (the host-port protocol); the part inferred |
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
| C3 | the audio DSP | all audio processing | external bus, host port at XDATA `0x00`/`0x10`/`0x20` | code; the part not identified |
| C4 | 1 KB I²C serial EEPROM | presets and settings | two bit-banged GPIO lines | code |
| C5 | a display latch | segment and strobe outputs | XDATA `0x30` (digit strobe) / `0x31` (segments) | code |

## Memory map

| ID | Space | Range / address | Contents | Tag |
|---|---|---|---|---|
| M1 | code | `0x0000`–`0x7FFF` | the 32 KB program: 8051 code to about `0x62EA`, then the DSP's microcode/coefficient tables up to `0x7FFF`. The image is full (no erased bytes) | code |
| M2 | internal RAM | `0x00`–`0xFF` | the only CPU RAM: a 16-byte MIDI receive ring at `0x80`–`0x8F`, working and preset buffers up to `0xB2`–`0xFF`, the stack at `0xD0+`, the display segment buffer at `0x44`–`0x4B` with a blink overlay at `0x4C`–`0x53`, the key latch at `0x12`/`0x13` | code |
| M3 | external (MOVX) | XDATA `0x00` / `0x10` / `0x20` | the DSP host port: `0x00` status (bit 0 read-busy, bit 1 write-ready), `0x10` data, `0x20` command (`0xFE` set up a read, `0xEA` set up a write) | code |
| M4 | external (MOVX) | XDATA `0x30` / `0x31` | the display latch: `0x30` the one-hot digit strobe, `0x31` the segment byte | code |
| M5 | I²C | device at a fixed address | the 1 KB EEPROM: 100 presets and the settings, `0x000`–`0x3FF` | code |

The CPU's A15 line (port P2 bit 7) is used to select the external peripherals (the firmware sets `P2 = 0x80`); it
is not an address line into the 32 KB EPROM [code; inferred].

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
