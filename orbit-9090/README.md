# E-mu Orbit 9090 ("The Dance Planet", V1 and V2)

| ID | Item | Value |
|---|---|---|
| I1 | Maker | E-mu Systems (1996) |
| I2 | Model(s) covered | the Orbit 9090 (V1 firmware, 1996) and Orbit V2 (the 9095 EPROM upgrade, OS 2.00, 1997, same hardware and samples). The Planet Phatt and Carnaval are reported to be the same hardware with other OS and sample ROMs [reported], so the hardware notes should apply to them |
| I3 | Firmware studied | **OS V2.00** ("1997 E-mu v2.00"). All firmware addresses in this folder are for that build |
| I4 | Units examined | one Orbit running V2.00 (version reply read over MIDI). Its documented SysEx was used on 5 Dec 2026 and later; the undocumented remote panel was tried on 10 Dec 2026 |
| I5 | Findings as of | 15 Dec 2026 |

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | complete: E-mu's own MIDI specification in the V2 manual | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | the SysEx dispatch table read in full: three undocumented commands, the screen dump and switch press tried on a unit | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | I/O map from the code; chips from a board photo; no schematic or service manual found | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | the reset path and a hidden diagnostics menu from the code (untried); updates are EPROM swaps | [boot-and-firmware.md](boot-and-firmware.md) |

## Main findings

1. **A remote front panel in stock OS 2.00**: `F0 18 0A dd 17 F7` returns the 2 × 16 LCD's 32 characters, the cursor
   position and the LED state; `F0 18 0A dd 19 0s F7` presses Master, Edit, Enter, the Cursor button or turns the data
   wheel one step. The whole Master and Edit menus can be driven from a computer [measured 10 Dec 2026: screen dump and
   Cursor presses]. It is the protocol E-mu documented for the screenless Proteus SoundEngine Music Module (product
   `04`), which the Orbit inherited without it appearing in its own manual [documented for the SoundEngine; code].
2. **Master volume over SysEx**: `F0 18 0A dd 14 vv F7` sets it, `F0 18 0A dd 16 F7` asks for it [code].
3. **The Beats screen can't be reached remotely**: only the physical Master + Edit chord opens it, so MIDI Start/Stop
   and Song Select for Beats need a hand on the panel first [code].
4. **A hidden diagnostics menu**, entered by holding two panel buttons at power-on, very probably both cursor buttons.
   Some of its tests wipe user memory [code; untried].
5. **Nothing else hidden in the SysEx**: the command table's other 31 slots are ignored, and the only universal
   message handled is the documented MIDI Tuning Standard dump [code].

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).
