# Roland TR-606: documented MIDI implementation

**None: the TR-606 has no MIDI.** It predates MIDI (1981); the stock unit has no MIDI circuit and its program has
no serial routine (documented: no MIDI in the owner's manual's specifications; code). This file restates instead
what Roland documents for the 606's external control — the **DIN SYNC** socket, the trigger outputs and the pedal
start — then where the program differs from those documents.

Facts are paraphrased, not quoted. See [sources.md](sources.md).

## Sources

- TR-606 Owner's Manual (Roland; the Basic and Advanced courses): patterns, songs, the voices and accent, and the
  rear master/slave SYNC switch.
- No 606 service note was read here; the DIN-pin assignments below are **inferred by analogy to the TR-808 service
  notes** ([../tr-808/](../tr-808/)), which document the shared Roland DIN-sync wiring.

## Conventions

None: the TR-606 has no MIDI, so there are no header bytes, IDs or checksums. The conventions of its sync interface
instead:

| ID | Item | Value | Tag |
|---|---|---|---|
| C1 | Connector | one 5-pin DIN **SYNC** socket, with a rear switch choosing master (OUTPUT) or slave (INPUT). In slave the 606's start/stop and tempo follow the socket | documented |
| C2 | Clock rate | TEMPO CLOCK at **24 pulses per quarter note** (the standard Roland DIN-sync rate) | reported; unverified here |
| C3 | Tempo source | an analogue oscillator set by the TEMPO knob. The knob is **not read by the CPU**; the ROM only counts clock edges on one port-A line and applies a software prescale | code |
| C4 | Pedal | a start/stop pedal jack | documented |
| C5 | Trigger outs | two +15 V trigger outputs and the CSQ/trigger connections, all analogue | documented |

## Messages

None: the TR-606 has no MIDI. The signals on the DIN SYNC socket and the trigger jacks take their place.

### DIN SYNC / status lines

The four sync/transport signals reach the CPU on port A while no panel column is driven (the status gate open).
The CPU's use of each bit is read from the code; the physical DIN pin behind each bit is **inferred by analogy to
the TR-808** (see Q1).

| ID | PA bit | Signal | On the 808 (documented there) | Tag |
|---|---|---|---|---|
| D1 | 0 | START/STOP, read as a level | DIN pin 1 | code; pin inferred |
| D2 | 3 | TEMPO CLOCK, 24 per quarter note, counted as rising edges | DIN pin 3 | code; pin inferred; rate reported |
| D3 | 2 | **not consumed** by the 606 ROM | DIN pin 4, RESET & START (a level measure reset) | code; inferred |
| D4 | 1 | an edge sets flag F1; 606 wiring uncertain (no TAP / FILL IN button) | DIN pin 5 / the TAP line | code; inferred |

### Trigger outputs

| ID | Output | Follows | Tag |
|---|---|---|---|
| T1 | the two +15 V trigger outputs | the programmed rows; the common analog voice trigger is raised on port I bit 2 inside the interrupt | documented; code |
| T2 | the CSQ / trigger connections | analogue, hardware-derived | documented; inferred |

## Where the unit differs from the documents

What the program does with the documented signals, read from the code; nothing here was checked on a real unit.

| ID | Item | What the program does | Tag |
|---|---|---|---|
| X1 | START/STOP | read as a **level** (RAM `$0B` bit 0, tested at `$28C`, `$32C`, `$751`, `$7A6`); START needs no edge | code |
| X2 | RESET & START (808's DIN pin 4) | port-A bit 2 is **never consumed**, so the 808's level-sensitive measure-reset behaviour appears **absent** on the 606 | code; inferred |
| X3 | TEMPO | the TEMPO knob is not read by the CPU; the ROM only counts edges on port-A bit 3 (→ flag F0) and applies a software prescale. The internal oscillator and DIN-sync-in both arrive on this one line | code |
| X4 | DIN-sync OUT | there is **no CPU-generated DIN-sync-out routine** in the ROM; the sync-out clock/run is inferred to be hardware-derived from the same oscillator and START/STOP latch as the 808 | code; inferred |
| X5 | Cassette / tape | there is **no cassette-tape save/load routine** in the ROM | code |
| X6 | Common trigger timing | the common analog voice trigger is raised **inside the ~1.8 ms interrupt** (not from the main loop as on the 808), so every hit is aligned to the scan grid | code |
