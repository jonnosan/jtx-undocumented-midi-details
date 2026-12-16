# Roland TR-606: file and filesystem formats

The firmware image is in [boot-and-firmware.md](boot-and-firmware.md). The TR-606 has no MIDI and no data port, so
its stored data never travels anywhere: this file is the model of the battery RAM as the program reads and writes
it. Read from the code; the address decomposition is **inferred** by analogy to the TR-808, while the slot→voice
map is **documented** by the TR-606 Service Notes.

## Storage

| ID | Medium | Holds | Reached by | Tag |
|---|---|---|---|---|
| S1 | battery RAM: 2 × µPD444C 1K × 4 static CMOS (IC7, IC8; 2,048 nibbles), battery-backed | the 32 patterns and 8 songs, with their step counts, pre-scale and part parameters | the panel only; at the factory, the hidden RAM loader ([midi-undocumented.md](midi-undocumented.md) L1–L7) | documented; code |
| S2 | tape, cartridge, data port | **none** | — | documented; code (no such routine) |

The SRAMs sit on the CPU's ports, not on a bus: an address is a chip-enable (PE bits 2–3) plus A9–A0, and each
cell is one nibble ([hardware.md](hardware.md)). The live address is the three internal-RAM cells `$1A` / `$1B` /
`$1C`, driven out by `sub_624`; a read is `sub_004`, a write is `sub_00C` + `sub_00E` (code).

## Formats

Read from the code (`sub_624`, `sub_004`, `sub_00C`/`sub_00E`, the step-write toggle `$3D1`–`$3E5`, `sub_59F`).
No filesystem: fixed addresses. The decomposition of the address into fields is **inferred** by analogy to the
TR-808; a 606 service note or a unit would confirm it.

### Address fields

| ID | Field | Address lines | Cell / port | Meaning | Tag |
|---|---|---|---|---|---|
| R1 | step 0–15 | A0–A3 | `$1B` (→ port D) | zeroed at pattern start, `INM` per advance | code |
| R2 | pattern | A4–A7 | `$1A` (→ port F) | copied from the playing-pattern cell `$2A` | code |
| R3 | part | A8 | PE bit 0 | 1st / 2nd part | code; inferred (808 analogy) |
| R4 | variation | A9 | PE bit 1 | A / B variation | code; inferred (808 analogy) |
| R5 | chip-enable | — | PE bits 2, 3 | selects one of the two µPD444C SRAMs | code |

### A step

One step is **2 nibbles (8 bits) = 7 voices + accent**. The step-write toggle (`$3D1`–`$3E5`) builds a one-hot
mask from the instrument-code cell `$06` bits 0–1 (00 → 8, 01 → 2, 10 → 4, 11 → 1), exclusive-ors it into the
stored nibble, and selects the SRAM from the same code's bits 2–3. So two chips × four bit-positions = 8 slots per
step. The slot→voice identity is **documented** by the service notes' INSTRUMENT-DATA labelling: **port D bits 0–3
= CH, OH, CY, HT** and **port F bits 0–3 = LT, SD, BD, AC** (accent). So a step's eight on/off bits are CH OH CY HT
(the port-D nibble) and LT SD BD AC (the port-F nibble), matching the one-hot write at `$3D1`–`$3E5` (documented;
code).

16 steps × 16 pattern slots × 4 (part × variation) × 2 chips = **2,048 nibbles**, exactly the two SRAMs. How this
reconciles with the manual's **32 patterns and 8 songs** is open (code; inferred).

### Per-pattern parameter block

A per-pattern block sits at a fixed region, addressed with port F = 12 and port F = 13 and the pattern number as
the index: `sub_59F` reads four nibbles — step counts, pre-scale and part parameters, by analogy to the TR-808.
The F = 12 vs F = 13 split, the per-nibble meanings and a modulo-~12 pattern-address wrap (`$6D4`) are noted but
not fully resolved (code; meanings inferred; open).

### Tracks / songs

The 8 songs are a measure list in the same SRAM, walked nibble-by-nibble; an insert/edit uses a block copy/shift
loop (`$29F`). The playing pattern/track selector is cell `$2A`, loaded from the panel key cell `$06` (code).
