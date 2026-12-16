# Roland TB-303: file and filesystem formats

The TB-303 has no MIDI, no removable media and no data port, so its stored data never travels anywhere: its
"file format" is the layout of its **battery-backed pattern/track memory**, as the program reads and writes it.
The firmware image is in [boot-and-firmware.md](boot-and-firmware.md). "emulated (MAME 0.289)" is explained in the
[README](README.md).

## Storage

| ID | Medium | Holds | Reached by | Tag |
|---|---|---|---|---|
| S1 | battery RAM: **three** µPD444C 1024×4 static CMOS SRAMs = **3072 nibbles**, battery-backed | the patterns and the track/pattern-group chains | the panel only; at the factory, the hidden service loader ([midi-undocumented.md](midi-undocumented.md) L1–L6) | documented; reported (MAME); code |
| S2 | tape, cartridge, MIDI, any data port | **none** | — | code (no such routine); reported (MAME) |

The SRAMs sit on the CPU's ports, not on a bus: an address is a chip number (port E bits 2,3 → the 4556) plus
A9–A0, and each cell is one nibble ([hardware.md](hardware.md)). The reset does not clear this memory, so patterns
persist across power-off.

## Formats

Read from the code (`sub_010`, `sub_00C`, `$400`, `sub_676`, `sub_689`) with the SRAM decode confirmed in MAME
0.289. There is no filesystem: the pointers address a flat 3072-nibble space.

### The address

The 3072 nibbles form a 12-bit space:

```
address = chip<<10 | PE.b1<<9 | PE.b0<<8 | PF<<4 | PD
```

i.e. PD = A0–A3, PF = A4–A7, port E bits 0/1 = A8/A9, and port E bits 2/3 → the 4556 → one of IC5/IC3/IC4. The
address is **never held in latches** between accesses: the ROM re-drives D/F/E from internal-RAM pointers before
every access. (code; emulated (MAME 0.289))

| ID | Item | Detail | Tag |
|---|---|---|---|
| A1 | PLAY pointer | `{ RAM $2C (A0–3), RAM $2D (A4–7), RAM $25 (port E) }` — the running read cursor | code |
| A2 | EDIT pointer | `{ RAM $14 (A0–3), RAM $15 (A4–7), RAM $13 (port E) }` — the edit cursor | code |
| A3 | Read | `sub_010`: output the address (`OP 0`), then input the nibble on port C (`IP`) | code |
| A4 | Write | `sub_00C` (output the data to port C) + `$400` (the /WE pulse on port I bit 0, then clear the port E chip-select) | code |

### The step

| ID | Item | Detail | Tag |
|---|---|---|---|
| T1 | Two planes | a step is **two nibbles at one low address**, in two planes selected by **port F bit 3 (A7)**. `sub_676` reads the A7 = 1 nibble into W and the A7 = 0 nibble into ACC | code |
| T2 | Rest marker | a value of **15 (`F`)** marks a **rest / empty step** | code |
| T3 | The two planes | the **A7 = 0** plane is the note/pitch value (consumed by `sub_600` via RAM `$07`; a value of 15 is the rest); the **A7 = 1** plane is the per-step flag nibble (RAM `$0B` current, copied to RAM `$0D` for the next step — what slide/portamento uses) | code |
| T4 | Note vs rest | the step reader signals note-vs-rest to its caller by a **return-and-skip**: `RTS` skips the caller's rest branch when a real note is present | code |
| T5 | Stored contents | the Service Notes name a step's stored contents as **Pitch, Value** (gate/time), **Accent** and **Slide** — which confirms the A7 = 1 flag plane carries accent and slide (alongside the octave/range bit read from the code). The exact bit position of accent vs slide within the flag nibble is **inferred** | documented; code; inferred |

### Step advance and length

| ID | Item | Detail | Tag |
|---|---|---|---|
| L1 | Advance | `sub_689`: increment RAM `$2C` (the step), carry into RAM `$2D` (the block/pattern) | code |
| L2 | Shadow swap | a shadow-pointer swap (RAM `$2C`–`$2F` ↔ `$3C`–`$3F`) saves the read cursor around edits | code |
| L3 | Markers | the end/control nibble values compared in the advance are **13 and 14** (their musical meaning is open) | code; inferred |
| L4 | Length | pattern length / bar counting lives in RAM `$35`/`$36` (set 7 / 3 on wrap) and a mod-10 counter in RAM `$12` | code; the musical mapping inferred |

### Key internal-RAM cells

The internal-RAM cells that back the store are listed in [hardware.md](hardware.md) (N1–N14): the scanned
key/switch snapshot (`$00`–`$06`,`$09`), the pitch byte (`$07`), the note base and step-flag cells
(`$0A`/`$0B`/`$0D`), the mode flags (`$0C`/`$0E`/`$0F`), the STATUS/Run-Stop shadow (`$1B`), the scan-slot counter
(`$1C`), the pending mode code (`$1F`), and the PLAY and EDIT pointers.
