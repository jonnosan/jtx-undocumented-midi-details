# Roland TR-8 (AIRA Rhythm Performer)

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Roland (2014) |
| I2 | Model(s) covered | the TR-8 (not the later TR-8S): modelled TR-808/909 drum voices (plus 606/707/727 with the 7X7-TR8 expansion), a 16-step sequencer, two assignable outs, USB audio and MIDI |
| I3 | Firmware studied | **system program v1.61** (`TR8_UPD.BIN`, application built 26 Sep 2018). The update file is a raw 4 MiB flash image carrying four modules; the main application runs at `0x60000000`, and addresses in this folder are for that build |
| I4 | Units examined | **none**. Everything here is an off-line read of the v1.61 image and of maker documents. Findings tagged *reported* were established on real units by the prior-art projects below (chiefly [yo1frenchtoast/tr8-re](https://github.com/yo1frenchtoast/tr8-re)); nothing here was re-checked on hardware |
| I5 | Findings as of | 16 Dec 2026 |

## This device is already well documented elsewhere

Unusually, the TR-8's firmware has been reverse-engineered in depth by two public projects:
**[yo1frenchtoast/tr8-re](https://github.com/yo1frenchtoast/tr8-re)** (the v1.61 application — container, boot, memory
map, sequencer, controls, display, and a feature patcher) and **[enorrmann/roland-plugout-reveng](https://github.com/enorrmann/roland-plugout-reveng)** (the Roland
ESC/"BMC" DSP used as the TR-8's audio processor, in the SYSTEM-1/8). This folder does not duplicate them: it is an
**independent read of the v1.61 image focused on the MIDI/SysEx surface** — the part the maker's MIDI chart denies
entirely — plus one item those projects do not cover (a factory test mode). Where a fact rests on their work it is
tagged *reported* and linked.

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | the maker's chart (notes, CCs, program change, clock) restated; the chart's claim of **no SysEx** is false | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | a SysEx receive path the chart denies: an **Identity Reply**, a stubbed Roland DT1/RQ1 with one live address range, and an undocumented `00 20 7F` control handler; read from the image, untested here | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | two Roland ESC2 processors, SDRAM and SPI flash; summary only (the memory map is covered fully by [yo1frenchtoast/tr8-re](https://github.com/yo1frenchtoast/tr8-re)) | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | the four-module update container, LZSS, byte-sum, no signature; USB-mass-storage update; a factory test mode in the image | [boot-and-firmware.md](boot-and-firmware.md) |
| S5 | File and filesystem formats | kit/pattern backup over USB mass storage; on-chip layout not decoded here | [file-formats.md](file-formats.md) |

## Main findings

1. **The MIDI chart's "SysEx: not supported" is wrong.** The v1.61 firmware has a full SysEx receive path: a
   dispatcher tries three handlers in turn [code].
2. **The TR-8 answers a Universal Identity Request.** `F0 7E 7F 06 01 F7` → `F0 7E 10 06 02 41 7D 02 00 00 00 03
   01 00 F7` (Roland `41`, family `7D 02`, model `00 00`, version `00 03 01 00`); the reply is built from a fixed
   template in the image [code; confirmed on a unit by [yo1frenchtoast/tr8-re](https://github.com/yo1frenchtoast/tr8-re), *reported*].
3. **A Roland DT1/RQ1 address protocol exists but is stubbed** — `F0 41 10 00 00 7D …` (model id `00 00 7D`), commands
   `0x11` (RQ1) / `0x12` (DT1). Its parameter table holds only dummy entries, **except** a DT1 to an address
   `70 xx xx xx` is routed into fast-code: an apparent developer path into another processor's memory. Its effect
   is unread; it should be treated as dangerous [code].
4. **An undocumented `F0 00 20 7F 20 7F cc …` handler.** It validates that header, scans to `F7`, and dispatches on
   the tail — a host control/sync protocol. Fully decoding it is open; it was not tried here [code, partial].
5. **A factory/test mode is present in the image** (`hmi_prm_testmode`, `dev_test`, `dsp_test0`, "Debug Val" strings)
   — not described by the maker, [yo1frenchtoast/tr8-re](https://github.com/yo1frenchtoast/tr8-re) or [enorrmann/roland-plugout-reveng](https://github.com/enorrmann/roland-plugout-reveng). How it is entered and what it does are not yet
   decoded [code].
6. **Two Roland ESC2 processors**: a main application (ARMv7-M / Cortex-M3 class) and a second processor (the audio
   DSP, module strings `BSSESC2`), with SDRAM and a 4 MB SPI flash [reported: [2015 teardown](https://synth-diy.org/pipermail/synth-diy/2015-June/149151.html)].

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).
