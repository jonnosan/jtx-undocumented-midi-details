# Korg volca bass: file and filesystem formats

The volca bass has no removable media. The one stored-data format is the **pattern/sequence**, which moves over
MIDI as the Korg SysEx dump/load described in [midi-undocumented.md](midi-undocumented.md). No public decode of
this format exists; what follows is the container, read from the firmware. The per-step byte layout is not yet
pinned.

## Storage

| ID | Item | Value | Tag |
|---|---|---|---|
| F1 | Pattern slots | eight, 256 bytes each, in RAM at `0x200012b4` (slot `n` at `0x200012b4 + n*0x100`) | code |
| F2 | Working / serialized pattern | 256 bytes at `0x20001ab4` — the buffer the SysEx "current / all-data" dump sends and the load fills | code |
| F3 | Live edit struct | a separate working copy at `0x200008bc`; selecting a pattern copies a slot into the working buffer, saving copies it back | code |

On the wire the 256-byte body is **7-bit packed** (Korg convention), so the `1F 4C <n>` / `1F 40` payloads are
the packed form of these 256 bytes.

## Formats

Read from the save routine, which writes the group byte and the three active-step bitmaps, then copies the whole
256-byte buffer to the slot.

| ID | Offset | Field | Tag |
|---|---|---|---|
| F4 | `0x07` | VCO group mode (0 = three separate sequences, 1 = VCO 1+2 together / VCO 3 separate, 2 = all together) | code |
| F5 | `0x12`–`0x13` | sub-sequence 0 active-step bitmap (16 bits) | code |
| F6 | `0x14`–`0x51` | sub-sequence 0 step data (16 steps) | inferred |
| F7 | `0x52`–`0x53` | sub-sequence 1 active-step bitmap | code |
| F8 | `0x54`–`0x91` | sub-sequence 1 step data | inferred |
| F9 | `0x92`–`0x93` | sub-sequence 2 active-step bitmap | code |
| F10 | `0x94`–`0xD1` | sub-sequence 2 step data | inferred |
| F11 | `0xD2`–`0xFF` | remaining (globals / unused) | not traced |

So a pattern holds **up to three independent 16-step sub-sequences**, one per VCO group (the VCO-grouping feature
that splits the three oscillators into separate sequences), each a 64-byte block led by its active-step bitmap.

### What is not yet decoded

The per-step byte layout inside each 64-byte block — which bytes are the note, the slide flag, and the gate — is
not pinned (it is reached through the sequencer's deferred step-play path, not the live note handlers). The
`0xD2`–`0xFF` tail is untraced. Completing these would give a full read/write pattern format.
