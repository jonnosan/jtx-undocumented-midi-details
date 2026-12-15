# Orbit 9090: boot and firmware

## Firmware images

| ID | Item | Detail | Tag |
|---|---|---|---|
| F1 | Where it lives | two 256 KB EPROMs (27C2001 type): U23 holds the even bytes ("MSB"), U24 the odd bytes ("LSB"). Interleaved, even byte first, they make one 512 KB 68000 image at address 0 | reported (board photo); code |
| F2 | Version | V2.00 carries the string "1997 E-mu v2.00" near the start of the image | code |
| F3 | Free space | the last ~190 KB of the image (from 0x50B4E to the end) is one run of zeros, almost certainly unused; nothing else free is bigger than 452 bytes | code |
| F4 | Vectors | reset PC 0x2980, initial stack 0xFFFFFE | code |
| F5 | Builds | V1 (the original 9090 firmware, 1996) and V2.00 (the 9095 upgrade kit, 1997). Only V2.00 was read | documented; code |

## Boot sequence

| ID | Step | What happens | Tag |
|---|---|---|---|
| B1 | Reset | starts at 0x2980 | code |
| B2 | Diagnostics check | reads row 2 of the button matrix; **if both of its buttons are held**, jumps to the diagnostics menu (0x5E70) instead of booting. Row 2 holds scanned buttons 3 and 4, and 4 is the remote panel's Cursor, so the two are very probably **both cursor buttons**: the same entry E-mu's Proteus 2000 family is reported to use | code; inferred (which buttons); untried |
| B3 | LCD | HD44780 initialisation (38, 0C, 06, 02, 01) and 7 custom characters loaded into the character RAM | code |
| B4 | Running | the OS; a crash shows "* SYSTEM ERROR * pc=" with the address | code |

**The diagnostics menu** ("DIAGNOSTICS"), as read from the code; nothing here has been run [code]. Expect to leave it
by switching off.

| ID | Item | Needs | Safe for user data? |
|---|---|---|---|
| G1 | 3 Panel, 4 LCD | someone pressing buttons and looking | yes |
| G2 | 6 Program ROM, 7 G/H/Sound ROM | nothing (self-checks) | yes |
| G3 | 9 MIDI | a cable from MIDI OUT to MIDI IN: it sends bytes 0–127 sixteen times and compares what comes back; without the loop it reports a failure | yes |
| G4 | 10 Freq Response, 11 Channel Test, 12 Audio Return | ears or an analyser on the outputs: they only generate tones (5 Hz–19 kHz, channel by channel); nothing is read back | yes |
| G5 | 5 NV RAM | nothing, but after a pass it **re-initialises RAM** (the same routine as Initialize, 0x32B6): user presets, Beats Songs and Master settings are lost | **no** |
| G6 | 1 Auto Cycle, 2 Auto Test | Auto Test runs RAM, Program ROM, Sound ROM and MIDI in a row, so it needs the MIDI loop and **wipes RAM**; Auto Cycle presumably repeats it | **no** |
| G7 | 8 NV Glitch | not traced | assume no |
| G8 | 13 Initialize | | **no**: that is its job |

Back up user presets, Beats data and Master settings over SysEx before running any of the unsafe ones.

## Firmware update

| ID | Topic | Detail | Tag |
|---|---|---|---|
| U1 | Route | **chips only**: there is no flash and no software update path. V1 → V2 was E-mu's EPROM kit 9095, fitted by the owner | documented; reported (kit) |
| U2 | Undo | keep the original EPROMs: putting them back restores the unit | inferred |
| U3 | Checksum | the diagnostics' Program ROM test suggests a stored checksum; whether the boot checks it was not traced | inferred |
| U4 | Sample ROM | separate (the 8 MB card); unchanged between V1 and V2 | documented |

## Open questions

| ID | Question |
|---|---|
| Q1 | Confirm the diagnostics entry on a unit (which two buttons), using only the safe items |
| Q2 | The program-ROM checksum: where it is stored and whether boot verifies it |
| Q3 | V1's image: not read |
| Q4 | Which addresses the sound chips use, and what they are (no schematic found) |
