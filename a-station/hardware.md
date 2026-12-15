# A-Station: hardware

No service manual or schematic for the A-Station or K-Station was found (searched 10 Dec 2026). The chips come from
chip photos published by polynominal.com; the addresses from the OS code.

## Specifications

| ID | Item | Value | Tag |
|---|---|---|---|
| H1 | Host CPU | **Hitachi H8/300H**: the reset routine sets a 32-bit stack pointer (a 300H-only instruction). Reported as the **HD6413003F (H8/3003, ROM-less)** | code (family); reported (part) |
| H2 | Sound | a **Motorola DSP56362** | reported |
| H3 | OS storage | flash (Novation's FAQ); the part isn't identified | reported |
| H4 | Voices | 8; 3 oscillators + noise; 12/24 dB low-pass filter; effects; 12-band vocoder; arpeggiator | documented |
| H5 | Audio | stereo line outputs, a mono input (Lo/Hi sensitivity, trim −10 to +20 dB), headphones | documented |
| H6 | Power | 9 V DC, 600 mA | documented |

## Chips

| ID | Part | Role | Address | Tag |
|---|---|---|---|---|
| C1 | H8/3003 | host CPU | on-chip RAM 0xFFFD10–0xFFFF0F | reported (part); code (RAM) |
| C2 | H8 SCI0 | MIDI in | receive interrupt at 0xE7E | code |
| C3 | DSP56362 | sound engine | not traced | reported |

## Memory map

| ID | Address | Contents | Tag |
|---|---|---|---|
| A1 | 0x0000 | vector table: reset → 0x142, every other vector → 0x140 (a bare interrupt return) | code |
| A2 | 0x0100 | image descriptor (holds the length 0xA800) | code |
| A3 | 0x0110 | the name "NOVATION A STATION" | code |
| A4 | 0x0130 | the SysEx header template `00 20 29 01 40 7F 00 00 11 02 00 00` | code |
| A5 | 0x0142– | code, then tables to 0xA800 (CC/NRPN map at 0xA4AE; parser tables at 0x9C9A and 0x9CC4) | code |
| A6 | 0xA800 up | RAM variables | code |
| A7 | 0xFFFD10–0xFFFF0F | on-chip RAM; stack starts at 0xFFFD10; the MIDI ring at 0xFFFD3E | code |

Each entry of the CC/NRPN map at 0xA4AE is a byte offset: 0–127 is a program byte of the current sound (which
the code reaches at 0xA280), 0xA6 and up a global byte (offset − 0xA6) [code].

### MIDI input path

| ID | Step | Detail | Tag |
|---|---|---|---|
| R1 | Interrupt | SCI0 receive (0xE7E) puts bytes into a 256-byte ring at 0xFFFD3E; **clock (F8) is handled in the interrupt itself** (0x1D9A) | code |
| R2 | Parser | the main loop (0x1FAE) feeds a table-driven parser (0x225E): one 6-byte entry per status (handler, data bytes, flags) at 0x9C9A (8x–Ex) and 0x9CC4 (F0–FF) | code |

## Sources

| ID | Source | Used for |
|---|---|---|
| Z1 | OS 2.1.02, decoded and disassembled | every address |
| Z2 | polynominal.com's A-Station chip photos | CPU and DSP parts |
| Z3 | Novation, A-Station User Guide, specifications | H4–H6 |

Details in [sources.md](sources.md).
