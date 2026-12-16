# Roland TB-303: hardware

The hardware model is taken from MAME 0.289's complete TB-303 driver
([`roland_tb303.cpp`](https://github.com/mamedev/mame/blob/master/src/mame/roland/roland_tb303.cpp)) and
confirmed against the ROM where noted; the chip complement, the CV D/A, the gate level, the clock and interrupt
periods and the rear SYNC-jack pinout are **documented** in the TB-303 Service Notes ([sources.md](sources.md)).
"emulated (MAME 0.289)" is explained in the [README](README.md). The CPU has **no external address bus**: the SRAM
and the panel both hang off the nine ports, so the "address" of everything is a set of port lines.

## Specifications

| ID | Item | Value | Tag |
|---|---|---|---|
| H1 | CPU | **IC8**, NEC **µPD650C-133**: a 4-bit µCOM-43-class microcontroller with 2 KB of internal mask ROM, internal 4-bit RAM and nine ports A–I; no external address bus | documented; reported (MAME); code (the program runs as µCOM-43) |
| H2 | Program memory | 2 KB mask ROM inside the CPU (image `d650c-133.ic8`, 2048 bytes); no external program memory | reported (MAME); code |
| H3 | CPU clock | an LC oscillator (a TI S74230 device): **2.2 µs per clock** (MAME runs it at 454545 Hz) | documented; reported (MAME) |
| H4 | Scan / tempo interrupt | an external interrupt clock of **1.8 ms** (MAME's `irq_clock`, 1800 µs, 10 % duty): the scan tick | documented; reported (MAME) |
| H5 | Pattern / track memory | **three** NEC **µPD444C** 1024×4 static CMOS SRAMs (IC5, IC3, IC4) = **3072 nibbles**, battery-backed | documented; reported (MAME); code |
| H6 | Sound engine | a monophonic analogue bass voice (oscillator, 24 dB ladder filter, envelope), with accent and slide. The program drives a **pitch-CV D/A and a gate**; the voice itself is analogue and not in the program | documented; code (the program's outputs) |
| H7 | I/O | **CV/GATE** out: the pitch control voltage from an **R-2R ladder D/A** (R74–90) and the **GATE** (ON = +12 V). **No MIDI, no tape or cartridge port** | documented; code (no such routine); reported (MAME) |
| H8 | Rear SYNC jack | a sync connector carrying the transport/clock as the sequencer's STATUS lines — pin 1 **RUN/STOP**, pin 2 **GND**, pin 3 **TEMPO CLOCK**, pin 4 **TAP**. It is the same sync connector the TR-606 uses — a 303 and a 606 sync through it — and the CPU reads these signals on the port-A STATUS group. No MIDI | documented; code (the STATUS lines) |

## Chips

| ID | Ref | Part | Role | Ports | Tag |
|---|---|---|---|---|---|
| C1 | IC8 | NEC µPD650C-133 | the CPU: panel scan, pattern and track memory, the pitch-CV + gate, the mode flags | — | documented; reported (MAME); code |
| C2 | IC3–IC5 | µPD444C, 1024×4 static CMOS, three of them | pattern and track memory, battery-backed | data PC; address PD, PF, PE0–1; select PE2–3 | documented; reported (MAME); code |
| C3 | IC2 | 4556 decoder | decodes port-E bits 2,3 to one SRAM chip-enable: 0 = none, 1 = IC5, 2 = IC3, 3 = IC4 | PE2–3 | documented; reported (MAME) |
| C4 | — | LC oscillator (TI S74230) | the CPU clock | — | reported (MAME) |

## Memory map

The ports are the whole memory and I/O map. The bit order and uses are read from the code; the chip select and
the interrupt period come from MAME's driver and the Service Notes.

### Ports

| ID | Port | Dir | Use | Tag |
|---|---|---|---|---|
| P1 | A | in | multiplexed key/switch inputs; with the mux (port H) selecting it (H = 15, active-low), the **STATUS group**: Run/Stop, Tap and the tempo/step clock (the rear SYNC-jack signals) | code; documented; reported (MAME) |
| P2 | B | in | multiplexed key/switch inputs (the high nibble of the scan); **bit 0** is also the reset service-loader strobe | code |
| P3 | C | i/o | external SRAM data nibble | code |
| P4 | D | out | SRAM A0–A3, **and** the pitch-CV low nibble (latched by port I bit 1) | code |
| P5 | E | out | SRAM A8/A9 (bits 0,1) and the SRAM chip-enable (bits 2,3 → 4556); bit 0 is also an octave/range line | code |
| P6 | F | out | SRAM A4–A7 (bit 3 / A7 reused as a **step-plane select**), **and** the pitch-CV high nibble | code |
| P7 | G | out | the 4×4 LED-matrix rows (driven from RAM `$0C`–`$0F`) | code; reported (MAME) |
| P8 | H | out | the input/LED **mux select, active-low** (MAME inverts it); H = 15 selects the port-A STATUS group | code; reported (MAME) |
| P9 | I | out | **bit 0** SRAM /WE (low = write), **bit 1** the pitch-data latch strobe, **bit 2** the **GATE** | code |

### Panel and matrix

The keyboard enters notes as the chromatic keys **C C# D D# E F F# G G# A# B**; the black keys double as DEL/INS
and the numeric/step legends (1–8, 9/Step, 0/3n, 100/A, 200/B). The controls are a **Mode** rotary (Pattern Play /
Pattern Write / Track Play / Track Write), a **Track / Pattern-Group** rotary (tracks 1–7, groups I–IV), and the
**Function, Pitch Mode, Time Mode, Pattern Clear, DEL, INS, Back, Run/Stop** and **Tap** keys (documented). The
scan matrix, from MAME's input ports cross-checked to the scan row each key is read on:

| ID | Scan row (port H low) | port A (switches) | port B (keys) | Tag |
|---|---|---|---|---|
| K1 | H0 | Mode rotary (2 bits), DEL/C#, INS/D# | 1/C, 2/D, 3/E, 4/F | reported (MAME); code |
| K2 | H1 | Track / Pattern-Group (3 bits) | 5/G, 6/A, 7/B, 8/C | reported (MAME); code |
| K3 | H2 | Pattern Clear, Function, Pitch Mode, Time Mode | 9/Step, 0/3n, 100/A, 200/B | reported (MAME); code |
| K4 | H3 | — | F#, G#, A#, Back | reported (MAME); code |
| K5 | mux 0 (H = 15) | STATUS group: Run/Stop, Tap (and the tempo/step clock) | — | code; reported (MAME) |

### CPU internal RAM

| ID | Cells | Use | Tag |
|---|---|---|---|
| N1 | `$00`–`$06`, `$09` | the scanned key/switch snapshot, one group per scan row | code |
| N2 | `$04` | the H2-row port-A snapshot (Pattern Clear / Function / Pitch Mode / Time Mode): the run-engine select | code |
| N3 | `$07` | the 8-bit pitch byte built for the DAC | code |
| N4 | `$0A` / `$0B` / `$0D` | the note base / the current-step flags / the next-step flags (the mechanism slide/portamento uses) | code |
| N5 | `$0C` / `$0E` / `$0F` | the mode flags, read straight back out to the LED matrix: **the mode flags are the mode LEDs** | code; emulated (MAME 0.289) |
| N6 | `$12` | a mod-10 bar/measure counter | code |
| N7 | `$14`, `$15`, `$13` | the **EDIT** pointer into pattern SRAM (A0–3, A4–7, port E) | code |
| N8 | `$1B` | the STATUS edge shadow; follows the Run/Stop key | code; emulated (MAME 0.289) |
| N9 | `$1C` | the scan-slot counter (init 15), the interrupt's `JPA` index | code |
| N10 | `$1F` | the pending mode code: the index into the mode dispatcher | code |
| N11 | `$25`, `$2C`, `$2D` | the **PLAY** pointer into pattern SRAM (port E, A0–3, A4–7) | code |
| N12 | `$2C`–`$2F` ↔ `$3C`–`$3F` | the shadow-pointer swap that saves the read cursor around edits | code |
| N13 | `$2F` | accent/slide handling for the current step | code |
| N14 | `$35` / `$36` | pattern length / bar count (set 7 / 3 on wrap) | code |

### Interrupt

Every ~1.8 ms the external interrupt (`$03C`–`$095`) does the panel scan: it saves context (`XHR`/`XLS`/`XAZ`),
drives the mux on port H, reads the STATUS group on port A and edge-detects two bits into F flags, then runs
**one of four matrix rows per tick** by `JPA` on RAM `$1C` — the row's LED on port G, the keys read on ports A/B
into RAM `$00`–`$06`,`$09` — and returns `EI; RT` at `$095`. The boot-to-scan settle and the per-tick scan were
watched in a MAME run (the machine lands in the `$04E`/`$050` scan page and the RAM cells tick as expected).
(code; emulated (MAME 0.289))

## Sources

MAME's TB-303 driver (the port map, the three uPD444C + 4556, the 4×4 matrix, the pitch-CV latch, the gate, the
interrupt and the ROM hashes), the TB-303 Service Notes (the chip list including IC8/IC2, the R-2R CV D/A, the
+12 V gate, the 2.2 µs clock and 1.8 ms interrupt, and the SYNC-jack pinout), NEC's µCOM-43 data for the CPU, and
the owner's manual for the panel. No board was examined. See [sources.md](sources.md).
