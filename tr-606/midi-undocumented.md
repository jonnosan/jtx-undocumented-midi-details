# Roland TR-606: undocumented MIDI

**There is no MIDI surface on a stock TR-606**: no MIDI circuit, no serial routine in the program, and no other
data port (documented; code). What this file records instead is what the µPD650C-128 program does through its real
external lines (the DIN-sync / status lines and one port line) that no Roland document describes, and the
firmware-level behaviour that the code explains and the manual does not.

Nothing here was tried on a real TR-606. The firmware is read from the image; MAME's TR-606 driver is a port-less
skeleton, so it confirms only CPU/instruction execution, and a µCOM-43 board model was run to confirm the loader's
control flow (see the [README](README.md)). The port map, STATUS inputs and voice-slot map are **documented** by
the TR-606 Service Notes; the rest is **code** or **inferred**, never measured.

## Summary

- **No MIDI, no SysEx, no remote panel.** The only externally drivable inputs are the sync/status lines (START/STOP,
  the tempo clock and the TAP input) and, at reset only, port line PB0. (code)
- **A hidden factory RAM loader**: with PB0 held high at reset, the CPU fills the pattern RAM from the status lines,
  one nibble per PB0 strobe, then rejoins normal flow at `$133`. It needs a fixture; no panel key can raise PB0
  with the status gate open. The TR-808 program has the same loader (and halts instead of rejoining). (code;
  inferred)
- **An unreached 49-byte tail** shared byte for byte with the TR-808 image, coherent code that looks like a chip
  test. (code; purpose inferred)
- **Triggers are quantised to the ~1.8 ms interrupt** — a real 606/808 difference. (code)
- **The operating mode is decoded** from two selector nibbles into one of ten internal codes. The four MODE-selector
  positions are documented — **Pattern Write, Pattern Play, Track Write, Track Play** — and the full selector→code
  table is read from the firmware; only which selector code is which position is still unbound. (documented; code)
- **The battery-RAM data model** the manual never states: one step is 2 nibbles (7 voices + accent) across the two
  SRAMs; the slot→voice map is documented by the service notes (PD b0–3 = CH, OH, CY, HT; PF b0–3 = LT, SD, BD, AC).
  (documented; code)

### Standing goals

| ID | Goal | Present? | Detail | Tag |
|---|---|---|---|---|
| G1 | Factory / test / service modes | **present, not user-reachable**; **absent** as a panel or power-on test mode | the factory RAM loader (L1–L6) and the unreached test-like tail (K1–K4). Before the main loop only PB0 is read; there is no RAM test or diagnostic LED pattern | code; inferred |
| G2 | Remote panel: read the screen | **absent** | the 606 has no screen and nothing sends LED or memory state out | code |
| G3 | Remote panel: inject a key | **absent** as such | the only drivable inputs are the sync/status lines and the write-only loader (a fixture on PB0) | code |
| G4 | Anything else undocumented | **present** | the tables under Messages | code; inferred |

## Messages

No MIDI messages: the TR-606 has no MIDI. The undocumented "messages" are signals on the sync/status lines and the
behaviour behind the panel.

### The factory RAM loader (status lines + PB0)

| ID | Item | Detail | Tag |
|---|---|---|---|
| L1 | Entry | at reset, with all scan columns high (PH = 15), the program tests PB0 (`$0F7`). If it is high, `$0F9` does `JMP $7C0`; the interrupt is **never enabled** and the loader runs instead of the sequencer | code |
| L2 | Setup | `$7C0` sets flag F1 (loader mode) and clears the address cells `$05` / `$03` / `$04` | code |
| L3 | Address out | at `$102` it drives the address on ports F, D and E (`$104` / `$107` / `$10A`) | code |
| L4 | Strobe | it handshakes on port B bit 0 (`$10C`–`$110`) | code |
| L5 | Data | it reads the data nibble off **port A** (the status lines, no column driven) and writes it via port C, stepping the address in the order **PF → PD → PE** | code |
| L6 | End | after 4,096 nibbles it clears F1 and **rejoins normal flow at `$133`** (the TR-808 instead halts in a one-instruction loop). **Write-only, no read-back**; a panel key cannot raise PB0 with the status gate open, so it needs an external fixture | code |
| L7 | What it was for | loading the factory patterns at Roland, by direct analogy to the TR-808's identical loader | inferred |

