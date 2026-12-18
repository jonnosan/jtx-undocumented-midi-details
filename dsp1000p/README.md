# Behringer Virtualizer Pro DSP1000P

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Behringer (Music Tribe) |
| I2 | Model(s) covered | the DSP1000P Virtualizer Pro (dual-engine multi-effects, 1998). Its sibling the DSP2024P shares the data-line scramble and the 8051 + DSP design |
| I3 | Firmware studied | the program EPROM labelled **REV 1.0a** (the only build seen), read in full. All addresses in this folder are for that build |
| I4 | Units examined | none over MIDI: **every MIDI finding here is read from the firmware, untested on a unit**. The program EPROM was dumped off the chip and read off line (18 Dec 2026) |
| I5 | Findings as of | 18 December 2026 |

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | the manual's chart (program change + 11 CCs; it marks SysEx and clock ✕), restated and checked against the code | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | **an undocumented SysEx set** `F0 00 20 32 dd 07 cc F7` — identify, a live read of the two output meters, a state read, and a **whole-unit dump on request**; all from the code | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | the 8051 family part, the DSP host port, the display/key hardware and the serial EEPROM, from the code | [hardware.md](hardware.md) |
| S4 | Boot and firmware | the EPROM, the boot sequence and **two power-on key combinations** (a factory reset and an undocumented version display); no in-field update | [boot-and-firmware.md](boot-and-firmware.md) |
| S5 | File and filesystem formats | the 1 KB serial EEPROM holds all 100 presets and the settings; that is what the dump transmits | [file-formats.md](file-formats.md) |
| S6 | Menu map | the whole front panel from the code and the manual; **no script can drive it** (stock firmware exposes no panel command) | [menu-map.md](menu-map.md) |

## Main findings

1. **An undocumented SysEx command set** the manual's chart denies (it marks SysEx ✕ both ways): frame
   `F0 00 20 32 dd 07 cc F7`, model byte `07`, and four commands — `40` identify, `44` read the two output
   meters live, `45` read the state flags, `4F` **dump the whole unit on request** [code]. `dd` low nibble is
   the channel − 1, bit 5 = any channel, bit 6 = any model, so `7F` addresses any unit [code].
2. **`4F` is a whole-unit backup with no panel action**: it sends the 1 KB EEPROM (all 100 presets and the
   settings) as 147 blocks of 7 bytes packed into 8 (a continuous MSB-first bitstream), ending in the ASCII
   marker `AllOK` [code].
3. **`44` reads the two output level meters** — the DSP words at 0xFA and 0xFB, the same two values that drive
   the front-panel L/R LED ladders [code].
4. **SysEx is send-only**: the one SysEx handler answers only those four query commands and rejects an
   incoming dump; there is no 7→8 unpacker and no bulk EEPROM-write loop anywhere in the image, so the
   manual's dump **receive** mode appears unimplemented in this build (one panel handler left to confirm)
   [code; inferred]. The way back in is **per-preset CCs**: the unit answers a received program change with that
   preset as CCs ending in CC 28 = its own slot, and with store enable on, playing them back stores each preset
   where it came from. The manual's own archive recipe (choose presets with the wheel) does not send the CCs in
   this build [code].
5. **No undocumented channel-voice messages**: only control change (CC 20–30 exactly) and program change
   (0–99 exactly) are acted on; real-time bytes, including clock, are dropped in the UART interrupt [code].
6. **Two power-on key combinations**: EFFECT + STORE held ~2 s is the documented factory reset; a **single
   button held at power-on shows "1.0"**, an **undocumented version display** the manual never mentions. There
   is **no test, self-test or service mode** anywhere in the image [code].
7. **No remote panel in stock firmware** — no SysEx reads the panel or injects a key — but both halves exist in
   RAM: the full panel state (the 2½-digit number, both L/R ladders and the button LEDs) is a 16-byte buffer,
   and the key state is a 2-byte latch. Reaching them needs custom firmware [code; inferred].

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).
