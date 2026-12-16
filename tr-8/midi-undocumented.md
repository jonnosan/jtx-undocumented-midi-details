# Roland TR-8: undocumented MIDI

The TR-8's MIDI implementation chart marks SysEx **not transmitted and not received**. The v1.61 firmware has a
SysEx receive path all the same. This file describes that path as read from the v1.61 image. **Nothing here was
tried on a unit in this work**; items confirmed on hardware by the prior-art projects are tagged *reported*.

## Summary

A SysEx dispatcher (`FUN_60007FE6`) collects an incoming message and tries three handlers in order [code]:

1. an undocumented **`F0 00 20 7F 20 7F cc …`** control handler;
2. the **Universal Identity Request**, to which the TR-8 replies with its identity;
3. a **Roland DT1/RQ1** address protocol that is present but stubbed, with one live address range that reaches
   developer fast-code.

So the device both **answers** SysEx (the identity reply) and **accepts** undocumented control SysEx — neither of
which the chart admits. The TR-8 also echoes what it receives back out of MIDI OUT [reported].

## Messages

### SysEx receive dispatch

| ID | Incoming | Handler | What it is | Tag |
|---|---|---|---|---|
| U1 | `F0 00 20 7F 20 7F cc …` | `FUN_60007F62` | undocumented control/sync handler (below) | code |
| U2 | `F0 7E 7F 06 01 F7` (device `7F` or `10`) | identity | Universal Identity Request → reply (below) | code; reported |
| U3 | `F0 41 10 00 00 7D cmd … sum F7` | Roland DT1/RQ1 | address get/set, stubbed except one range (below) | code |

### The identity reply (U2)

| ID | Item | Value | Tag |
|---|---|---|---|
| E1 | Request | `F0 7E 7F 06 01 F7` (the Universal Non-Realtime Identity Request; device id `7F` or `10`) | code |
| E2 | Reply | `F0 7E 10 06 02 41 7D 02 00 00 00 03 01 00 F7` | code |
| E3 | Fields | manufacturer `41` (Roland), device family `7D 02`, family member / model `00 00`, version `00 03 01 00` | code |
| E4 | How built | the reply is a fixed 15-byte template in the image, with one byte overwritten to `0x7D` before sending | code |
| E5 | Confirmed | the same reply was observed on a real unit (stock v1.61) by prior art | reported |

So the TR-8 **does** respond to a standard Identity Request, despite the chart's "SysEx: ✕".

### The `00 20 7F` control handler (U1)

| ID | Item | Value | Tag |
|---|---|---|---|
| C1 | Header required | message bytes 1–3 must be `00 20 7F` (verified by the handler's compares); the body continues `20 7F cc …` to `F7` | code |
| C2 | Structure | the handler scans the message to its `F7`, computes a length, and dispatches on the tail bytes to three sub-handlers | code |
| C3 | Behaviour | the sub-handlers set/clear internal flags and touch the tempo/transport path, then the handler sets a status bit; it reads like a **host control/sync protocol** | code; inferred |
| C4 | Status | the per-byte meaning of `cc` and the tail is **not yet decoded**, and the handler was **not tried on a unit** | code; open |
| C5 | Not the community control | the public AIRA "control" work (Max for Live devices) drives the TR-8 with ordinary **CC**, not this SysEx; this handler is not documented anywhere found | reported |

### The Roland DT1/RQ1 protocol (U3)

| ID | Item | Value | Tag |
|---|---|---|---|
| R1 | Frame | `F0 41 10 00 00 7D cmd a3 a2 a1 a0 … sum F7`, Roland's model id `00 00 7D` and checksum | code |
| R2 | Commands | `cmd` `0x11` = RQ1 (request), `0x12` = DT1 (set) | code |
| R3 | Parameter table | the address→handler table holds only **dummy entries** (a getter that returns 0), so the normal address protocol does nothing | code |
| R4 | The live exception | a DT1 to an address beginning `70` (up to 0x800 bytes) is routed to fast-code at `0x0100923A`, not through the dummy table — an apparent **developer write path into another processor's memory** | code |
| R5 | Risk | what `0x0100923A` does is **unread**; this range writes somewhere the rest of the protocol is stubbed out of. Treat it as **dangerous until proven otherwise**; do not send it to a unit | code; inferred |

## How it was found

- The v1.61 application was extracted from `TR8_UPD.BIN` (LZSS, byte-sum verified) and disassembled as ARM Thumb-2
  at its run address `0x60000000` [code].
- The dispatcher `FUN_60007FE6` calls `FUN_60007F62` first, then the identity handler, then the Roland handler; the
  branch bytes above were read from that dispatch [code].
- `FUN_60007F62` compares message bytes 1–3 against `00`, `0x20`, `0x7F` and only then proceeds — which is how the
  `00 20 7F` header was pinned [code].
- The identity reply template (15 bytes) was read directly from the image, as was the single store that forces its
  model-family byte to `0x7D` before transmission [code].
- The Roland handler checks `cmd` `0x11`/`0x12` against model id `00 00 7D`, walks a 16-byte-entry parameter table
  terminated by `FF FF FF FF`, finds only dummy set/get entries, and special-cases a leading address byte `0x70`
  into fast-code [code].

## Open questions

| ID | Question |
|---|---|
| Q1 | Decode the three `00 20 7F` sub-handlers: what `cc` and the tail select, and confirm the host-sync reading |
| Q2 | Read what the DT1 `70 xx xx xx` path (`0x0100923A`) writes, off line, before anything is ever sent to a unit |
| Q3 | On a unit: confirm the Identity Reply, and read the installed firmware version (it may not be v1.61) |
| Q4 | Whether any stock SysEx reads the display or injects a panel key (the *remote-panel* pair); none found yet |
