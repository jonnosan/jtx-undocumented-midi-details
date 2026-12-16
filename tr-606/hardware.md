# Roland TR-606: hardware

The CPU identity, clock and SRAMs are **reported** by [MAME's TR-606 driver](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)
and stated in Roland's documents; the instrument count and capacity are **documented** in the owner's manual; the
port map and the bit uses are **inferred** from the code, because MAME's 606 driver has no I/O map and no 606
service note was read here. See [sources.md](sources.md).

## Specifications

| ID | Item | Value | Tag |
|---|---|---|---|
| H1 | CPU | NEC **µPD650C-128**: a 4-bit µCOM-43 family microcontroller, CMOS, with 2 KB internal mask ROM, 96 × 4 internal RAM and nine I/O ports A–I; no address bus | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)); documented |
| H2 | Program memory | mask ROM inside the CPU, rated 2,000 × 8 bits; the image is 2,048 bytes | code; reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)) |
| H3 | CPU RAM | 96 × 4 bits, inside the CPU | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)) |
| H4 | CPU clock | an LC oscillator (TI S74230). MAME runs the core at **454,545 Hz** (~2.2 µs per clock); the TR-808's analogue clock runs at about 2 µs | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)) |
| H5 | Scan / tempo tick | an **~1.8 ms external interrupt** drives the whole panel scan, sync read and trigger service (MAME's `irq_clock` is 1,800 µs; the 808's is 1.9 ms) | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)); inferred |
| H6 | Pattern / song memory | 2 × NEC **µPD444C** 1K × 4 static CMOS SRAM = **2,048 nibbles**, battery-backed; a flashing RUN LED warns of a low memory battery | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)); documented |
| H7 | Sound engine | all analogue: 7 voices — **BD, SD, Low Tom, High Tom, Cymbal, Open HH, Closed HH** — plus a shared **Accent**; up to 8 simultaneous triggers (7 + accent). No PCM | documented |
| H8 | Capacity | **32 patterns** and **8 songs** (pattern chains), held in the battery-backed RAM. No built-in pattern backup/restore | documented |
| H9 | I/O | DIN SYNC in/out (a rear master/slave switch), two +15 V trigger outputs, the CSQ/trigger connections and a pedal start. **No MIDI, no CV/gate, no cassette interface** | documented; code (no such routine) |

## Chips

The CPU has **no address bus**: everything, the SRAM included, hangs off its ports, so the "ports" column stands
in for an address/data bus.

| ID | Ref | Part | Role | Ports | Tag |
|---|---|---|---|---|---|
| C1 | IC4 | NEC µPD650C-128 | the CPU: panel scan, pattern and song memory, instrument data, the common trigger | — | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)) |
| C2 | — | 2 × µPD444C, 1K × 4 static CMOS | pattern and song memory, battery-backed (2,048 nibbles) | data PC; address PD, PF, PE0–1; select PE2–3 | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)); uses code |
| C3 | — | LC oscillator (TI S74230) | the CPU clock | — | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)) |
| C4 | — | external interrupt oscillator | the ~1.8 ms scan/tempo tick on the CPU's interrupt input | INT | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)); inferred |

## Memory map

The ports are the whole memory and I/O map. **Every assignment in this section is inferred** from how the ROM
drives each port, cross-checked against the TR-808 service-note map; MAME's 606 driver has no I/O map, so none of
it is confirmed by a 606 source. A 606 service note or schematic would settle it (Q1).

### Ports

| ID | Port | Dir | Use | Tag |
|---|---|---|---|---|
| P1 | H | out | panel scan columns, one of four driven low; **all high = the status gate opens** and the sync lines appear on port A | inferred (code + 808 analogy) |
| P2 | A | in | with PH all high: the four STATUS / sync lines; with a column driven: that column's switch/encoder nibble → RAM `$04`–`$07` | inferred (code + 808 analogy) |
| P3 | B | in | the step / pattern key returns of the driven column → RAM `$00`–`$03`; **bit 0 at reset = the factory-loader request**, and bit 0 also carries the loader's strobe | inferred; code (`$0F7`, loader) |
| P4 | C | I/O | external SRAM data nibble | inferred (code + 808 analogy) |
| P5 | D | out | RAM A0–A3, time-shared with instrument-trigger data | inferred (code + 808 analogy) |
| P6 | E | out | RAM A8, A9 (bits 0, 1) and the SRAM chip-enable (bits 2, 3), time-shared with voice data | inferred (code + 808 analogy) |
| P7 | F | out | RAM A4–A7, time-shared with instrument-trigger data | inferred (code + 808 analogy) |
| P8 | G | out | the 16 step LEDs, four rows sourced from RAM `$0C`–`$0F`, held until the next interrupt | inferred (code + 808 analogy) |
| P9 | I | out | bit 0 RAM /WE, bit 1 RAM /CE, **bit 2 the common analog voice trigger** | inferred; code (the interrupt) |

### Status lines on port A

With no column driven (PH all high, the status gate open), port A carries the sync/transport lines. The CPU's use
of each bit is read from the code; which physical DIN pin each bit is wired to is **inferred by analogy to the
TR-808** (no 606 service note was read).

