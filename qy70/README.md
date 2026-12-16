# Yamaha QY70

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Yamaha (1997) |
| I2 | Model(s) covered | the QY70, a hand-held "music sequencer": a 32-note XG tone generator, a 16-track sequencer with patterns and phrases, and a small arranger. The QY100 is its successor and shares much of the sequencer SysEx format [reported: [doffu0000/qy100-toolkit](https://github.com/doffu0000/qy100-toolkit)] |
| I3 | Firmware studied | **main-CPU mask ROM, Ver 1.10 (29 May 1997)**, 2 MB, read in Ghidra with the H8/300H module. Addresses in this folder are for that build. The firmware's own strings also name **SUB CPU Ver 1.00**, but the sub-CPU ROM was not available to read |
| I4 | Units examined | **none**. Everything here is an off-line read of a ROM image and of maker documents. **Nothing below has been tried on a unit**, and the version on any particular unit may differ from the 1.10 studied |
| I5 | Findings as of | 16 Dec 2026 |

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | the XG tone-generator surface, the native sequencer SysEx and the identity reply, from the List Book | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | the SysEx dispatch read from the code: a **remote event-injection message** into the panel/UI queue, a **factory test-mode entry over SysEx**, and a gated service command; untested on hardware | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | two H8/3002 CPUs, the Yamaha SWP00 tone generator, the main-CPU memory map; from the code and a [reported service-manual chip list](http://sandsoftwaresound.net/yamaha-qy-70-anatomy/); no schematic held | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | a mask ROM with no in-field loader; the factory test mode and its two entry paths | [boot-and-firmware.md](boot-and-firmware.md) |
| S5 | File and filesystem formats | storage mapped; in-SRAM layout not read | [file-formats.md](file-formats.md) |

## Main findings

1. **A SysEx message injects events into the panel/UI queue**: `F0 43 7E 00 xx 7F F7` maps its data byte
   (`0x08`–`0x0E`) to one of seven internal event codes and pushes it into the same event queue the front-panel
   key scanner feeds. It is the *inject* half of a remote panel — limited to those seven codes, not an arbitrary
   key press. **No screen-read command exists**, so the readback half is absent [code].
2. **A factory test mode can be entered over MIDI** with a single SysEx message, `F0 43 10 18 5A 00 F7`: the
   handler sets a flag in battery-backed RAM and reboots, and the unit comes up in test mode. No maker document or
   other project describes this. It is read from the code, **untested on hardware**, and it is a service path that
   can run destructive tests, so it should be treated as dangerous until proven otherwise [code].
3. **The same test mode is reachable from the panel**: hold SONG + PATTERN + the forward (▶▶) key at power-on
   [reported: [Yamaha's FAQ](https://faq.yamaha.com/usa/s/article/U0003450)]. A separate SysEx service command `F0 43 10 xx 5A 01 F7` acts only when a power-on config flag is
   set [code].
4. **Two Hitachi H8/3002 CPUs**: a main CPU (10 MHz) running the whole panel, LCD, MIDI and sequencer out of a 2 MB
   mask ROM, and a sub CPU (12 MHz) with its own ROM driving the tone generator [reported: [service manual, via Drongowski](http://sandsoftwaresound.net/yamaha-qy-70-anatomy/); code
   for the main CPU].
5. **The tone generator is a Yamaha SWP00** (the same AWM2 engine family as the MU50), with its PCM in a separate
   32 Mbit wave ROM — not in the 2 MB image studied [reported: [service manual, via Drongowski](http://sandsoftwaresound.net/yamaha-qy-70-anatomy/)].
6. **The documented MIDI is two worlds in one box**: an XG tone generator on model ID `4C`, and the QY70's own
   sequencer on model ID `5F` (147-byte song/pattern blocks) [documented].
7. **No in-field firmware path**: the main program is a mask ROM, which cannot be reflashed, so changing the
   firmware would mean replacing the chip [code; inferred].

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).
