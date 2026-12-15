# SR18: documented MIDI implementation

What Alesis document in the SR18 reference manual, restated in our own words, and where the unit differs.

## Sources

| ID | Document | Covers |
|---|---|---|
| A1 | Alesis, *SR18 Reference Manual* | System Setup pages 1–17 (pp. 45–53), MIDI sync applications (p. 54), the MIDI chart (p. 57), specifications (p. 58) |

Details in [sources.md](sources.md).

## Conventions

| ID | Item | Value |
|---|---|---|
| V1 | Ports | MIDI IN; one MIDI OUT/THRU jack (THRU is a setup option). No USB |
| V2 | Channels | one receive channel per layer (Drums, Perc, Bass): 1–16 or Omni |
| V3 | SysEx | Alesis `00 00 0E`; documented only as a whole-memory dump and restore |

## Messages

### Notes

| ID | Item | Detail |
|---|---|---|
| N1 | Receive | per layer: off, on (linear), or on with a boosted velocity curve (for controllers with limited velocity). All 127 velocities respond |
| N2 | Transmit | per layer on/off |
| N3 | Default map | Drums pads 1–12: 36, 38, 37, 42, 44, 46, 48, 47, 41, 49, 51, 53. Perc: 60, 61, 63, 64, 62, 75, 67, 68, 65, 66, 69, 80. Bass (fixed): 48–59 |
| N4 | Remapping | Drums and Perc notes reassignable, globally (all patterns) |
| N5 | Multi-drumset map | notes 0–119 = 12 pads × 10 User Drum Sets (pad 1 of each on a C); no MIDI recording into patterns while on |
| N6 | Pitch bend | Bass only |

### Other messages

| ID | Message | Detail |
|---|---|---|
| P1 | Program change | selects the Drum Set (setup option), also during playback. Bank select: MSB 0, LSB 0 = preset kits, LSB 1 = user kits |
| P2 | Control change | none listed |
| P3 | Clock | in (CLOCK IN) and out (CLOCKOUT). With both on, it generates its own clock that follows the incoming one; clock is never passed through. 30–300 BPM internally, 96 ppq |
| P4 | Song Position Pointer | chart: "MIDI out only"; the specifications say clock with SPP |
| P5 | STOP pressed twice | MIDI panic, internally and out of MIDI OUT |
| P6 | SysEx dump | Setup page 17 "SEND OUT MIDI?" sends all patterns and songs. Restore: power on holding SAVE/COPY, then send the file; it overwrites all patterns and songs |

## Where the unit differs from the documents

| ID | Topic | What the unit or its firmware does | Tag |
|---|---|---|---|
| D1 | **Start** | followed: the unit starts when a recorder on its MIDI IN presses PLAY. The chart marks real-time commands as neither sent nor recognised | measured 26 Nov 2026 |
| D2 | SPP in Song mode | an owner recalls it following SPP in Song mode (not Pattern mode); not checked | reported |
| D3 | Notes and program change | the chart marks note numbers, velocity and program change as not recognised; the body text says they are, and describes receiving all three | documented (body text over chart) |
| D4 | MIDI panic on the wire | CC 123 (All Notes Off) and CC 120 (All Sound Off) on **all 16 channels** | code (0x4C5F2) |
| D5 | SysEx | the chart says SysEx is recognised only in RESTORE mode. The firmware accepts **six** commands, two of them ungated: see [midi-undocumented.md](midi-undocumented.md) | code |
| D6 | Receive dispatch | a status byte is classified into one of 33 message types and dispatched through a 33-entry action table; which type does what is per-port runtime state | code (0x03C90, 0x03FEA) |
| D7 | NRPN / RPN | not supported: CC 98 appears nowhere in the image; no data-entry handling | code |
| D8 | CC receive | no control-change receive handler was found (the dispatch tables are built at run time, so not proven absent) | code |
| D9 | Setup changes | lost at power-off unless saved (SAVE/COPY + REC) | documented |

## Factory defaults, measured on a reset unit (15 Dec 2026)

The manual states **no defaults** for any of this. These were read off a unit immediately after a factory reset
(SAVE/COPY + ERASE held at power-on), by striking every pad and capturing what it sent.

| ID | Setting | Factory value | Tag |
|---|---|---|---|
| F1 | Transmit enables, all three layers | **OFF** — a factory-fresh unit sends no notes at all until they are switched on | measured 15 Dec 2026 |
| F2 | Drums MIDI channel | **10** | measured 15 Dec 2026 |
| F3 | **Perc MIDI channel** | **10 — the same as Drums** | measured 15 Dec 2026 |
| F4 | Bass MIDI channel | **1** | measured 15 Dec 2026 |
| F5 | Drums pad map | 36, 38, 37, 42, 44, 46, 48, 47, 41, 49, 51, 53 — **matches the documented default** (N3) | measured 15 Dec 2026 |
| F6 | Perc pad map | 60, 61, 63, 64, 62, 75, 67, 68, 65, 66, 69, 80 — **matches the documented default** (N3) | measured 15 Dec 2026 |
| F7 | Pad map order | positions 1–6 are the **bottom** row, 7–12 the top, for both layers | measured 15 Dec 2026 |

- **F3 is worth knowing before anything else.** Perc ships on the drums' channel, with nothing on the panel to
  warn you, so perc hits arrive indistinguishable from drum hits and a capture looks nonsensical until one layer
  is moved. Setup page 1 sets each layer's channel separately.
- **A discrepancy we could not resolve.** The manual gives the Bass map as a **fixed 48–59** (N3). Striking the
  bass layer's top row on a factory-reset unit produced **40, 42, 44, 46, 49, 51**, and the two bottom corners
  gave 41 and 50 — which fits neither 48–59 nor the layout of the other two layers. Repeated across two sessions
  with the same values. We have not established why; the unit was packed away before it could be chased.
  [measured 15 Dec 2026, **unexplained**]