| ID | PA bit | Use (from the code) | Tag |
|---|---|---|---|
| A1 | 0 | **START/STOP**, read as a level (stored in RAM `$0B` bit 0, tested at `$28C`, `$32C`, `$751`, `$7A6`); no edge needed | code; DIN-pin mapping inferred |
| A2 | 1 | an edge sets flag F1; its 606 wiring is uncertain (the 606 has no TAP / FILL IN button, unlike the 808) | code; inferred |
| A3 | 2 | **never consumed** by the ROM. On the 808 this is DIN pin 4, RESET & START (a measure reset); on the 606 that behaviour appears absent | code; inferred |
| A4 | 3 | the **TEMPO CLOCK**: each rising edge sets flag F0 and advances the step counter. Both the internal tempo oscillator and DIN-sync-in reach the CPU on this one line | code; DIN-pin mapping inferred |

### External SRAM (the two µPD444C, 2,048 nibbles)

Addressed by chip-enable (PE bits 2–3) plus A9–A0, one nibble per cell. The live address is three internal-RAM
cells `$1A`/`$1B`/`$1C`, driven onto the ports by `sub_624` (`$1B` → port D, `$1A` → port F, `$1C` → port E with
its top two bits forced high). A read is `sub_004` (strobe PI1, read PC); a write is `sub_00C` + `sub_00E` (data to
PC, pulse PI0 / PI1). The byte layout is in [file-formats.md](file-formats.md) (code; address decomposition
inferred).

### CPU internal RAM (96 × 4)

Read from the code; no board model was run, so none of these were watched live.

| ID | Cells | Use | Tag |
|---|---|---|---|
| N1 | `$00`–`$03` | the scanned key columns | code |
| N2 | `$04`–`$07` | the scanned switch/encoder nibbles (`$04` bit 1 = sequencer running) | code |
| N3 | `$08` | the decoded mode code | code |
| N4 | `$09` | trigger / output latch (init 12) | code |
| N5 | `$0A` | edge-flag byte | code |
| N6 | `$0B` | the STATUS-line snapshot (bit 0 = START/STOP level) | code |
| N7 | `$0C`–`$0F` | the four LED rows | code |
| N8 | `$12`, `$13` | the mode selectors fed to `sub_728` | code |
| N9 | `$17` | the interrupt scan-slot counter (init 6) | code |
| N10 | `$19` | the per-column key-capture arm (a one-shot request latch) | code |
| N11 | `$1A`, `$1B`, `$1C` | the external SRAM address (pattern A4–A7, step A0–A3, part/variation/chip-enable) | code |
| N12 | `$20` | a step/measure up-counter, compared against the step-count cell `$10` | code |
| N13 | `$2A` | the playing pattern / track selector, loaded from the panel key cell `$06` | code |
| N14 | F0–F2 | F0 tempo-clock level, F1 second-line edge / loader-mode flag, F2 the pending-trigger request | code |

Timer constants (`STM`): `$80` = 1 (reset), `$81` = 2 (trigger width), `$88` = 9 (step interval), `$A8` = 41 (a
delay loop) (code).

### Interrupt (the whole panel / sync / trigger service)

Every ~1.8 ms (`$03C`), the CPU: saves context (`XHR` / `XLS` / `XAZ`); if flag F2 is set, raises the common
trigger on PI2 and starts a width timer (`STM $81` = 2 units); opens the status gate (PH = 15) and reads port A;
edge-detects the tempo clock (PA bit 3 → F0) and a second line (PA bit 1 → F1) against the status snapshot `$0B`;
then dispatches with `JPA` on the scan-slot counter `$17`, running **one of four scan columns** (slot sequence
6 → 14 → 12 → 13, a full panel every ~7.2 ms): it drives one column low on port H, puts an LED-row nibble on port
G, reads the step keys on port B into `$00`–`$03` (gated by the per-column arm `$19`), and reads a switch/encoder
nibble on port A into `$04`–`$07`. It ends the trigger pulse later in the same interrupt (`$0D2`–`$0D8`: wait the
timer, drop PI2, clear F2) and returns `EI; RT` (code).

So the status lines are read every ~1.8 ms and each column every ~7.2 ms; the column stays driven after the return
until the next interrupt (code; inferred).

### Instrument triggering

The step engine requests a hit with `SFB 2` (`$320` / `$376`) and busy-waits on `FBF 2` until the next interrupt
emits the common-trigger pulse on PI2, so **the trigger is raised inside the ~1.8 ms interrupt**. This differs from
the TR-808, which pulses its common trigger from the main loop; it ties every 606 hit to the scan grid (code; see
[midi-undocumented.md](midi-undocumented.md)).

## Sources

[MAME's TR-606 driver](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp) for the CPU,
clock, SRAM identity and the ROM hashes; the owner's manual for the voices, accent, capacity and the sync switch;
the TR-808 service notes for the port-map analogy. No 606 board was examined and no 606 service note was read here.
See [sources.md](sources.md).

## Open questions

| ID | Question | What would settle it |
|---|---|---|
| Q1 | Every port→pin and switch-position→function assignment (all inferred from code + 808 analogy) | a 606 service note or schematic; or re-pointing a µCOM-43 board model at this image |
| Q2 | The real machine-cycle time and the DIN-sync clock rate (24 PPQN is reported but unverified here) | a scope on a real unit |
| Q3 | The slot→voice map: which of the 8 step bits is BD/SD/LT/HT/CY/OH/CH and which is accent | the panel instrument-selector table, a service note, or a unit |
