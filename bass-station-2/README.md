# Bass Station II

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Novation (Focusrite) |
| I2 | Model(s) covered | Bass Station II (also sold as AFX Station and Bass Station II Swifty Edition — same hardware, variant firmware) |
| I3 | Firmware studied | AFX-era build **4.14.19 (675)** read in full (the AFX feature set), with **4.14 (673)** and **4.15 (696)** compared, and a **pre-AFX build (reports v1.605)** as the baseline that shows what AFX added. Addresses are for build 675 unless noted |
| I4 | Units examined | none — all read from the firmware images, nothing tried on hardware |
| I5 | Findings as of | 16 December 2026 |

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | complete (CC/NRPN, program change, patch & AFX SysEx, tuning) | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | the SysEx message-class architecture, several undocumented commands, the Identity Reply, the AFX overlay body format — all code-read | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | ARM Cortex-M3 / STM32F1-class, from the code (no schematic found) | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | SysEx-streamed update into a separate bootloader; reboot-to-loader command found | [boot-and-firmware.md](boot-and-firmware.md) |
| S5 | File and filesystem formats | patch dump, AFX overlay slot/bank, tuning tables | [file-formats.md](file-formats.md) |

## Main findings

- **Every BS2 SysEx message is `F0 00 20 29 00 <class> …`**, and the byte after the `00` protocol byte is a
  **message-class selector** the maker never documents: `0x33` is the whole documented command set, but the
  firmware also serves `0x70` (device-info query), **`0x71` (reboot into the firmware-update bootloader)**, `0x74`
  (tuning transfer) and `0x75` (commit RAM→flash). [code]
- **A single SysEx reboots the synth into its update bootloader**: `F0 00 20 29 00 71 00 33 F7` sets a
  battery-backed flag and triggers a CPU reset; it is the first message of every firmware file. [code]
- Under class `0x33`, alongside the documented patch/AFX commands there are **undocumented commands**: a flash
  config-block read/write (`0x04`/`0x44`), a settings write (`0x45`), a per-parameter transmit-flag command
  (`0x46`), a SysEx bank-select (`0x50`, AFX), and in 4.15 an **eight-command overlay-editor block (`0x51`–`0x58`)
  that includes genuine read-back** of overlay/config data. [code]
- The BS2 **answers a Universal Device Identity Inquiry** (`F0 7E … 06 01`) — undocumented — with manufacturer
  `00 20 29`, family `0x0033`. [code]
- The **AFX overlay format** is byte-mapped here for the first time: each overlay is an 81-byte slot, 8 banks of
  25 in flash, and the 106-byte export/import frame is standard MIDI 7-bit packing of that slot. [code]
- The AFX overlay commands `0x49`–`0x4F` were **added in the v4.14 update** (absent in the pre-AFX build); the
  `0x51`–`0x58` editor commands were **added in v4.15** — both dated by comparing the images. [code]
- **No remote front panel**: nothing reads the 7-segment display or injects a key press over MIDI. The power-on
  service/calibration menu lives in the separate bootloader, not the application. [code / reported]

Provenance tags are explained in the [top-level README](../README.md#provenance).

## Sources

[sources.md](sources.md).
