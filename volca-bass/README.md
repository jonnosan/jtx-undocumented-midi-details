# Korg volca bass

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Korg |
| I2 | Model(s) covered | volca bass. The audio-update format and the Korg SysEx grammar are shared across the first-generation volcas, so parts likely carry to volca keys / beats (not verified here) |
| I3 | Firmware studied | System Updater **1.02** (2019). Addresses in this folder are for that build |
| I4 | Units examined | none — this is an off-line firmware read; nothing was sent to a unit. Items needing hardware are marked as such |
| I5 | Findings as of | 16 Dec 2026 |

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | the maker's implementation chart (receive-only; chart says nothing is transmitted and no SysEx) | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | a full transmit path and a complete Korg SysEx librarian, read from the firmware | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | from the firmware, with the service manual for the part and the sync circuit | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | the audio-over-SYNC-IN update format and the in-app receiver; factory test mode | [boot-and-firmware.md](boot-and-firmware.md) |
| S5 | File and filesystem formats | the pattern/sequence SysEx container (per-step layout pending) | [file-formats.md](file-formats.md) |

## Main findings

- The volca bass firmware update is delivered as an **audio file played into the SYNC IN jack**, not over MIDI.
  The modulation and packet format are fully decoded: a near-square carrier where **one cycle = one bit**
  (4410 Hz = 1, 2205 Hz = 0), framed into `KORG SYSTEM FILE` packets with per-packet checksums. (measured from the maker's WAV, 16 Dec
  2026)
- Against the MIDI implementation chart — which marks **every Transmitted column ✕ and System Exclusive ✕/✕** —
  the firmware contains a **full MIDI transmitter** (Timing Clock, Start, Stop, Song Position, Active Sensing).
  The board has an **unpopulated MIDI OUT** footprint with the transmit line already routed, so this output is
  undocumented and only observable once that jack is fitted. (code; service manual for the footprint)
- The firmware also implements a complete, undocumented **Korg SysEx librarian** — header
  `F0 42 3<g> 00 01 1F …` — with **dump and load** of all data and of each of the eight 256-byte patterns, plus a
  universal Identity Reply and the Korg "Search Device" reply. The **load/write side receives on MIDI IN**, so a
  host can write patterns into a stock unit over MIDI even though the chart lists no SysEx. (code)
- The in-app update receiver, the normal sequencer sync, and a factory self-test are the **three modes** of the
  SYNC-IN edge handler; there is no other hidden sync channel. A documented factory **test mode** (power-on
  Play + Rec + VCO2) is matched in the firmware. (code; service manual)
- The pattern/sequence SysEx container is mapped (eight 256-byte slots; a VCO-group byte; **three independent
  16-step sub-sequences**, one per VCO group, each led by a 16-bit active-step bitmap). The per-step byte layout
  is not yet pinned. **No public decode of this format exists.** (code)

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).
