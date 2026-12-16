# Roland TR-8: hardware

The full memory map of the v1.61 application is covered by prior art (see [sources.md](sources.md)); this file is a
summary, since this folder's focus is the MIDI surface.

## Specifications

| ID | Item | Value | Tag |
|---|---|---|---|
| H1 | Main processor | Roland **ESC2** custom chip, an ARMv7-M / Cortex-M3 class core; the main application runs from SDRAM at `0x60000000` | reported; code (run address) |
| H2 | Second processor | a second **ESC2** running the audio DSP (its firmware module carries `BSSESC2` strings) | reported; code (module name) |
| H3 | SDRAM | `IS42S16160D` (32 MB), the main application's working memory | reported |
| H4 | Program flash | `MX25L3206E` SPI NOR, 4 MB — holds the four firmware modules and the user kits/patterns | reported |
| H5 | Sound engine | Roland ACB (Analog Circuit Behavior) modelling of the 808/909 (and 606/707/727 with the 7X7 expansion), run on the second ESC2 | reported |
| H6 | I/O | MIX OUT L/R, two assignable outs, external in, phones; USB (audio + MIDI); 5-pin DIN MIDI IN/OUT | documented |

## Chips

| ID | Part | Role | Address | Tag |
|---|---|---|---|---|
| C1 | Roland ESC2 (×2) | main application CPU and audio-DSP CPU | main app at `0x60000000` | reported; code |
| C2 | IS42S16160D | SDRAM | — | reported |
| C3 | MX25L3206E | 4 MB SPI NOR flash (firmware + user data) | flash image mapped from `0x03000000` | reported |

## Memory map

The application's scatter layout (code at `0x60000000`, fast code copied to internal RAM, the RTOS pool in SDRAM) is
mapped in detail by the prior-art projects. The addresses used in this folder are from the v1.61 application:

| ID | Address | Contents | Tag |
|---|---|---|---|
| M1 | `0x60000000` | main application run base (SDRAM) | code |
| M2 | `0x60007FE6` / `0x60007F62` | SysEx dispatcher / the `00 20 7F` handler | code |
| M3 | `0x600556A0` | Roland model id `00 00 7D` and the parameter-table terminator | code |
| M4 | `0x6007E02C` | the (stubbed) DT1/RQ1 parameter table | code |
| M5 | `0x0100923A` | fast-code reached by a DT1 to a `70 xx xx xx` address | code |

## Sources

Chip identities are from a reported 2015 teardown; the run address and the handler addresses are read from the
v1.61 image. See [sources.md](sources.md). No schematic or service manual was used.
