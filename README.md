# jtx-undocumented-midi-details

What studio hardware does over MIDI beyond what its makers documented, and how the hardware is put together.

Most MIDI gear ships with a MIDI implementation chart and, sometimes, a SysEx document. The firmware usually does more:
remote front panels, disk and memory commands, diagnostics, a debug monitor left in the boot code. This repo
records what we find when we read a device's firmware and try the results on a real unit, so that other owners
and tool writers don't have to repeat the work.

Every device gets one folder, laid out the same way (see [Device folders](#device-folders)).

## Devices

| ID | Device | Maker | Firmware studied | CPU | Documented MIDI | Undocumented found | Memory map | Boot / update | Updated |
|---|---|---|---|---|---|---|---|---|---|
| D1 | [E6400 (EIV Classic family)](e6400/) | E-mu Systems | EOS 4.62 (Classic), boot v2.0a; 4.10a and 4.61 compared | Motorola 68020 (68C020), 25 MHz, no FPU | yes: E-mu's EOS SysEx Draft #30, EOS 4.0 manual | **remote front panel** (product `7F`: keys, wheel, LEDs, screen dump, lockout, message boxes), remote disk catalogue / load / save, screen read, open-loop preset dump | yes (code-derived, most regions high confidence) | complete boot block; floppy update path and image format | 16 Dec 2026 |
| D2 | [Orbit 9090 (V1 / V2)](orbit-9090/) | E-mu Systems | OS V2.00 | Motorola 68000 (MC68HC000), 10 MHz | yes: the V2 manual's MIDI specification | **remote front panel** (screen dump, switch press: the Proteus SoundEngine protocol, undocumented for the Orbit), master volume; whole image read, nothing else hidden; Beats MIDI Out on ch 16 (pan as CC 16); Song format and 28 factory Songs | I/O, both sound chips and the RAM layout from the code; no schematic | boot checks, factory values, ROM checksum (diagnostics only), hidden diagnostics menu; updates are EPROM swaps | 15 Dec 2026 |
| D3 | [Studio Bridge](studio-bridge/) | TASCAM | V1.00 on the unit; V1.01 image de-substituted and disassembled; TASCAM's settings-panel and update apps | Analog Devices Blackfin (`M24R_A` Model 24 variant) | yes: owner's and DAW-control manuals; the chart is wrong about Start/Stop | **USB vendor control channel**, dispatch mapped from the firmware: reads (identity, sample rate, levels, **record-arm state**) and a **virtual key press** (transport/MENU/F-keys/dial, verified); no arm setter; `3A` sets the serial; can freeze the unit | yes (from the image) | Blackfin LDR image (byte-substituted), **power-on service combos** (REC1+REC2 = test mode, STOP+REW = update), factory test mode | 15 Dec 2026 |
| D4 | [SR18](sr18/) | Alesis | V1.02 (only release; serves the Akai XR20 too) | Analog Devices Blackfin (L1 layout of an ADSP-BF531) | yes: reference manual (dump and restore only); the chart is wrong about real-time and SPP reception | **set-any-parameter SysEx** (`07` CONTROL_BATCH, `02` streaming) with **all 63 property IDs**, Akai header; no read path. **Verified on a unit**. Every received message traced: **no remote front panel**, no MIDI pattern/song select, SPP received while stopped, an MTC-as-program-change bug | complete runtime map from the image's **boot-stream headers** | **power-on keys** (a hidden SOUNDROM version page; no test mode); the **backup filesystem and all five file types decoded** (setup, pattern, song, drum kit, bass program) — a config can be built off line and written to the unit | 16 Dec 2026 |
| D5 | [A-Station](a-station/) | Novation | OS 2.1.02 (the last) | Hitachi H8/300H (H8/3003 reported) + DSP56362 | yes: user guide v1.1 and the OS 2.1.02 notes | **NRPN 104–107 packed-field edits**, CC 90 = distortion level, a second product ID; Start the only transport used; a **hidden factory-OS send** (Tx mode, 4 + 6); the globals dump reads stored, not live, values; **the transmit side**: every panel edit sent as the CC/NRPN it is received on, Local off = sent but not applied, clock out only on `IS`/`ES`, never bend/pressure/Start/Stop. From the code | image layout, running memory map (factory and updated OS, banks, globals), MIDI input path | OS runs from RAM; loader inside the image; **factory-OS restore** at power-on (DEMO); update file with its checksums | 15 Dec 2026 |
| D6 | [TT-606](tt606/) | Cyclone Analogic | RezOSDrum v1.0 (not read) | not studied | yes: the manual's chart; RS/CP notes swapped | **the backup and restore protocol** run without Cyclone's app: connect, TAP unlock, pattern and track formats | not studied | not studied | 15 Dec 2026 |
| D7 | [TD-3](td-3/) | Behringer | 1.3.7 read in full, 1.2.6 compared (the unit runs 1.2.6) | GigaDevice GD32F350 (Arm Cortex-M4) | quick start guide only; no SysEx documented | **the whole SysEx dispatch**: a pattern-wipe command, a pitch-CV calibration mode, a mode query, a loader command accepted under any Behringer model ID, test-mode LED tests; omni CCs, a variant-only CC 74, USB–DIN bridging. Mostly tried on a unit | yes (flash, RAM, peripherals, settings EEPROM) | update file format (nibble packing); the app read-protects its own flash | 15 Dec 2026 |
| D8 | [DEQ2496 (Ultracurve Pro)](deq2496/) | Behringer | 2.5 (V2 hardware) read in full; 1.4 (V1) unpacked | Analog Devices Blackfin ADSP-BF531 + 2 × SHARC (V1: ARM) | yes: Behringer's SysEx document V1.4 and the manual's chart; several differences | **five self-sent streams** (meters, both gain reductions, the 61-band RTA, the measured sample rate), `62` send-everything as NRPN, and **the edit buffer mapped** so every setting reads back. Tried on a unit | external bus (flash, both SHARCs), the LCD drive, peripherals | update format for both hardware versions; **power-on keys** including a factory test and a hidden boot-logo editor | 15 Dec 2026 |
| D9 | [opsix](opsix/) | Korg | OS 3.1.2 (the synth program and its three panel MCU images) | Raspberry Pi Compute Module 3 (BCM2837, Linux) + 3 × STM32F0 | yes: owner's manual chart; MIDI-CI Property Exchange files | **a network API over the USB port** (TCP 50000, protobuf RPC over ZeroMQ): any parameter by path, notes, files, sound library; schema rebuilt from the program; a factory-test SysEx. From the code, **untried** | program and panel-MCU addresses; eMMC partitions; no schematic | update file (md5s, no signature), **power-on keys** by matrix position (USB Boot Mode, factory tests), sound-file container | 16 Dec 2026 |
| D10 | [Yamaha QY70](qy70/) | Yamaha | main ROM V1.10 (mask ROM); the sub-CPU and wave ROMs not dumped | two Hitachi H8/3002 (main 10 MHz, sub 12 MHz) + Yamaha SWP00 tone generator | yes: owner's manual and List Book (XG model `4C`; native sequencer model `5F`, 147-byte blocks) | **a remote event-injection message** (`F0 43 7E 00 xx 7F F7` pushes one of 7 codes into the panel/UI event queue the key scanner feeds) and **a factory test-mode entry over MIDI** (`F0 43 10 18 5A 00 F7`, sets a flag and reboots), plus a gated service command — all from the code, untested; **no screen-read command** (the inject half of a remote panel only) | host map from the code: sub-CPU port, T6963C LCD, key matrix, two SRAM banks; sub-CPU ROM not dumped | mask ROM, no in-field loader; test mode; custom firmware = replace the chip | 16 Dec 2026 |
| D11 | [PCM 80](pcm80/) | Lexicon | Host ROM V1.10 (V1.00 compared); a debug build | NEC V40 (µPD70208, 8086-family x86, 10 MHz) + Motorola DSP56002 + LexiChip-2/Tacochip + a slave Z80 | yes: User Guide (SysEx whole-unit bulk dump, "Dynamic MIDI" patch sources) | **the host ROM reads as x86, not 68000** (the key to reading it); the bulk-dump codec located; ROM checksum = 0; the SysEx family frame from the sibling PCM 90 — a **display request returns the LCD as ASCII** (the screen-read half of a remote panel) and the set is dumps + parameter get/set with **no button injection** (a parameter remote, not panel emulation); the PCM 80's own product id and full command set still to decode | full host V40 map from the service manual (ROM `$C0000`, DRAM, PCMCIA, DSP host port, Z80 bus, battery SRAM) | boots from a socketed 27C020; POST, a 20-record error log, power-on button combos; custom firmware = burn a new EPROM | 16 Dec 2026 |
| D12 | [QuadraVerb Plus](quadraverb/) | Alesis | the "Plus" OS EPROM, v2.03 (v2.00 compared) | Intel MCS-51 (8051/8031-class) | yes: owner's manual and Plus addendum; the SysEx program format is the one Bob Page documented in 1989 | **the firmware receives MIDI notes** (Note On `0x90`, Note Off `0x80`), which is how the Plus Resonators are played — the note is a ROM table lookup (its contents not yet decoded); no screen-read or button-inject command | 8051 code EPROM; the reverb DSP and program store in external data space (MOVX); no schematic | socketed EPROM (the Plus is itself an EPROM swap); no loader; custom firmware = burn a new 27C512 | 16 Dec 2026 |
| D13 | [TR-8](tr-8/) | Roland | system program v1.61 (both the main application and the audio-DSP/second processor) | two Roland ESC2 (ARMv7-M / Cortex-M3 class): main application + audio DSP + USB/MIDI | yes: MIDI chart v1.11 (notes, CCs, program change, clock) — the chart's "no SysEx" is false | the **SysEx surface the chart denies, now fully enumerated**: on the main app an **Identity Reply**, an undocumented `F0 00 20 7F cc` host-sync/transport handler, and a stubbed Roland DT1/RQ1 with one live `70 xx` raw-write range; on the second processor a **bidirectional Roland model-`3C` channel** that reads and writes the audio-DSP memory. Plus a **factory test mode** and the power-on **service-mode entries**. From the v1.61 image, untested here; otherwise reverse-engineered in depth by prior art | summary (two ESC2, SDRAM, SPI flash) + the app/DSP work-split and the model-`3C` DSP memory map; full application map in prior art | four-module update container (LZSS, byte-sum, **no signature**), USB-mass-storage update, power-on updater/service entries, a test mode | 16 Dec 2026 |
| D14 | [MiniBrute 2S](minibrute-2s/) | Arturia | update `1.0.18.73` read in full, `1.0.12.37` compared (one file serves the MiniBrute 2 and 2S) | STM32F103xC-class (Arm Cortex-M3) | no chart and no SysEx spec published; the documented MIDI is prose only (follows clock; settings via the MIDI Control Center) | the **"MCC v2" SysEx control protocol** enumerated from the dispatch (`F0 00 20 6B <dev> 42 <cmd> <pr> <p> <c> …`): the full command set incl. undocumented commands, **five undocumented page-`0x41` parameter slots** beyond community editors, an **undocumented remote-LED command** (`42 02 7D 7D 0B <idx>`), and a universal Identity Reply; **no panel read / scan-inject**, and **no flash/bootloader command in the dispatch**. All from the image, untested on a unit | from the code: STM32F1 peripheral map, the SysEx/USB/panel/CV blocks; no schematic | ASCII-hex `.led` container (18-byte header + Cortex-M image at `0x08000000`); installed via MCC; the write/loader path not established; no signature beyond a candidate trailer checksum | 16 Dec 2026 |
| D15 | [volca bass](volca-bass/) | Korg | System Updater 1.02 (2019) read in full | ARM Cortex-M3 (Korg house part `XV09211YNPV25U`, 10 MHz) | MIDI chart v1.01 (receive only; it marks **every Transmitted column ✕ and SysEx ✕/✕**) | against that chart: a **full MIDI transmitter** (clock, Start, Stop, Song Position, Active Sensing) feeding an **unpopulated MIDI OUT** footprint, and a complete **Korg SysEx librarian** (`F0 42 3<g> 00 01 1F …`) with **dump and load** of all data and each of eight 256-byte patterns, plus Identity and Search replies — the **load side receives on MIDI IN, so a host can write patterns into a stock unit**. All from the image, untested on a unit | from the image + service manual: flash `0x0`, SRAM, the MIDI UART, the SYNC-IN edge interrupts | **firmware ships as audio played into SYNC IN** (monotribe-lineage BFSK, `KORG SYSTEM FILE` packets, checksummed); the in-app receiver writes flash; three SYNC modes (step / update / self-test); a factory **test mode** (Play+Rec+VCO2) | 16 Dec 2026 |
## What is never here

- **No firmware images**, stock or decoded, and no factory samples or presets. Where we read an image we give its
  version, size and SHA-256 so you can check your own copy, and a link only when the file came from the maker.
- **No manual text.** Manufacturers' documents are cited, and their facts restated in our own tables and words.
- Nothing about any one owner's unit beyond what it showed us (no serial numbers).

## Provenance

Every fact carries one of these tags, in a table column or in brackets after the sentence:

| ID | Tag | Meaning |
|---|---|---|
| P1 | **documented** | stated by the maker in a named document (see the device's `sources.md`) |
| P2 | **code** | read from the firmware; an address is given where it helps (addresses are for the build named in the device's README) |
| P3 | **measured** | tried on a real unit, with the date |
| P4 | **inferred** | our conclusion from the above, not checked directly |
| P5 | **reported** | someone else's finding (a forum, another project), cited |

"Measured" is the one that says a message has actually been sent to a unit. Code-read findings are usually right
about *what* a handler does and less reliable about *what it is for*.

## Device folders

| ID | File | What it holds |
|---|---|---|
| F1 | `README.md` | the device, the firmware studied, the status of each part, the main findings |
| F2 | `midi-documented.md` | the maker's own MIDI implementation, restated, with where the unit differs from it |
| F3 | `midi-undocumented.md` | everything found beyond the documents |
| F4 | `hardware.md` | specifications, chips, memory map, interrupts |
| F5 | `boot-and-firmware.md` | the boot sequence, power-on key combinations, the update path and image format |
| F6 | `file-formats.md` | the storage medium and filesystem, and the byte layout of each stored item of user data |
| F7 | `sources.md` | documents, firmware builds read, tools, prior art |

[`TEMPLATE/`](TEMPLATE/) has the skeletons; `python3 check.py` checks that every device folder follows them.

## How this is made

The research is done in Jonno's home studio: firmware read in Ghidra, findings tried on the studio's own units over
MIDI. The reverse engineering and the writing are done by Claude (Anthropic's AI model) working in Claude Code
sessions, directed by Jonno. Treat untagged or "inferred" claims accordingly, and corrections are welcome as issues.

## License

[CC0 1.0](LICENSE): no rights reserved. Use any of it for anything.
