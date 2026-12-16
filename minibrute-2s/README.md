# Arturia MiniBrute 2S

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Arturia |
| I2 | Model(s) covered | MiniBrute 2S, and the MiniBrute 2 (one firmware serves both) |
| I3 | Firmware studied | update `1.0.18.73` read in full; `1.0.12.37` compared. Addresses in this folder are for the `1.0.18.73` build |
| I4 | Units examined | none — this is an off-line firmware read; nothing was sent to a unit. Items needing hardware are marked as such |
| I5 | Findings as of | 16 Dec 2026 |

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | partial (the maker ships no MIDI implementation chart and no SysEx spec; what is documented is prose) | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | the SysEx control protocol enumerated from the firmware | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | from the code (no schematic) | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | image format and update container; the write path not established | [boot-and-firmware.md](boot-and-firmware.md) |
| S5 | File and filesystem formats | no decoded stored-data format (settings travel as opaque SysEx) | [file-formats.md](file-formats.md) |

## Main findings

- Arturia distribute **one `.led` firmware file for both the MiniBrute 2 and the 2S**; the running variant is a
  runtime choice (both USB product strings are in the image). The `.led` is plain ASCII hex wrapping an ARM
  Cortex-M3 image at flash `0x08000000`. (code)
- The device speaks Arturia's modern **"MCC v2" SysEx control protocol** — `F0 00 20 6B <dev> 42 <cmd> <pr> <p>
  <c> [value…] F7` — which **no Arturia document for the MiniBrute 2/2S describes**. The whole command set is read
  from the dispatch. (code)
- Beyond the control map published by [soyersoyer/sysex-controls](https://github.com/soyersoyer/sysex-controls), the firmware's parameter page carries **five
  undocumented control-id slots** (`0x16, 0x18, 0x24, 0x3A, 0x51`). (code)
- An **undocumented remote-LED command** sets a panel LED over SysEx (`42 02 7D 7D 0B <led-index>`). It is a one-
  way LED *write*; there is no command to read the panel/LED state and none to inject a pad/button scan event.
  (code; visible effect not tried on a unit)
- A **universal Identity Reply** exists (answers `F0 7E 7F 06 01 F7`); the frame is read from the code, but the
  family/member/version bytes are assembled at runtime and are not a readable constant in the image. (code)
- **No flash, erase or bootloader command exists in the SysEx dispatch** — a stray control message cannot start a
  firmware write. (code)
- A `Rst CalbV` ("Reset / Calibrate") string is compiled into both builds but is **unreferenced** — vestigial
  service text, not wired to any reachable path. (code/inferred)

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).
