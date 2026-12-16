# Roland TR-606: hardware

The CPU identity, clock and SRAMs are **documented** by the [TR-606 Service Notes](https://archive.org/details/synthmanual-roland-tr-606-service-notes) and **reported** by
[MAME's TR-606 driver](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp); the instrument count and capacity are **documented** in the owner's manual; the
port map and the bit uses are **documented** by the service notes' µPD650C functional description and main-board
schematic, and match how the ROM drives each port. See [sources.md](sources.md).

## Specifications

| ID | Item | Value | Tag |
|---|---|---|---|
| H1 | CPU | NEC **µPD650C-128**: a 4-bit µCOM-43 family microcontroller, CMOS, with 2 KB internal mask ROM, 96 × 4 internal RAM and nine I/O ports A–I; no address bus | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)); documented |
| H2 | Program memory | mask ROM inside the CPU, rated 2,000 × 8 bits; the image is 2,048 bytes | code; reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)) |
| H3 | CPU RAM | 96 × 4 bits, inside the CPU | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)) |
| H4 | CPU clock | an LC oscillator (TI S74230); the service notes give the **CPU clock rate as 2.2 µs** per clock (MAME runs the core at 454,545 Hz, ~2.2 µs) | documented; reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)) |
| H5 | Scan / tempo tick | an **external interrupt** drives the whole panel scan, sync read and trigger service; the service notes give its period as **1.8 ms** (MAME's `irq_clock` is 1,800 µs). The TEMPO CLOCK is **~8 ms at maximum tempo** | documented; reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)) |
| H6 | Pattern / song memory | 2 × NEC **µPD444C** 1K × 4 static CMOS SRAM = **2,048 nibbles**, battery-backed; a flashing RUN LED warns of a low memory battery | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)); documented |
| H7 | Sound engine | all analogue: 7 voices — **BD, SD, Low Tom, High Tom, Cymbal, Open HH, Closed HH** — plus a shared **Accent**; up to 8 simultaneous triggers (7 + accent). No PCM | documented |
| H8 | Capacity | **32 patterns** and **8 songs** (pattern chains), held in the battery-backed RAM. No built-in pattern backup/restore | documented |
| H9 | I/O | DIN SYNC in/out (a rear master/slave switch), two +15 V trigger outputs, the CSQ/trigger connections and a pedal start. **No MIDI, no CV/gate, no cassette interface** | documented; code (no such routine) |

## Chips

The CPU has **no address bus**: everything, the SRAM included, hangs off its ports, so the "ports" column stands
in for an address/data bus.

| ID | Ref | Part | Role | Ports | Tag |
|---|---|---|---|---|---|
| C1 | IC4 | NEC µPD650C-128 | the CPU: panel scan, pattern and song memory, instrument data, the common trigger | — | documented (service notes); reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)) |
| C2 | IC7, IC8 | 2 × µPD444C, 1K × 4 static CMOS | pattern and song memory, battery-backed (2,048 nibbles) | data PC; address PD, PF, PE0–1; select PE2–3 | documented (service notes); reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)) |
| C3 | — | LC oscillator (TI S74230) | the CPU clock | — | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)) |
| C4 | — | external interrupt oscillator | the 1.8 ms scan/tempo tick on the CPU's interrupt input | INT | documented (service notes); reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tr606.cpp)) |

## Memory map

The ports are the whole memory and I/O map. **The port assignments in this section are documented** by the TR-606
Service Notes (the µPD650C functional description lists each port's function and the main-board schematic shows IC4
driving IC7/IC8), and they match how the ROM drives each port. The service notes' port functions: PA/PB = inputs
from the STEP / RHYTHM-SELECT switches (PA also the STATUS group when the gate is open); PC = RAM data in/out;
PD/PF = memory addresses **and** INSTRUMENT DATA; PE = addresses + the memory-bank (chip) select on PE2,3; PG = the
step-LED drive; PH = scan outputs / the STATUS gate; PI = Memory /WE, Memory /CE and the Trigger Pulse (INSTRUMENT)
output. Only the switch-position→function detail remains inferred (Q1).

### Ports

