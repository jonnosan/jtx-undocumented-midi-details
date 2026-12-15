# Studio Bridge: hardware

**Partial.** No teardown, board photo or service manual for any Model-series unit was found (searched 14 Dec 2026).
What is known comes from the manual, the USB descriptors and the firmware file.

## Specifications

| ID | Item | Value | Tag |
|---|---|---|---|
| H1 | CPU | **not identified**. The update image's little-endian load addresses at 0xFFC00000 and 0xFF900000 fit a Renesas RX (4 MB parts map flash at 0xFFC00000) | inferred; unconfirmed |
| H2 | Recorder | 24 tracks, 44.1 / 48 kHz × 16 / 24-bit, one mono BWF per track on SD/SDHC/SDXC | documented |
| H3 | Analogue I/O | 24 in, 24 out on DB-25 (TASCAM pinout), +4 dBu nominal, +24 dBu max; inputs ≥ 10 kΩ, outputs 200 Ω | documented |
| H4 | USB device | **TEAC `0644:8081`**; USB 2.0 High-Speed; UAC 2.0 audio (24 × 24), USB MIDI (16 jacks = 4 cables), mass storage (card mode), plus the vendor control channel | documented; measured 14 Dec 2026 |
| H5 | Linux | not in the kernel's per-device quirk table, only TEAC's vendor-wide entry | measured 14 Dec 2026 |
| H6 | MIDI | 5-pin DIN IN and OUT | documented |
| H7 | Other | click out (TRS), footswitch (TRS: two momentary inputs), headphones | documented |
| H8 | Family | the firmware identifies as `M24R_A`, a Model 24 recorder variant: about half the image's 16-byte blocks occur unchanged in the Model 24 V1.70 image | code |

## Chips

| ID | Part | Role | Address | Tag |
|---|---|---|---|---|
| C1 | unknown (RX suspected) | main CPU | flash possibly at 0xFFC00000 | inferred |

## Memory map

Not determined. The only addresses known are the update image's load addresses (0xFFC00000, 0xFF900000…; see
[boot-and-firmware.md](boot-and-firmware.md)).

## Sources

| ID | Source | Used for |
|---|---|---|
| Z1 | TASCAM, Studio Bridge Owner's Manual, §17 Specifications | H2–H7 |
| Z2 | The unit's own USB descriptors | H4 |
| Z3 | The V1.01 and Model 24 V1.70 update images | H1, H8 |

Details in [sources.md](sources.md).