### The unreached tail

| ID | Item | Detail | Tag |
|---|---|---|---|
| K1 | Where | `$7CF`–`$7FF`, 49 bytes, past the 2,000 bytes NEC rates the part for. The last executable instruction is `$7CD` `JMP $102`; nothing jumps past it | code |
| K2 | Shared | **byte-identical** to the same range of the TR-808 image, and all but the first byte of the TB-303's | code (byte comparison of the images) |
| K3 | What it is | coherent code: port I/O and a call chain, sitting past the rated ROM size with no entry point | code |
| K4 | Purpose | most likely **NEC's mask-ROM chip-test block baked into the µPD650C silicon**, not Roland code. See the µPD650C family comparison, [../compare-upd650c-tr808-tr606-tb303.md](../compare-upd650c-tr808-tr606-tb303.md), and the TR-808's treatment at [../tr-808/midi-undocumented.md](../tr-808/midi-undocumented.md) | inferred |

### Triggers quantised to the interrupt

| ID | Item | Detail | Tag |
|---|---|---|---|
| Q1 | Request | the step engine requests a hit with `SFB 2` (`$320` / `$376`) and busy-waits on `FBF 2` | code |
| Q2 | Emit | the next ~1.8 ms interrupt raises the common trigger on port I bit 2 and drops it later in the same interrupt (`$0D2`–`$0D8`, after a 2-unit width timer) | code |
| Q3 | Effect | every drum hit is aligned to the scan grid. **Unlike the TR-808**, which pulses its common trigger from the main loop, the 606 raises it inside the interrupt — a real 606/808 difference | code |

### The mode decode

| ID | Item | Detail | Tag |
|---|---|---|---|
| M1 | Decode | `sub_728` (`$728`) decodes the operating mode from selector nibbles RAM `$12` / `$13` into a code in RAM `$08`, one of **8, 14, 2, 6, 7, 15, 1, 3, 4, 12**. `$12` selects the MODE position (four: Pattern Write/Play, Track Write/Play), `$13` a sub-state, and the complete (`$12`,`$13`) → code table is read from the firmware | code |
| M2 | Positions | the four MODE positions are **documented** (Pattern Write, Pattern Play, Track Write, Track Play; service notes) and the (`$12`,`$13`) → code table is read; only which `$12` code is which position is still open (a unit read) | documented; code |

### Panel and key handling

| ID | Behaviour | Detail | Tag |
|---|---|---|---|
| P1 | Scan | the interrupt scans four columns round-robin by the slot counter `$17`. Each column drives one port-H bit low, puts an LED-row nibble (`$0C`–`$0F`) on port G, reads the 4 step keys on port B into `$00`–`$03` (gated by the per-column one-shot arm `$19`), and reads a switch/encoder nibble on port A into `$04`–`$07` | code |
| P2 | Most-tested cell | RAM `$04` (the column-0 encoder) is the most bit-tested cell: its bits route the write / clear / track / run paths — the MODE selector | code |
| P3 | Instrument selector | RAM `$06` (column-2) is read as a number: the **INSTRUMENT / TRACK selector** (an index). `$05` and `$07` carry two further switch nibbles (SCALE / variation and transport, by 808 layout) | code; switch meanings inferred |
| P4 | Step LEDs | the 16 step LEDs are the four nibbles `$0C`–`$0F`, one row per scan column, held until the next interrupt | code |

### The data model

