# Korg volca bass: hardware

The CPU, memory map and peripheral addresses are read from the firmware image. The main part number, the hidden
MIDI OUT footprint and the sync input circuit are from the service manual.

## Specifications

| ID | Item | Value | Tag |
|---|---|---|---|
| H1 | CPU core | ARM Cortex-M3 (Thumb-2; distinct MemManage/BusFault/UsageFault vectors) | code |
| H2 | Microcontroller | Korg house-marked part `XV09211YNPV25U` (~100-pin); 10.000 MHz crystal | documented (service manual) |
| H3 | Program memory | flat image at flash base `0x0`; ~53 KB used (code `0x0`–~`0xB748`, data to `0xD081`) | code / measured-from-image |
| H4 | RAM | SRAM at `0x20000000`; initial stack pointer `0x20002000` (≈ 8 KB) | code |
| H5 | Build | release build — no debug symbols, asserts or source paths | code |
| H6 | MIDI | MIDI IN populated; a **MIDI OUT footprint is present but unpopulated**, with the transmit line routed to the MCU | documented (service manual) |

## Chips

| ID | Part / block | Role | Tag |
|---|---|---|---|
| C1 | MIDI UART | base `0x40020000`; transmit data register `0x400200c4`; receive via interrupt into a ring buffer | code |
| C2 | NVIC | interrupt controller at `0xE000E100` (transmit path enables through it) | code |
| C3 | SYNC IN comparator | the SYNC IN jack feeds a transistor comparator that produces a digital edge ("SYNC FALL") into the MCU — an edge/timing input, not an audio ADC | documented (service manual) |
| C4 | MIDI OUT footprint | an unpopulated 5-pin DIN output with the MCU transmit line ("TxD MIDI") already routed | documented (service manual) |

The SYNC IN comparator (C3) is the hardware reason the firmware update rides SYNC IN: the loader reads pulse
*edges*, not audio samples. See [boot-and-firmware.md](boot-and-firmware.md).

## Memory map

Flash based at `0x0`; SRAM at `0x20000000`. Addresses were found by reading the image.

| ID | Address | Contents | Tag |
|---|---|---|---|
| M1 | `0x0` | Cortex-M3 vector table (SP `0x20002000`, reset `0x10d`, default fault handler `0x15b`, 11 external IRQs used) | code |
| M2 | `0x40020000` / `0x400200c4` | MIDI UART base / transmit data register | code |
| M3 | `0x0000266c` / `0x000026cc` | the two SYNC-IN edge interrupt handlers (SYNC rise / fall), sharing a mode byte at the sync state struct `0x20000450` | code |
| M4 | `0x0000a4a6` | reads the free-running timer used to time SYNC-IN edges | code |
| M5 | `0x00001bcc` | MIDI transmit ring-buffer enqueue → UART | code |
| M6 | `0x00001df8` | MIDI receive parser (channel messages, real-time, SysEx) | code |
| M7 | `0x0000369c` | in-app firmware-update (audio-over-SYNC-IN) receiver | code |
| M8 | `0x000097cc` | the SYNC-jack factory self-test | code |
| M9 | `0x200012b4` | eight 256-byte pattern slots in RAM; working/serialized pattern at `0x20001ab4`; live edit struct at `0x200008bc` | code |
| M10 | `0x0000a4e2` | the flash block-write primitive (indirect, via a pointer), used by the updater to write to flash `0x10000` | code |

## Sources

The firmware image (addresses) and the volca bass service manual (part, 10 MHz crystal, the SYNC comparator and
the hidden MIDI OUT footprint). See [sources.md](sources.md).
