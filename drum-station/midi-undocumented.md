# Novation Drum Station: undocumented MIDI

**No firmware has been read for this device yet**, so nothing here comes from the code. This page records the one
undocumented detail seen so far, the shape of the SysEx program dump, and what a firmware read should look for.

## Summary

- The manual says only that programs can be saved and loaded as SysEx ("voice parameters"); it gives no format
  (documented).
- A single-program dump begins `F0 00 20 29 02 01 22 07`: Novation's manufacturer ID, then four bytes whose meaning
  is not known. The data after them looks split into 4-bit halves (inferred, from one file).
- Against the usual targets: **test mode**: none known; **screen read**: none known (the display is two 7-segment
  digits and eight LEDs); **button press**: none known. **Not yet looked**: none of these can be settled without
  reading the 32 KB program.

## Messages

### Program dump (seen in a file)

One dump, [Zoe Blade's `Novation_DrumStation.syx`](https://notebook.zoeblade.com/Downloads/SysEx_files/Novation_DrumStation.syx)
(288 bytes, a program edited from the factory "Classic TR-808 V1", per
[her guide](https://notebook.zoeblade.com/DrumStation_guide.html)):

| ID | Bytes | What | Tag |
|---|---|---|---|
| U1 | `F0` | start of SysEx | documented (MIDI) |
| U2 | `00 20 29` | Novation's manufacturer ID | inferred (the ID Novation uses on later products) |
| U3 | `02` | not known; on later Novation products the byte after the ID names a product family | inferred |
| U4 | `01 22 07` | not known: a model, message type or program number are the likely candidates | inferred |
| U5 | 279 bytes, each `00`–`0F` | the program, apparently one 4-bit half per byte (about 140 bytes of data) | inferred |
| U6 | `F7` | end of SysEx | documented (MIDI) |

The all-programs dump (save type `SA`) also carries the MIDI receive and transmit channels (documented); no copy
of one was examined.

## How it was found

By looking at the bytes of a published dump file. No firmware was disassembled and nothing was sent to a unit.

## Open questions

| ID | Question |
|---|---|
| Q1 | The meaning of the four bytes after the manufacturer ID, and the layout of the program data |
| Q2 | Does the unit answer a **dump request**, or does it send only from its Save mode? The manual describes no request |
| Q3 | Is there a test or service mode (a power-on key combination, or a SysEx)? |
| Q4 | Can the display or LEDs be read, or a key pressed, over MIDI? |
| Q5 | What else the MIDI receive routine accepts beyond the chart (the chart marks Local, All Notes Off, Active Sensing and Reset as not recognised) |

Answering these needs the program ROM: MAME disassembles the MN1880, but no Ghidra processor module for it is known.
