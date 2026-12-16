# Lexicon PCM 80

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Lexicon (effects processor shipped 1994–95; this build dated 1995) |
| I2 | Model(s) covered | the **PCM 80** (1U stereo effects processor). Its sibling **PCM 90** (the reverb-focused model) shares the SysEx family frame, and a **PCM 81** also exists; much of the architecture probably carries across, but only the PCM 80 image was read [inferred] |
| I3 | Firmware studied | **Host ROM OS V1.10** (build string "Aug 10 1995"), with **V1.00** kept for comparison. The 256 KB image was read in Ghidra as **16-bit real-mode x86** (the host CPU is an 8086-family NEC V40). Addresses in this folder are ROM-window addresses (the ROM maps at `$C0000`) or Ghidra's own `FUN_` labels for that build |
| I4 | Units examined | the OS was read **off line**; nothing was sent to a unit for this write-up. Earlier, a unit answered a Universal Identity Request (measured 13 Dec 2026) and its program-change load behaviour was observed (measured 30 Nov 2026); both are carried in below. The architecture and memory map are from the **service manual**, not from a unit |
| I5 | Findings as of | 16 Dec 2026 |

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | from the User Guide and its MIDI chart; the full SysEx bytes live in a separate Lexicon document that was not available | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | the structural finding (the host ROM is **x86**, not 68000), the bulk-dump codec located in the code, and the SysEx family frame carried over from the PCM 90; the PCM 80's own SysEx command bytes are **not yet decoded** | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | a multi-processor design (NEC V40 host + LexiChip-2 + Tacochip + DSP56002 + slave Z80); the full host memory map from the service manual | [hardware.md](hardware.md) |
| S4 | Boot and firmware | the V40 boots straight from a socketed EPROM, power-on diagnostics and key combinations, the error log, and why "custom firmware" means burning a new EPROM | [boot-and-firmware.md](boot-and-firmware.md) |
| S5 | File and filesystem formats | storage mapped; on-media byte layouts not read | [file-formats.md](file-formats.md) |

## Main findings

1. **The host ROM reads as 16-bit x86, not 68000.** The reset vector at ROM offset `0x3FFF0` is `EA 00 00 00 C0`
   = `JMP C000:0000`, and the whole image decompiles cleanly as 8086-family code. The host CPU is a **NEC V40
   (µPD70208)** running the user interface, MIDI and the boot-time download of the DSP side [documented: service
   manual; code].
2. **One 256 KB Host ROM holds everything**: the V40 program and, as downloaded blocks, the DSP56002 code and the
   Z80/LexiChip-2 microcode. The high-entropy, non-x86 regions of the image are that downloaded code and data
   [documented: service manual; code].
3. **The SysEx bulk-dump codec is located** at `FUN_d000_c4c9`: it packs data in 7-byte groups with a running
   checksum — the standard 7-into-8 SysEx packing the documented dump format uses [code].
4. **The ROM 8-bit checksum is 0.** The power-on "ROM Checksum Test" adds the whole ROM and expects an 8-bit sum
   of 0; both images sum to `0x00` exactly, so a hand-built EPROM would need a corrected final byte to pass POST
   [measured, 16 Dec 2026].
5. **The SysEx family frame is known from the sibling PCM 90**: `F0 06 08 00 7F <cmd> … F7`, where `06` = Lexicon
   and `08` = the PCM 90's product id. The PCM 80 uses the same frame shape but **its own product id is not yet
   decoded** [reported (the [PCM 90 editor](https://cycling74.com/tools/lexicon-pcm90-editor)); open question].
6. **Remote control is parameter-level, not panel emulation.** The family's command set includes a **display
   request that returns the front-panel LCD as ASCII** (the screen-read half of a remote panel) plus dumps and
   parameter get/set — but **no front-panel-key injection**. You can read the screen and drive every parameter
   directly; you cannot emulate button presses [reported (the [PCM 90 editor](https://cycling74.com/tools/lexicon-pcm90-editor)); the PCM 80's own set to confirm].
7. **The V40 boots straight from a socketed 27C020 EPROM**; there is no in-field update path for the host code, so
   custom host firmware would mean burning a replacement EPROM [documented: service manual; code].
8. **Documented SysEx**: Lexicon product ID 6, device IDs 0–126, whole-unit bulk dumps (current effect, banks,
   maps, chains and setups) at three speeds, plus SysEx automation — the surface is described in the User Guide but
   its exact bytes are in a separate Lexicon document that was not available [documented].

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).
