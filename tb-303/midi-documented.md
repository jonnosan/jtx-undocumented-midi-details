# Roland TB-303: documented MIDI implementation

**None: the TB-303 has no MIDI.** It predates MIDI (1982); the stock unit has no MIDI circuit and its program has
no serial routine. This file restates instead what the 303 does expose to the outside world — its **CV/GATE**
note output and the transport state its sequencer reads on the rear **SYNC jack** — and where the firmware adds to
the documented picture. "emulated (MAME 0.289)" is explained in the [README](README.md).

## Sources

The TB-303 owner's manual (note entry, the Pattern/Track modes, programming) and the TB-303 Service Notes (the
CV/GATE levels and the SYNC-jack pinout). The 303's circuit has also been analysed publicly, e.g.
[Robin Whittle's Devil Fish pages](http://www.firstpr.com.au/rwi/dfish/). Facts are paraphrased, not quoted.
Details in [sources.md](sources.md).

## Conventions

None: the TB-303 has no MIDI, so there are no header bytes, IDs or checksums. The conventions of its CV/GATE
interface instead:

| ID | Item | Value | Tag |
|---|---|---|---|
| C1 | Interface | **CV/GATE** — a pitch control voltage and a gate, driven from the CPU through a D/A and a gate line. No connector carries note data as a protocol | documented; code |
| C2 | Gate | the **GATE** line (port I bit 2) is held high for the note's duration; **ON = +12 V** | documented; code |
| C3 | Pitch CV | an 8-bit value latched to an **R-2R ladder D/A** (R74–90) as two nibbles: the low nibble on port D, the high nibble on port F, strobed by port I bit 1 | documented; code |
| C4 | Accent / slide | **per-step flags that drive dedicated analogue-control signals**: the Service Notes' block diagram shows **SLIDE as a switched-capacitor portamento on the CV D/A path** (IC12 + C35) and **ACCENT as an analogue envelope boost** (ACC ON/OFF), both commanded by the CPU from the step's flag nibble | documented; code |
| C5 | Sync | the rear **SYNC jack** carries the transport/clock (pin 1 Run/Stop, pin 2 GND, pin 3 Tempo Clock, pin 4 Tap). There is **no tape and no MIDI** port | documented; code; reported (MAME) |

## Messages

None: the TB-303 has no MIDI. What takes their place is the CV, the gate and the transport state the sequencer
reads on its STATUS lines (the rear SYNC jack):

| ID | Signal | What it is | Tag |
|---|---|---|---|
| M1 | Pitch CV | the step's pitch, built in RAM `$07` (base/transpose plus an octave/range bit) and latched to the D/A | code; emulated (MAME 0.289) |
| M2 | GATE | high while a note sounds (ON = +12 V); raised after the pitch latch and cleared at note-off | documented; code; emulated (MAME 0.289) |
| M3 | Run/Stop | a STATUS flag the sequencer reads on port A, carried on the SYNC jack (RAM `$1B` follows the key) | documented; code; emulated (MAME 0.289) |
| M4 | Tap | a STATUS line read on port A with the mux at 0, carried on the SYNC jack | documented; code |
| M5 | Tempo / step clock | read on a port-A STATUS line (the SYNC jack's Tempo Clock pin), not counted internally (see [midi-undocumented.md](midi-undocumented.md)) | documented; code |

## Where the unit differs from the documents

The owner's manual describes panel operation only. What the firmware adds, read from the code:

| ID | Item | What the program does | Tag |
|---|---|---|---|
| X1 | Note output | `sub_600` builds the pitch in RAM `$07`, outputs the low nibble to port D and the high nibble to port F (`sub_624`), pulses the pitch-data latch (port I bit 1), then raises the GATE (port I bit 2); the note-off `sub_004` clears the gate | code; emulated (MAME 0.289) |
| X2 | Accent and slide | **per-step flags** that the CPU drives out as dedicated analogue-control signals — **SLIDE** a switched-capacitor portamento on the CV D/A path (IC12 + C35), **ACCENT** an analogue envelope boost (ACC ON/OFF) — commanded from the step's flag nibble (F-bit 2 and RAM `$2F` handle the pitch term internally). The exact CPU pin for each ACCENT/SLIDE output is on the schematic, not fully traced | documented; code |
| X3 | Mode LEDs | the mode-indicator LEDs are the mode flags themselves (RAM `$0C`/`$0E`/`$0F`), driven out through the LED matrix | code; emulated (MAME 0.289) |
| X4 | Tempo / step clock | enters on a port-A STATUS line (the SYNC jack's Tempo Clock pin) rather than from an internal counter (see [midi-undocumented.md](midi-undocumented.md)) | documented; code |
