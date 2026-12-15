# Alesis QuadraVerb Plus: hardware

No schematic or service manual was available. Everything here was read off line from the Plus OS EPROM in Ghidra's
8051 module.

## Specifications

| ID | Item | Value | Tag |
|---|---|---|---|
| H1 | CPU | an Intel MCS-51 (8051/8031-class) MCU | code |
| H2 | Program memory | a 64 KB EPROM (a 27C512) holding the whole 8051 code space. Reset at `0x0000` is `LJMP 0x11B9`; about 412 functions were recovered | code |
| H3 | Build | not a debug build: no readable strings (the display text is packed) | code |
| H4 | Sound engine | the Alesis reverb/effects DSP, a memory-mapped peripheral in the 8051's external data space that the MCU writes coefficients to (see Memory map). Consistent with the original QuadraVerb's custom gate-array DSP + RAM; the service-level detail would need the schematic, which is not held | code; inferred |
| H5 | MIDI I/O | MIDI is on the 8051's serial port; the receive path feeds the status-byte dispatcher | code |

## Chips

| ID | Part | Role | Address / bus | Tag |
|---|---|---|---|---|
| C1 | 27C512 EPROM | the Plus OS: the whole 8051 code space, socketed | 8051 code space `0x0000`–`0xFFFF` | code |
| C2 | Intel MCS-51 (8051/8031-class) MCU | runs the OS; MIDI on its serial port; drives the DSP and the display | — | code |
| C3 | Alesis reverb/effects DSP + its RAM | the effects engine and the program/parameter store, as a memory-mapped peripheral | 8051 external data space, `0xF000`+ (e.g. `0xFFE2`), via MOVX | code; inferred |

## Memory map

The 8051 has two separate address spaces: the 64 KB code space (the EPROM) and the external data space (the DSP and
its RAM). The addresses below were read from the v2.03 code.

| ID | Space | Address | Contents | Tag |
|---|---|---|---|---|
| A1 | code | `0x0000` | reset vector: `LJMP 0x11B9` into the OS entry | code |
| A2 | code | `0x0000`–`0xFFFF` | the whole 64 KB EPROM (program and tables); the display text is packed, not plain strings | code |
| A3 | code | `0x6E00` (around) | the MIDI status-byte dispatcher | code |
| A4 | code | `0x6A90` | the Note On handler | code |
| A5 | external data | `0xF000`+ (e.g. `0xFFE2`) | the reverb/effects DSP and the program/parameter store, written by MOVX from 428 sites in the code | code |

## Sources

No schematic or service manual. The firmware build and the manuals used are in [sources.md](sources.md).
