# Roland TB-303: documented MIDI implementation

**None: the TB-303 has no MIDI.** It predates MIDI (1982); the stock unit has no MIDI circuit and its program has
no serial routine. This file restates instead what the 303 does expose to the outside world — its **CV/GATE**
note output and the transport state its sequencer reads — and where the firmware adds to the documented picture.
"emulated (MAME 0.289)" is explained in the [README](README.md).

## Sources

The TB-303 owner's manual (note entry, the Pattern/Track modes, programming). The 303's circuit has also been
analysed publicly, e.g. [Robin Whittle's Devil Fish pages](http://www.firstpr.com.au/rwi/dfish/). Facts are
paraphrased, not quoted. Details in [sources.md](sources.md).

## Conventions

None: the TB-303 has no MIDI, so there are no header bytes, IDs or checksums. The conventions of its CV/GATE
interface instead:

| ID | Item | Value | Tag |
|---|---|---|---|
| C1 | Interface | **CV/GATE** — a pitch control voltage and a gate, driven from the CPU through a DAC and a gate line. No connector carries note data as a protocol | documented; code |
| C2 | Gate | the **GATE** line (port I bit 2) is held high for the note's duration | code |
| C3 | Pitch CV | an 8-bit value latched to the DAC as two nibbles: the low nibble on port D, the high nibble on port F, strobed by port I bit 1 | code |
| C4 | Accent / slide | part of the analogue voice; there is **no dedicated external line** for either | code |
| C5 | Sync | **none**: there is no DIN-sync, tape or external-clock jack in the firmware or the hardware map | code; reported (MAME) |

## Messages

None: the TB-303 has no MIDI. What takes their place is the CV, the gate and the transport state the sequencer
reads on its STATUS lines:

| ID | Signal | What it is | Tag |
|---|---|---|---|
| M1 | Pitch CV | the step's pitch, built in RAM `$07` (base/transpose plus an octave/range bit) and latched to the DAC | code; emulated (MAME 0.289) |
| M2 | GATE | high while a note sounds; raised after the pitch latch and cleared at note-off | code; emulated (MAME 0.289) |
| M3 | Run/Stop | a STATUS flag the sequencer reads on port A (RAM `$1B` follows the key) | code; emulated (MAME 0.289) |
| M4 | Tap | a STATUS line read on port A with the mux at 0 | code |
| M5 | Tempo / step clock | read on a port-A STATUS line, not counted internally (see [midi-undocumented.md](midi-undocumented.md)) | code |

## Where the unit differs from the documents

The owner's manual describes panel operation only. What the firmware adds, read from the code:

| ID | Item | What the program does | Tag |
|---|---|---|---|
| X1 | Note output | `sub_600` builds the pitch in RAM `$07`, outputs the low nibble to port D and the high nibble to port F (`sub_624`), pulses the pitch-data latch (port I bit 1), then raises the GATE (port I bit 2); the note-off `sub_004` clears the gate | code; emulated (MAME 0.289) |
| X2 | Accent and slide | have **no dedicated output line** — they are carried in the pitch value, the gate behaviour and the analogue circuit (F-bit 2 and RAM `$2F` handle them internally) | code |
| X3 | Mode LEDs | the mode-indicator LEDs are the mode flags themselves (RAM `$0C`/`$0E`/`$0F`), driven out through the LED matrix | code; emulated (MAME 0.289) |
| X4 | Tempo / step clock | enters on a port-A STATUS line rather than from an internal counter (see [midi-undocumented.md](midi-undocumented.md)) | code |
