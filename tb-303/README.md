# Roland TB-303 Bass Line

The original 1982 Roland TB-303 Bass Line, a monophonic analogue bass synth and step sequencer. This is the
original, not the Behringer **TD-3** clone, which is its modern reinterpretation and has its own folder at
[`../td-3/`](../td-3/). The TB-303 **has no MIDI** — its external control surface is **CV/GATE** plus a rear
**SYNC jack** for transport and clock. It is here as the youngest of the three NEC µPD650C machines (the
[TR-808](../tr-808/), the TR-606 and this), read so the three programs can be compared, and because its firmware
carries the same hidden factory loader the others do.

The program was read **off line** from the mask-ROM image and **cross-checked in MAME 0.289**, a public emulator
whose complete TB-303 driver models the board; the chip complement, the CV D/A, the gate level, the clock and
interrupt periods, the SYNC-jack pinout and a step's stored contents are **documented** in the TB-303 Service
Notes. **No unit is owned and nothing was sent to any device.**

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Roland (1982) |
| I2 | Model(s) covered | the stock TB-303 (CPU NEC µPD650C-133). Socket-replacement CPUs are listed for comparison only |
| I3 | Firmware studied | the **µPD650C-133** mask program, 2 KB, read in full. Addresses in this folder are byte addresses in that image; `sub_xxx` / `loc_xxx` is the routine at `$xxx`, and `RAM $nn` a cell of the CPU's internal 4-bit RAM |
| I4 | Units examined | **none**: the program was read off line and run in **MAME 0.289** (a public emulator with a complete TB-303 driver). Nothing here was sent to or measured on a real TB-303 |
| I5 | Findings as of | 17 Dec 2026 |

