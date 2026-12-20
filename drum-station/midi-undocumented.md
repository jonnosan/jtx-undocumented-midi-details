# Novation Drum Station: undocumented MIDI

Read from the v1.3 program with a recursive-descent disassembly over
[MAME's MN1880 decoder](https://github.com/mamedev/mame/blob/master/src/devices/cpu/mn1880/mn1880d.cpp). About a
third of the 32 KB program is reached that way; the rest is data tables, the ADSP-2181 download image, and code
reached only through jump tables not yet followed. Addresses are program addresses (physical = logical AND
`0x7FFF`, since the ROM repeats across the top half — see [hardware.md](hardware.md)). Data addresses are the
CPU's internal/RAM space.

## Summary

- MIDI in is handled by a UART-receive interrupt that fills a 32-byte ring buffer; a running-status parser
  consumes it (code).
- SysEx uses Novation's manufacturer ID `00 20 29` after a fixed `F0 00 20 29 02 01 <command>` header, and a
  nibble-split payload (each image byte sent as two MIDI bytes, high nibble first). Two commands are read from the
  code: `0x22` (single-program dump) and `0x11` (bulk dump); both can be received and transmitted (code).
- Against the usual targets, within the code reached: **test/service mode** — none found; **screen read** — none
  (the display is two 7-segment digits and eight LEDs, multiplexed from RAM); **button-press inject** — none. A
  jump table not yet followed could hide a service entry (inferred).

## Messages

### MIDI receive path (code)

| ID | Item | What | Tag |
|---|---|---|---|
| R1 | Receive interrupt | the UART-receive ISR reads the incoming byte and, if it is `<= 0xF7`, stores it in a **32-byte ring buffer** (separate write and read pointers, power-of-two wrap, an overflow flag) | code (20 Dec 2026) |
| R2 | Real-time bypass | bytes `> 0xF7` (System Real-Time, `0xF8`–`0xFF`) are **not buffered**: they are dispatched immediately from the ISR, so clock and start/stop are handled even inside a SysEx stream | code (20 Dec 2026) |
| R3 | Parser | the main loop pulls one byte at a time and runs a **running-status** state machine: a status byte is saved; a flag selects one or two following data bytes (one for `0xC0`–`0xDF`, two otherwise); a completed message raises a "ready" flag | code (20 Dec 2026) |
| R4 | Note to voice | a Note-On is mapped through a small RAM table and a ROM table to pick the drum voice (the percussion map) | code (20 Dec 2026) |

### SysEx handler (code)

A state machine consumes the SysEx bytes two at a time and checks a fixed header before any command byte:

| ID | Header bytes | Meaning | Tag |
|---|---|---|---|
| H1 | `F0` | start of SysEx | documented (MIDI) |
| H2 | `00 20 29` | Novation's manufacturer ID | code (checked byte-by-byte) |
| H3 | `02 01` | fixed bytes after the ID (a model / protocol pair); any other value makes the handler ignore the message | code (20 Dec 2026) |
| H4 | `<command>` | the command byte (below) | code (20 Dec 2026) |

Anything that fails a header check puts the handler into an "ignore until EOX" state (code).

#### Commands

| ID | Command | Direction | Payload | Notes | Tag |
|---|---|---|---|---|---|
| U1 | `0x22` | received **and** sent | **140 data bytes**, nibble-split → a 288-byte wire message (`F0 00 20 29 02 01 22` + 140×2 nibble bytes + `F7`). This is exactly the one published dump. | a single program. On receive it lands in a RAM buffer; the program number is range-checked against 25 (`0x19`) before it is stored | code (20 Dec 2026) |
| U2 | `0x11` | received **and** sent | **2048 data bytes**, nibble-split | a bulk / all-programs dump (the manual's "SA" save type carries the MIDI channels too) | code (20 Dec 2026) |

Both commands have a transmit routine as well as a receive path, so the unit **replies** with the same format
(code). A separate **dump-request** command — a short message that makes the unit send without first receiving —
most likely exists (the transmit routines must be reached somehow), but they are reached through a jump table the
disassembly does not follow yet, so its command byte is **not pinned** (inferred).

#### Nibble split (code)

Each image byte is carried as **two MIDI bytes, high nibble first**, each in the range `0x00`–`0x0F`. The handler
rebuilds a byte by swapping the nibbles of the first and OR-ing the second (`xch4` then `or`), which is why every
payload byte of a dump file is `0x00`–`0x0F`. The layout is in [file-formats.md](file-formats.md).

## How it was found

By disassembling the v1.3 program ROM (read from one unit's EPROM) from its interrupt and reset vectors with a
recursive-descent pass over MAME's MN1880 decoder, following calls and branches so data between routines does not
throw the listing out of step. Nothing was sent to a unit.

## Open questions

| ID | Question |
|---|---|
| Q1 | The exact command byte of a **dump request** (the transmit routines are reached through a jump table not yet followed) |
| Q2 | Any further SysEx commands hiding behind the same jump table, and whether a test or service mode is among them |
| Q3 | The byte layout inside the 140-byte program and the 2048-byte bulk dump |
| Q4 | What the AUDITION power-on branch puts on the display (it writes the version-tracking bytes; see [boot-and-firmware.md](boot-and-firmware.md)) |
| Q5 | What the receive path does with the System Real-Time bytes it dispatches immediately (clock / start / stop), given the unit has no sequencer |
