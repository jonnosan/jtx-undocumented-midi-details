# Roland TB-303: undocumented MIDI

**There is no MIDI surface on a stock TB-303**: no MIDI circuit, no serial routine, and no other data port. What
this file records instead is everything the µPD650C-133 program does that no Roland document describes — the
hidden service loader, the mode-flag/LED state machine, the two-plane step encoding, the pitch-CV + GATE output,
the tempo/step clock on a STATUS line, and the unreached ROM tail.

Nothing here was tried on a real TB-303; "emulated (MAME 0.289)" means the stock program was seen running in
MAME 0.289 (see the [README](README.md)).

## Summary

- **No MIDI, no SysEx, no remote panel.** The only externally drivable inputs are the STATUS
  lines (Run/Stop, Tap and the tempo/step clock, carried on the rear SYNC jack) and, at reset only, port B bit 0.
  (code; documented)
- **A hidden key-gated service loader**: with port B bit 0 held high at reset, the CPU fills pattern SRAM from the
  STATUS lines, one nibble per strobe, write-only and non-terminating — it **locks the unit until power-cycle**.
  It needs a fixture; no panel key can raise port B bit 0 at that moment. The [TR-808](../tr-808/)/TR-606 programs
  have the same loader. (code)
- **The operating-mode flags double as the mode LEDs**: a 13-slot dispatcher writes constant bits into RAM
  `$0C`/`$0E`/`$0F` that the interrupt reads straight out to the LED matrix. (code; emulated (MAME 0.289))
- **A step is two nibbles in two planes** selected by port F bit 3 (A7): the A7 = 0 plane the note value (**15
  marks a rest**), the A7 = 1 plane the per-step flags. (code; documented step contents)
- **The pitch-CV + GATE note output**, with **accent and slide as per-step flags driving dedicated analogue-control
  signals** (slide a switched-capacitor portamento on the CV D/A path, accent an envelope boost). (code;
  documented; emulated (MAME 0.289))