Provenance tags are the repo's usual ones ([documented / code / inferred / reported](../README.md#provenance)),
plus one form used throughout this folder: **emulated (MAME 0.289)** means the stock program was seen running in
MAME 0.289, whose [`roland_tb303.cpp`](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tb303.cpp)
driver models the CPU, the three uPD444C SRAMs behind a 4556 decoder, the 4×4 key/LED matrix, the pitch-CV latch,
the gate and the interrupt. Facts first taken from that hardware model are **reported (MAME)**; several of them are
also **documented** in the TB-303 Service Notes; the port map and most details were confirmed against the ROM and
read as **code**, and a few behaviours were watched in a MAME run (**emulated (MAME 0.289)**). Unlike the sibling
TR-606, nothing here rests on MAME alone — the driver is complete and the Service Notes corroborate the board.

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | **none: the TB-303 has no MIDI.** Its CV/GATE interface and its transport (Run/Stop, Tap, clock) on the rear SYNC jack are restated instead | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | no MIDI surface. Undocumented, from the firmware: a **key-gated service loader** at reset, the **mode-flag / mode-LED state machine**, the **two-plane step encoding**, the **pitch-CV + GATE output**, the **tempo/step clock on a STATUS line**, and an unreached ROM tail | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | complete (from MAME's driver and the TB-303 Service Notes, confirmed in code where noted): the CPU, the three uPD444C SRAMs and the 4556, the nine ports, the interrupt, the internal RAM | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | complete: the reset sequence, the service-loader entry, no user power-on keys, no update path (mask ROM) | [boot-and-firmware.md](boot-and-firmware.md) |
| S5 | File and filesystem formats | **the battery-RAM pattern/track store in full**: the 3072-nibble space, the 12-bit address, the two-nibble step, the rest marker, the PLAY and EDIT pointers | [file-formats.md](file-formats.md) |

## Main findings

1. **No MIDI, no tape or cartridge port.** The external interfaces are **CV/GATE** (the pitch
   control voltage from an R-2R ladder D/A, R74–90, and the gate at +12 V) and the rear **SYNC jack**, which
   carries the transport/clock (Run/Stop, Tempo Clock, Tap); all nine CPU ports are accounted for by the key/LED
   matrix, the external RAM, the pitch-CV latch and the gate. Modern "303 over MIDI" exists only in clones and
   CPU-replacement boards, not the original. (documented; code; reported (MAME))
2. **A hidden key-gated service loader at reset.** With port B bit 0 held high at reset (`$0AB`), the CPU falls
   into a **write-only, non-terminating** loader (`$0AE`) that fills pattern SRAM from the STATUS lines and
   **locks the unit until power-cycle**. It needs a fixture — no panel key can raise port B bit 0 at that moment —
   and is the same mechanism as the [TR-808](../tr-808/)/TR-606 hidden loader. **Potentially destructive** to
   stored patterns. (code)
3. **The operating-mode flags double as the mode LEDs.** A 13-slot dispatcher (`sub_6BB`) writes constant bits
   into RAM `$0C`/`$0E`/`$0F`, which the interrupt reads straight out to the LED matrix. Pressing **Pitch Mode**
   drives RAM `$0E` 0→1 in a MAME run. (code; emulated (MAME 0.289))
4. **The tempo/step clock enters on a port-A STATUS line, not an internal counter.** The only hardware clock is
   the ~1.8 ms scan interrupt, which does not count a tempo; the run engine spins on a STATUS flag the scan sets.
   The Service Notes document the rear SYNC jack that carries these signals (Run/Stop, Tempo Clock, Tap).
   (code; documented)
5. **A step is two nibbles in two planes** selected by port F bit 3 (A7): the A7 = 0 plane the note value (**15
   marks a rest**), the A7 = 1 plane the per-step flags. The Service Notes name a step's stored contents as
   **Pitch, Value, Accent and Slide**, which confirms the A7 = 1 flag plane carries accent and slide. The whole
   store is a 3072-nibble, 12-bit space across the three SRAMs. (code; documented step contents)
6. **The pitch-CV + GATE note output**: an 8-bit pitch latched low-nibble to port D and high-nibble to port F into
   an R-2R ladder D/A, with the **GATE on port I bit 2** (ON = +12 V). **Accent and slide are per-step flags that
   drive dedicated analogue-control signals** — the Service Notes' block diagram shows **SLIDE as a
   switched-capacitor portamento on the CV D/A path** (IC12 + C35) and **ACCENT as an analogue envelope boost**
   (ACC ON/OFF), both commanded by the CPU from the step's flag nibble. (code; documented; emulated (MAME 0.289))
7. **An unreached ROM tail** (`$7D0`–`$7FF`), the µPD650C family's shared top-of-ROM block, inferred to be NEC's
   mask-ROM chip test rather than Roland code. (code; purpose inferred)

## Standing goals

| ID | Goal | TB-303 |
|---|---|---|
| G1 | Factory / test / service modes | **present, not user-reachable**: the key-gated service loader (a fixture on port B bit 0 at reset, write-only, locks until power-cycle, destructive). **Absent** as a panel or power-on self-test; the unreached tail is inferred to be NEC's chip test (code; inferred) |
| G2 | Remote panel: read the screen | **absent**: no MIDI or serial, no screen, and nothing sends LED or memory state out (code) |
| G3 | Remote panel: inject a key | **absent** as such: the only externally drivable inputs are the SYNC-jack STATUS lines (Run/Stop, Tap and the clock) and, at reset, the write-only loader (code; documented) |
| G4 | Anything else undocumented | **yes**: the mode flags double as the mode LEDs, the tempo/step clock enters on a STATUS line (the SYNC jack), and accent and slide are per-step flags driving dedicated analogue-control signals (slide a switched-capacitor portamento, accent an envelope boost) (code; documented; emulated (MAME 0.289)) |

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).

## Compared with the TR-808 and TR-606

The TB-303 shares its CPU family, the port-addressed external SRAM (no address bus), the slot-dispatched scan
interrupt, the RAM strobe conventions and the reset service loader with the [TR-808](../tr-808/) and the TR-606;
its unreached ROM tail is byte-identical to theirs but for the first byte. Where it differs is that it is a
**monophonic pitch machine, not a drum machine**: the step engine drives a pitch-CV D/A and a gate instead of a
common trigger, and it carries per-step pitch, accent and slide rather than one accent level per step. The three
programs are compared in the µPD650C family page,
[compare-upd650c-tr808-tr606-tb303.md](../compare-upd650c-tr808-tr606-tb303.md).
