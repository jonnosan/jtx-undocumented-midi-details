# Novation Drum Station: boot and firmware

## Firmware images

| ID | Item | Value | Tag |
|---|---|---|---|
| B1 | Program | one 32 KB ROM (`u15`) for the CPU; the DSP's program is in it too and is copied into the DSP at start-up | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)); inferred (that the DSP code lives in `u15`, since the DSP has only internal RAM in MAME's model) |
| B2 | Samples | one 512 KB ROM (`u28`) | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |
| B3 | Versions | MAME's set is labelled **v1.2** (both ROMs). The final production version is **1.3** (documented); the V2 model shipped with 1.3, which fixed a polyphony bug that glitched some sampled sounds (reported, [polynominal.com](https://polynominal.com/novation-drum-station-v2/index.html)) | reported; documented |
| B4 | Distribution | none: Novation never issued firmware files; an upgrade meant a new chip from the dealer | documented |

## Boot sequence

| ID | Step | Tag |
|---|---|---|
| S1 | At power-on the unit starts in Program mode on the last program used | documented |
| S2 | **AUDITION held at power-on** shows the OS version | documented |
| S3 | The CPU loads the DSP's program over IDMA before sound can play | reported ([MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)) |
| S4 | No test mode, service mode or factory-reset combination is documented or reported anywhere we found | inferred (searched 20 Dec 2026) |

## Firmware update

Not possible in the field: the firmware is in ROM, not flash, and the manual says so (documented). Replacing the
program ROM (and, for 1.2 → 1.3, possibly the sample ROM) is the only route; whether the chips are socketed is not
known to us. A custom firmware would be a new 32 KB program image (inferred).

## Open questions

| ID | Question |
|---|---|
| Q1 | Does 1.3 change the sample ROM, or only the program? |
| Q2 | Are there other power-on key combinations (test, initialise)? |
| Q3 | Are the ROMs socketed EPROMs on every version? |
