# Novation Drum Station: hardware

No schematic or service manual is public. The chip list and the CPU's data-space map below are how
[MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp) models the board; that driver marks the clocks and the DAC wiring as unverified, and its source calls the CPU
"custom silkscreen", so the part number is MAME's identification. Chip markings and the program-space layout were
read from one opened unit and its program ROM.

## Specifications

| ID | Item | Value | Tag |
|---|---|---|---|
| P1 | Main CPU | Panasonic MN1880 family (MAME models an MN1880023), 8 MHz (clock unconfirmed) | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |
| P2 | DSP | Analog Devices ADSP-2181, run at 32 MHz (twice a 16 MHz clock input, unverified) | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)); the ADSP-2181 also reported by [polynominal.com](https://www.polynominal.com/novation-drum-station/index.html) |
| P3 | Program memory | 32 KB ROM at CPU program addresses `0x0000`–`0x7FFF` | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |
| P4 | Sample memory | 512 KB ROM, read by the DSP over its byte-memory DMA | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |
| P5 | User memory | Atmel AT28C64 parallel EEPROM (8 KB) in MAME; a **Microchip 28C17AF parallel EEPROM (2 KB)** on the 1.3 unit we opened, which matches the 2 KB MAME maps | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)); measured (20 Dec 2026, chip marking) |
| P6 | Sound | analogue drums modelled in the DSP ("Analogue Sound Modelling"); rim shot, clap, cowbell, 909 cymbals, maracas and claves are samples; 8 voices | documented |
| P7 | Outputs | stereo pair, six individual mono outs, headphones; DIN Sync out | documented |
| P8 | MIDI | IN, OUT, THRU, on the CPU's own serial port | documented (ports); reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) (the CPU's UART) |
| P9 | Power | 9 V DC, 500 mA, centre positive | documented |

## Chips

| ID | Part | Role | Address | Tag |
|---|---|---|---|---|
| C1 | MN1880-family CPU | main controller: panel, MIDI, loading the DSP | — | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |
| C2 | ADSP-2181 | sound engine. Its program and data memory are its own internal RAM (16 K words each); the CPU loads them over the DSP's IDMA port | CPU data `0x8000`/`0x8800` | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |
| C3 | Program ROM `u15` | 32 KB; on our unit a socketed 28-pin EPROM labelled "DRUM V1.3" | CPU program `0x0000`–`0x7FFF` | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)); measured (20 Dec 2026, label and read) |
| C4 | Sample ROM `u28` | 512 KB; on our unit a socketed 32-pin AMD 27C040-class EPROM labelled "DRUM V1.3" | DSP byte memory | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)); measured (20 Dec 2026, label and read) |
| C5 | AT28C64 (MAME); 28C17AF, 2 KB (our unit) | user programs and settings | CPU data `0xB000`–`0xB7FF` (2 KB) | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)); measured (20 Dec 2026, chip marking) |
| C6 | AD1859 × 4 | stereo DACs: one for the stereo mix, three for the six individual outputs; fed from the DSP's two serial ports, with DSP flag pins choosing the DAC | — | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |
| C7 | three 8-way analogue multiplexers | the 24 knobs into the CPU's ADC, chosen by the control latch | — | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |

## Memory map

The CPU's data space, as MAME's driver maps it (found by the driver's authors; not from a schematic):

| ID | Address | Contents | Tag |
|---|---|---|---|
| A1 | `0x8000` | write: IDMA high byte latch | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |
| A2 | `0x8800` | write: IDMA low byte; with the control latch's top two bits `00` it writes a DSP data word, with `11` it sets the IDMA address | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |
| A3 | `0x9000` | write: control latch: bits 0–2 the knob channel, bits 3–5 the multiplexer enables (active low), bits 6–7 the IDMA mode | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |
| A4 | `0x9800` | write: row select: bits 0–3 the switch rows, bits 4–7 the key rows (active low) | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |
| A5 | `0xA000` | write: the eight LEDs (active low) | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |
| A6 | `0xA800` | write: 7-segment segments; CPU port 3 bit 5 picks the digit | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |
| A7 | `0xB000`–`0xB7FF` | the EEPROM | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |
| A8 | `0xB800` | written, purpose unknown (MAME's guess: a watchdog) | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |

CPU ports: keys on port 9 (four rows: digits 0–9, the −/COMPARE/SAVE TYPE and +/WRITE/SAVE buttons, MODE, and the
two kit buttons), switches on port 8 (each section's Select switch and the WRITE switch), AUDITION on port 2 (reported
([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp))).

## Program space — no MMU, the ROM repeats

MAME builds this CPU as an **MN1880023 with the MMU disabled**, so the program space is a **flat 16-bit space**
and the register file at data `0x00`–`0x5F` is ordinary registers, not bank registers (the start-up writes to
`0x40`/`0x44` are plain register init, not banking). There is one 32 KB program ROM. The start-up unconditionally
calls routines at `0xE050`, `0xE80D` and `0xD259` — above the 32 KB — so **A15 is not decoded and the ROM repeats
into `0x8000`–`0xFFFF`**: a fetch of `ADDR` reads image offset `ADDR & 0x7FFF`. Thus `0xE050`/`0xE80D`/`0xD259`
are the same bytes as `0x6050`/`0x680D`/`0x5259` (the last is a clean subroutine, which is the check). Reading the
program depends on this mirror (code; the mirror itself inferred from the flat no-MMU space, the single ROM and the
calls resolving to real code).

### Program-space landmarks (code, 20 Dec 2026)

| ID | Address | What |
|---|---|---|
| G1 | `0x0000`–`0x003F` | interrupt/reset vector table (big-endian words, two CPU contexts); reset → `0x0EC0` |
| G2 | `0x0EC0` | reset start-up: stack, RAM clear, device init, then the AUDITION power-on test |
| G3 | `0x3252` | UART-receive interrupt (MIDI in): byte at data `0x1B` → 32-byte ring buffer at data `0x0200` |
| G4 | `0x2E33` | System Real-Time handler (`0xF8`–`0xFF`), called from the receive interrupt |
| G5 | `0x3289` | MIDI running-status parser (status/data-1/data-2 kept in data `0x77`/`0x78`/`0x79`) |
| G6 | `0x58E8`–`0x59E7` | SysEx handler; `0x58B5` transmits the single-program dump, `0x5880` the bulk dump; `0x4C58` sends one MIDI byte |
| G7 | `0x0DB3` | display multiplex: segment patterns from data `0x3702`/`0x3802`, digit select and LEDs at data `0x00A0` |

Interrupts vector through the big-endian word at `0x0004 + 2n` for level n (second context at `+0x20`); the MIDI
receive is level 9 (vector `0x0016` → `0x3252`).

## Sources

The MAME driver source and the owner's manual (details in [sources.md](sources.md)). No schematic, parts list or
service manual was available.