- **The tempo/step clock enters on a port-A STATUS line** (the SYNC jack's Tempo Clock pin), not an internal
  counter. (code; documented)
- **An unreached ROM tail** shared byte for byte with the TR-808/TR-606 but for its first byte, inferred to be
  NEC's chip test. (code; purpose inferred)

### Standing goals

| ID | Goal | Present? | Detail | Tag |
|---|---|---|---|---|
| G1 | Factory / test / service modes | **present, not user-reachable**; **absent** as a panel or power-on test mode | the service loader (L1–L6) and the unreached tail (K1–K2); before the main loop only port B bit 0 is read, with no column driven, and there is no RAM or LED self-test | code; emulated (MAME 0.289) |
| G2 | Remote panel: read the screen | **absent** | no MIDI or serial, no screen; nothing sends LED or memory state out | code |
| G3 | Remote panel: inject a key | **absent** as such | the only drivable inputs are the STATUS lines (the SYNC jack) and the write-only loader (a fixture on port B bit 0) | code; documented |
| G4 | Anything else undocumented | **present** | the tables under Messages | code; emulated (MAME 0.289) |

## Messages

No MIDI messages: the TB-303 has no MIDI. The undocumented "messages" are the firmware's behaviour behind the
panel and on the external lines.

### The key-gated service loader (reset + port B bit 0)

| ID | Item | Detail | Tag |
|---|---|---|---|
| L1 | Entry | at reset, after the STATUS group is selected (port H = 15), the program tests port B bit 0 at `$0AB`. Low → `JMP $17F` (the normal loop); **held high → fall into the loader at `$0AE`** | code |
| L2 | Address | the loop (`$0AE`–`$0C9`) drives a 3-nibble external-RAM address from RAM `$03`/`$04`/`$05` onto ports D/E/F | code |
| L3 | Strobe | it waits for a strobe on port B bit 0 | code |
| L4 | Data | it reads a nibble off **port A** (the STATUS lines, no column driven) and writes it into pattern SRAM via port C plus the `$400` /WE pulse | code |
| L5 | Loop | it increments the address and loops; `$0C7` **always** loops back, and the `$0C9` normal-start jump is dead code, so the routine is **write-only and non-terminating** — it **locks the unit in the fill routine until power-cycle** | code |
| L6 | What it is | a **factory-only loader** needing an external fixture: a panel key cannot raise port B bit 0 with the status gate open. It is the same mechanism as the [TR-808](../tr-808/)/TR-606 hidden loader, and is **potentially destructive** to stored patterns | code; inferred |

### The unreached tail

| ID | Item | Detail | Tag |
|---|---|---|---|
| K1 | Where | `$7D0`–`$7FF`: no traced flow reaches it; it decodes as plausible code fragments | code; purpose inferred |
| K2 | Shared | the µPD650C family's shared top-of-ROM block, byte-identical to the TR-808/TR-606 tail **except the first byte** (`$7CF`: on the 303 = `48`/`RT`, on the 606/808 = `00`/`NOP`). Inferred to be **NEC's mask-ROM chip-test routine** in the silicon, not Roland code | code; inferred; see the family comparison |

### The mode-flag / mode-LED state machine

| ID | Item | Detail | Tag |
|---|---|---|---|
| D1 | Dispatcher | `sub_6BB` (`DI`; … ; `JPA` at `$6C8`, index = RAM `$1F` + 3) has **13 reachable slots**, each writing one constant mode-flag bit into RAM `$0C`/`$0E`/`$0F` then `EI; RT` | code |
| D2 | Flags are LEDs | those same cells are read out to the LED matrix in the interrupt, so the mode flags **are** the mode LEDs | code; emulated (MAME 0.289) |
| D3 | Confirmed | a MAME run showed pressing **Pitch Mode** drives RAM `$0E` 0→1 (and RAM `$02` → 4); releasing it clears the bit | emulated (MAME 0.289) |
| D4 | Engine select | the foreground picks a run/edit engine on RAM `$04` (the H2-row port-A snapshot): bit 2 (Pitch Mode) → `loc_700`, bit 3 (Time Mode) → `loc_770` — the pitch-write and time-write handlers | code |

### The pitch-CV + GATE output

| ID | Item | Detail | Tag |
|---|---|---|---|
| O1 | Pitch build | `sub_600` builds the 8-bit pitch in RAM `$07`: a base/transpose (RAM `$0A`), an octave/range bit that drives port E bit 0 (from RAM `$0B`), and accent/slide handling via F-bit 2 and RAM `$2F` | code |
| O2 | Latch | `sub_624` outputs the low nibble to port D and the high nibble to port F, then pulses the pitch-data latch on port I bit 1 (into the R-2R ladder D/A) | code; documented; emulated (MAME 0.289) |
| O3 | Gate | it raises the **GATE on port I bit 2** (ON = +12 V); the note-off `sub_004` clears it | code; documented; emulated (MAME 0.289) |
| O4 | Accent / slide | **per-step flags that drive dedicated analogue-control signals**: the Service Notes' block diagram shows **SLIDE as a switched-capacitor portamento on the CV D/A path** (IC12 + C35) and **ACCENT as an analogue envelope boost** (ACC ON/OFF), both commanded by the CPU from the step's flag nibble. The exact CPU pin for each ACCENT/SLIDE output is on the schematic, not fully traced | documented; code |

### The tempo/step clock on a STATUS line

The only hardware clock is the ~1.8 ms `$03C` interrupt, which does the scan and does **not** count a tempo. The
run engine advances by spinning (`TMB`) on a STATUS-group flag the scan sets, inside `DI`/`EI` critical sections
that protect the shared D/E/F/C/I ports. So the **tempo/step clock enters on a port-A STATUS line** (read with the
mux at 0), not from an internal counter. The Service Notes document the rear **SYNC jack** that carries these
signals — pin 1 Run/Stop, pin 2 GND, pin 3 Tempo Clock, pin 4 Tap — but which port-A STATUS bit is the clock and
which is Run/Stop is not resolved from the code (MAME marks that status buffer "todo"); a MAME run did confirm that
RAM `$1B` follows the Run/Stop key (0→1 on press). (code; documented; emulated (MAME 0.289); the bit split open)

## How it was found

- The 2 KB image was disassembled with a µCOM-43 toolchain ported from
  [MAME's µCOM-4 core](https://github.com/mamedev/mame/tree/master/src/devices/cpu/ucom4) (there is no Ghidra
  processor module for the family).
- The flow was followed from reset (`$000`), the interrupt (`$03C`) and the mode dispatcher (`sub_6BB`); every
  port access was listed, which is how the complete set of inputs (the STATUS lines, port B bit 0 at reset, the
  key matrix) and outputs (the SRAM strobes, the pitch-CV latch, the gate, the LED matrix) was established.
- The program was then run in **MAME 0.289**, whose complete
  [`roland_tb303.cpp`](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tb303.cpp) driver models
  the board. The MAME run cross-checked the read: the machine settles into the scan loop at boot, RAM `$1B`
  follows Run/Stop, and pressing Pitch Mode drives the RAM `$0E` mode flag. Findings tagged "emulated (MAME
  0.289)" are the ones a MAME run confirmed.
- The TB-303 Service Notes supplied the chip complement, the CV D/A and gate levels, the clock and interrupt
  periods, the SYNC-jack pinout and the step's stored contents (Pitch, Value, Accent, Slide), which match the
  firmware read.
- The die/firmware reverse-engineering in [furrtek/GB303](https://github.com/furrtek/GB303) and the
  µPD650C-socket replacement firmware [djphazer/OS-303](https://github.com/djphazer/OS-303) model the same CPU
  and corroborate the port and matrix map.

## Open questions

Each needs further work or a real TB-303.

| ID | Question | What would settle it |
|---|---|---|
| Q1 | The exact bit position of accent vs slide (and the octave/range bit) within the A7 = 1 flag nibble in RAM `$0B`/`$0D` | trace the key handlers that build the flag nibble; a unit with known patterns |
| Q2 | How a pattern maps to a track/song chain — where the chain list lives in the 3072-nibble space, and whether the three SRAMs are assigned by function or span linearly | trace the Track-mode write paths; dump a unit's RAM |
| Q3 | The tempo/step-clock path: which port-A STATUS bit is the clock vs Run/Stop (MAME leaves the status buffer "todo"), and whether the Tempo pot is an analogue clock edge polled on that line | scope the SYNC-jack STATUS lines on a unit |
| Q4 | The real hardware condition that pulls port B bit 0 high at power-on to reach the service loader, and what it loads | trace port B bit 0 off line; a board photo |
| Q5 | The end/control nibble values 13 and 14 in the step-advance path (`sub_689`) | decode more patterns |
| Q6 | Whether the `$7D0`–`$7FF` tail is NEC's chip test or 303-specific data | compare further family images (the comparison page) |