| ID | Item | Detail | Tag |
|---|---|---|---|
| B1 | A step | **one step = 2 nibbles (8 bits) = 7 voices + accent**, held in the two external µPD444C SRAMs (2,048 nibbles) | code; inferred |
| B2 | Step-write toggle | the toggle (`$3D1`–`$3E5`) builds a one-hot mask from the instrument-code cell `$06` bits 0–1 (00 → 8, 01 → 2, 10 → 4, 11 → 1), exclusive-ors it into the stored nibble, and selects the SRAM from the **same code's bits 2–3** (two chips × four bit-positions = 8 slots) | code |
| B3 | Slot → voice | **documented** by the service notes' INSTRUMENT-DATA labelling: port D bits 0–3 = CH, OH, CY, HT; port F bits 0–3 = LT, SD, BD, AC (accent), matching the one-hot write | documented; code |
| B4 | Capacity decomposition | 16 steps × 16 pattern slots × 4 (part × variation) × 2 chips = **2,048 nibbles**, exactly the two SRAMs. How this reconciles with the manual's **32 patterns** is open (part × variation vs separate patterns) | inferred; open |
| B5 | Parameter block | a per-pattern block sits at a fixed region (port F = 12 and port F = 13, index = pattern number): `sub_59F` reads four nibbles (step counts / pre-scale / part parameters, by 808 analogy). The F = 12 vs F = 13 split and a modulo-~12 pattern-address wrap (`$6D4`) are noted but not resolved | code; meanings inferred; open |
| B6 | Tracks / songs | a measure list in the same SRAM, walked nibble-by-nibble with a block copy/shift loop (`$29F`) for insert/edit; the playing pattern/track selector is cell `$2A`, loaded from the panel key cell `$06` | code |

The byte-level view is in [file-formats.md](file-formats.md).

## How it was found

- The 2,048-byte image was disassembled with a small µCOM-43 disassembler ported from
  [MAME's µCOM-4 disassembler](https://github.com/mamedev/mame/tree/master/src/devices/cpu/ucom4), the same tool
  used for the TR-808 read.
- The flow was followed from reset (`$000`), the interrupt (`$03C`) and its `JPA` slots. Every port access was
  listed, which is how the set of inputs (the status lines, PB0 at reset, the panel matrix) and outputs was
  established.
- Because MAME's TR-606 driver is a port-less skeleton (no I/O map, no INPUT_PORTS), it was used only to confirm
  CPU/instruction execution. A µCOM-43 board model was run on this image to confirm the loader's control flow (PB0
  high at reset enters the loader; a normal boot reaches the main loop). The port→pin assignments are documented by
  the TR-606 Service Notes and match how the ROM drives each port.
- The TR-808 image was read beside it to separate what is the 606's own from what the two share (the loader, the
  tail, the strobe conventions).

## Open questions

| ID | Question | What would settle it |
|---|---|---|
| O1 | The switch-position→function mapping (which selector code is which user mode); the port→pin map is now documented by the service notes | the service notes' SW2/SW3/SW4 switch-matrix wiring through IC3 |
| O2 | Which `$12` selector code is which named MODE position (the MODE-switch diode code) — the positions and the full (`$12`,`$13`) → code table are otherwise known (M1, M2) | a unit read |
| O3 | The parameter block (B5): the F = 12 vs F = 13 split, the per-nibble meanings, and the modulo-~12 wrap vs the 16-slot decomposition | a 606 service note, or writes traced on a unit |
| O4 | Is the `$7CF`–`$7FF` tail NEC's chip-test block (K4)? | compare the TB-303's `d650c-133` and the related µPD553 images; see [../compare-upd650c-tr808-tr606-tb303.md](../compare-upd650c-tr808-tr606-tb303.md) |
| O5 | Whether the factory loader is genuinely the pattern loader (vs another fixture load), and the real per-column physical step ordering | a 606 schematic or a unit |