| ID | Port | Dir | Use | Tag |
|---|---|---|---|---|
| P1 | H | out | panel scan columns, one of four driven low; **all high = the status gate opens** and the sync lines appear on port A | documented (service notes); code |
| P2 | A | in | with PH all high: the four STATUS / sync lines; with a column driven: that column's switch/encoder nibble → RAM `$04`–`$07` | documented (service notes); code |
| P3 | B | in | the step / pattern key returns of the driven column → RAM `$00`–`$03`; **bit 0 at reset = the factory-loader request**, and bit 0 also carries the loader's strobe | documented (service notes); code (`$0F7`, loader) |
| P4 | C | I/O | external SRAM data nibble | documented (service notes); code |
| P5 | D | out | RAM A0–A3, time-shared with INSTRUMENT DATA (voice slots CH, OH, CY, HT) | documented (service notes); code |
| P6 | E | out | RAM A8, A9 (bits 0, 1) and the SRAM chip-enable (bits 2, 3) | documented (service notes); code |
| P7 | F | out | RAM A4–A7, time-shared with INSTRUMENT DATA (voice slots LT, SD, BD, AC) | documented (service notes); code |
| P8 | G | out | the 16 step LEDs, four rows sourced from RAM `$0C`–`$0F`, held until the next interrupt | documented (service notes); code |
| P9 | I | out | Memory /WE (bit 0), Memory /CE (bit 1), **the Trigger Pulse / common analog voice trigger (bit 2)** | documented (service notes); code (the interrupt) |

### Status lines on port A

With no column driven (PH all high, the status gate open), port A carries the STATUS / sync lines. The service
notes document the rear SYNC jack as **pin 1 RUN/STOP, pin 2 GND, pin 3 TEMPO CLOCK, pin 4 TAP**, and the STATUS
group on port A as bit 0 = START/STOP, bit 3 = TEMPO CLOCK, bit 1 = TAP. There is **no RESET line** on the 606
(unlike the 808), so port-A bit 2 carries no signal. The CPU's use of each bit matches the code.

| ID | PA bit | Use | Tag |
|---|---|---|---|
| A1 | 0 | **START/STOP** (SYNC pin 1 RUN/STOP), read as a level (stored in RAM `$0B` bit 0, tested at `$28C`, `$32C`, `$751`, `$7A6`); no edge needed | documented; code |
| A2 | 1 | **TAP** (SYNC pin 4; panel SW24 — the 606 does have a TAP button); an edge sets flag F1 | documented; code |
| A3 | 2 | **carries no signal**: the 606 has no RESET line (the 808's DIN pin 4 RESET & START is absent here) and the ROM never consumes bit 2 | documented; code |
| A4 | 3 | the **TEMPO CLOCK** (SYNC pin 3): each rising edge sets flag F0 and advances the step counter. Both the internal tempo oscillator and DIN-sync-in reach the CPU on this one line | documented; code |

### External SRAM (the two µPD444C, 2,048 nibbles)

Addressed by chip-enable (PE bits 2–3) plus A9–A0, one nibble per cell. The live address is three internal-RAM
cells `$1A`/`$1B`/`$1C`, driven onto the ports by `sub_624` (`$1B` → port D, `$1A` → port F, `$1C` → port E with
its top two bits forced high). A read is `sub_004` (strobe PI1, read PC); a write is `sub_00C` + `sub_00E` (data to
PC, pulse PI0 / PI1). The byte layout is in [file-formats.md](file-formats.md) (code; address decomposition
inferred).

### CPU internal RAM (96 × 4)

Read from the code; the board model run (for the loader) did not watch these cells live.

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
clock, SRAM identity and the ROM hashes; the TR-606 Service Notes for the port map, the STATUS / SYNC inputs, the
clock/interrupt timings and the INSTRUMENT-DATA layout; the owner's manual for the voices, accent, capacity and the
sync switch. No 606 unit was examined. See [sources.md](sources.md).

## Open questions

| ID | Question | What would settle it |
|---|---|---|
| Q1 | The switch-position→function detail (which selector code is which user mode); the port→pin map itself is now documented by the service notes | the service notes' SW2/SW3/SW4 switch-matrix wiring through IC3 |
| Q2 | The DIN-sync clock rate (24 PPQN is reported but unverified here; the service notes give the TEMPO CLOCK as ~8 ms at maximum tempo) | a scope on a real unit |
| Q3 | Resolved by the service notes: the slot→voice map is PD bits 0–3 = CH, OH, CY, HT; PF bits 0–3 = LT, SD, BD, AC (accent) | — |
