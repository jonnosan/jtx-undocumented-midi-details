# Arturia MiniBrute 2S: hardware

No schematic or service manual was used; everything here is read from the firmware image.

## Specifications

| ID | Item | Value | Tag |
|---|---|---|---|
| H1 | CPU | ARM Cortex-M3, STM32F103xC-class | code / inferred |
| H2 | Program memory | ~143 KB of code + rodata in a 256 KB flash, linked at `0x08000000` | code / measured-from-image |
| H3 | RAM | SRAM at `0x20000000`; initial stack pointer `0x2000C000` (≈ 48 KB) | code |
| H4 | Build | release build — no debug symbols, asserts or source paths | code |
| H5 | Image serves | both the MiniBrute 2 and the 2S (both product strings present; variant selected at runtime) | code |

The MCU family is inferred from the SRAM size and the set of STM32F1 peripheral base addresses referenced by the
code (below); no part number is printed in the image.

## Chips

Peripheral blocks by the base addresses the code references (no part is named in the image).

| ID | Part / block | Role | Address | Tag |
|---|---|---|---|---|
| C1 | USB full-speed device | class-compliant USB-MIDI | `0x40005C00` (USB code near `0x080093BC`) | code |
| C2 | FLASH interface | self-program (see boot-and-firmware) | `0x40022000` | code |
| C3 | RCC | clocks | `0x40021000` | code |
| C4 | GPIO ports | panel I/O, CS lines | `0x40010C00` (B), `0x40011000` (C), `0x40011400` (D) | code |
| C5 | USART1 | 5-pin DIN MIDI | `0x40013800` | code |
| C6 | ADC1 / ADC2 (+DMA) | pad-pressure / analog reads (`0x0800837C`) | `0x40012400` / `0x40012800` | code |
| C7 | EXTI | encoder / button edge interrupts | `0x40010400` | code |
| C8 | SPI1 / SPI2 | external serial sinks — the CV DAC and the LED shift register (which is which not disambiguated) | `0x40013000` / `0x40003800` | code / inferred |

## Memory map

Flash, base `0x08000000` (how each address was found: the firmware image).

| ID | Address | Contents | Tag |
|---|---|---|---|
| M1 | `0x08000000` | Cortex-M3 vector table (SP `0x2000C000`, reset `0x0800DD2D`, default handler `0x0800DD75`) | code |
| M2 | `0x0800C5C4` | the MCC SysEx command handler (installed at the parser object's `+0x7C`) | code |
| M3 | `0x0801DAC0` | second per-port SysEx handler (wide / 16-bit value writes; realtime/transport) | code |
| M4 | `0x0800D0AA` | SysEx receive state machine + dispatch (jump table `0x0800D0BE`; finalise `0x0800D012`; value-width table `0x0800D048`; reply header `0x0800D8F0`, serializer `0x0800D91C`; byte parser `0x0800DC62`) | code |
| M5 | `0x0800DAC0` / `0x0800DA90` / `0x0800DB3E` | universal-SysEx identity reply builder / header / TX pump | code |
| M6 | `0x0800BF06` | MIDI note-in handler (into the voice stack via `0x0800BE9E`) | code |
| M7 | `0x0800BBC6` / `0x0800BBD0` | LED-bank painter (physical-id indexed via a table at `0x0800BD6C`) | code |
| M8 | `0x08006A8A` | settings-defaults constructor (control-id == byte offset) | code |
| M9 | `0x080021BC` | FLASH unlock KEY1 `0x45670123` (self-program; not reachable from SysEx) | code |
| M10 | `0x080072E2`–`0x080082B0` | EXTI ISR cluster = the encoder/button panel-input path | code |
| M11 | `0x0801F8B8` / `0x0801F8C8` / `0x0801F8D8` | pad-velocity curves (linear / log / anti-log) | code |
| M12 | `0x080221C0` region | pitch-CV table `0x8000·2^(n/12)` and the pad/LED column masks | measured-from-image |
| M13 | `0x0801F7EC` | the value-label table (quantise, arp modes, sync types, bank labels, and a trailing factory-content enum at `0x0801F858`) | code |
| M14 | `0x0801F0E6` | the vestigial `Rst CalbV` string (unreferenced) | code |
| M15 | `0x080223E6` | USB device descriptor (idVendor `0x1C75` and idProduct `0x0404` at `0x080223EE`, bcdDevice `0x0200`); product-name template at `0x08022400` | code |
| M16 | end of code/rodata ~`0x080225AA` → `0xFF` fill → trailer; flash end `0x080230D6` | — | measured-from-image |

## Sources

No schematic or service manual; addresses are from the firmware image. See [sources.md](sources.md).
