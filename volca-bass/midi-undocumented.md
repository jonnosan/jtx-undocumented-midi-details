# Korg volca bass: undocumented MIDI

## Summary

The MIDI implementation chart marks every Transmitted column ✕ and System Exclusive ✕ / ✕. The firmware tells a
different story. Reading the MIDI parser and transmitter out of the 1.02 image gives:

- a complete **MIDI transmitter** — Timing Clock, Start, Stop, Song Position, Active Sensing — feeding the board's
  **unpopulated MIDI OUT** footprint (the transmit line is already routed; see [hardware.md](hardware.md));
- a full **Korg SysEx librarian**, header `F0 42 3<g> 00 01 1F …`, with **dump and load** of all data and of each
  of the eight 256-byte patterns;
- a universal **Identity Reply** and the Korg **Search Device** reply.

Everything here is read from the firmware. Nothing was sent to a unit, so no item is "measured"; the items whose
real-world visibility depends on fitting the MIDI OUT are flagged. A practical consequence: the **load/write side
receives on MIDI IN**, so a host can write patterns and global data into a **stock** unit over MIDI — only the
dumps and replies need the output jack.

## Messages

### Transmit path

A MIDI transmit ring buffer (`0x00001bcc`, running-status aware) feeds the MIDI UART's transmit data register
(`0x400200c4`). The messages it is driven with:

| ID | Message | When | Tag |
|---|---|---|---|
| U1 | `F8` Timing Clock | from the internal-clock generator (`0x0000238c`) | code |
| U2 | `FA` Start, `FC` Stop | sequencer transport | code |
| U3 | `F2` Song Position | sequencer position | code |
| U4 | `FE` Active Sensing | periodic | code |
| U5 | SysEx replies | see below | code |

The receive chart lists none of these as transmitted. They reach the "TxD MIDI" net on the unpopulated MIDI OUT
footprint, so on a stock unit they are generated but not exposed.

### SysEx

The receive parser (`0x00001df8`) accumulates a SysEx message and, on `F7`, dispatches it; replies are built with
a header helper (`0x00001c66` emits `F0 42 3<g> 00 01 1F`, where `g` is the global MIDI channel) and a
payload helper (`0x00001c24`). The device model id inside the Korg frame is `00 01 1F`.

### Command set

| ID | Message in (to MIDI IN) | Effect | Message out |
|---|---|---|---|
| U6 | `F0 7E <ch\|7F> 06 01 F7` | universal Identity Request | Identity Reply `F0 7E <ch> 06 02 42 1F 01 00 00 <ver×4> F7` |
| U7 | `F0 42 50 00 <id> F7` | Korg Search Device request | Search Reply `F0 42 50 01 <ch> <id> <ver> F7` |
| U8 | `… 1F 10 F7` | request all-data dump | `… 1F 40 <data> F7` |
| U9 | `… 1F 1C <n> F7` (n 0–7) | request pattern-`n` dump | `… 1F 4C <n> <data> F7` |
| U10 | `… 1F 40 <data> F7` | **load all data into memory** | ack `… 1F 23 F7` |
| U11 | `… 1F 4C <n> <data> F7` | **load pattern `n` into memory** | ack |
| U12 | (write / save result) | — | `… 1F 26 F7` |

(`…` is the device header `F0 42 3<g> 00 01 1F`. All tags: code.) The command bytes are the exact comparisons in
the parser's state machine; `23` and `26` follow the Korg convention for "data load completed" / "write
completed". The dump data source (`0x00006680`) returns pattern `n` from an eight-slot, 256-byte-per-slot store,
or a separate all-data buffer; the load handler (`0x00006114`) writes received data back into that store.

### What works without the MIDI OUT

The **load** commands (U10, U11) are pure receive: sending them to MIDI IN writes patterns / global data into a
**stock** unit. Only the `23` / `26` acknowledgements are lost without the output jack. Every **dump/reply** (U6–
U9) is transmitted, so reading data back out needs the MIDI OUT fitted. The 256-byte pattern body is **7-bit
packed** on the wire (Korg convention), and its field layout is in [file-formats.md](file-formats.md).

## How it was found

The MIDI receive state machine (`0x00001df8`) was read in full, including the SysEx header-match path that walks
`42 … 50` (search) / `7E … 06 01` (identity) / `42 3<g> 00 01 1F <cmd>` (device), and the `F7` dispatch that
builds each reply. The transmit side was identified from the ring-buffer enqueue (`0x00001bcc`) writing the UART
data register, and the list of status bytes it is called with. The dump/load store geometry (eight × 256 bytes)
came from the data-source helper (`0x00006680`).

## Open questions

- Confirming the transmit surface (U1–U5) and the dump/reply commands (U6–U9) requires a unit with the MIDI OUT
  footprint populated; the load commands (U10, U11) can be exercised on a stock unit via MIDI IN.
- The per-step byte layout of the 256-byte pattern (see [file-formats.md](file-formats.md)).
- Community reports ([Korg Forums](https://web.archive.org/web/20251112224920/http://www.korgforums.com/forum/phpBB3/viewtopic.php?t=106026),
  [Gearspace](https://gearspace.com/board/electronic-music-instruments-and-electronic-music-production/1232112-volca-sample-firmware-hack-11.html))
  describe MIDI-OUT-modded first-generation volcas emitting undocumented SysEx, consistent with
  this surface becoming visible once the output exists. (reported)
