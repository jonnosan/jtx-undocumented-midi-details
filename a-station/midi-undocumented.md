# A-Station: undocumented MIDI

What OS 2.1.02 does on MIDI beyond the user guide. **All read from the code; none of it has been tried on a
unit.** Addresses are for OS 2.1.02.

## Summary

| ID | Find | Tag |
|---|---|---|
| X1 | **NRPN 104–107**: edit one field of a packed parameter | code |
| X2 | **CC 90 = Distortion Level** (the manual: no CC); CC 113 and NRPN 24–26 reach "reserved" program bytes | code |
| X3 | NRPN 34–37 and 39 store global bytes the manual marks "future" | code |
| X4 | SysEx product **`41`** accepted as well as `40` | code |
| X5 | No hidden SysEx: only types `00`–`03` and `40`–`43`; no identity reply | code |
| X6 | **A panel combination sends the factory OS out of MIDI OUT** as an update file | code |
| X7 | **The globals dump sends the stored globals, not the live ones**, and the globals are stored only on leaving the mode: an NRPN to a global works at once but doesn't show in a dump | code |

## Messages

### One map for every CC and NRPN

Every CC that isn't special-cased, and NRPN 0–47, goes through one 176-byte table at 0xA4AE: CC *n* → entry *n*,
NRPN *n* → entry 128 + *n*; each entry is a byte offset into the sound (program bytes 0–127, at 0xA280) or the
globals (global byte = offset − 0xA6). It agrees with the manual except [code]:

| ID | Message | Sets | Manual (v1.1) |
|---|---|---|---|
| M1 | **CC 90** | program byte 97, **Distortion Level** | not listed: the manual says distortion level has no CC |
| M2 | CC 113 | program byte 71 | "future" (byte 71 reserved) |
| M3 | NRPN 24, 25 | program bytes 124, 126 | reserved |
| M4 | NRPN 26 | program byte 127: packed parameter 11 (oscillator, source, PW and LFO selectors) | reserved; packed 11 has no listed CC or NRPN |
| M5 | NRPN 34–37, 39 | global bytes 6–9, 11 | "future"; nothing reads them directly, so probably stored and unused |

Special-cased CCs, outside the map: 1 mod, 2 breath, 7 volume, 32 bank (1–4), 64 sustain/arp latch, 98 + 6 NRPN,
120 all sound off, 123–125 and 127 all notes off (value 0 only), 126 all notes off (any value). CC 0, CC 99, CC 38 and
CC 121 do nothing [code].

### NRPN 104–107: packed-field edits

The packed CCs (65, 67, 70, 71, 78, 79, 89) set several bit-fields at once. NRPN 104–107 set **one field** and leave
the rest of the byte alone; the value carries the field number and the setting [code]:

| ID | NRPN | Field width | Value | Fields |
|---|---|---|---|---|
| P1 | 104 | 1 bit | field × 2 + bit | 22 |
| P2 | 105 | 2 bits | field × 4 + value | 17 |
| P3 | 106 | 3 bits | field × 8 + value | 3 |
| P4 | 107 | 4 bits | field × 16 + value | 2 |

The fields are the manual's packed parameters 1–11 (program bytes 0, 5, 6, 78, 79, 80, 88, 121–123, 127) plus a
3-bit field (bits 0–2) and a 4-bit field (bits 3–6) in **program byte 126**, which the manual calls reserved. What
bytes 126, 124 and 71 do in the sound engine is not traced: the engine gets program bytes through bulk copies.

### SysEx

| ID | Item | Detail | Tag |
|---|---|---|---|
| S1 | Products | `40` (A-Station) or **`41`**, very probably the K-Station's ID | code; inferred |
| S2 | Channel | `7F` or the Rx channel | code |
| S3 | Types | `00`–`03` (sound, program, pair, global; 128 or 256 bytes) and `40`–`43` (their requests). `41`/`42` need bank 1–4 and program < 100; `42` an even program | code |
| S4 | OS update types | `7D`/`7E`/`7F` are not handled by the running OS's parser: the same image's boot code takes them, at power-on with MODE SELECT held ([boot-and-firmware.md](boot-and-firmware.md), K1) | code |

### Sending the factory OS (X6)

**In MIDI TX CH mode (MODE SELECT until the Tx channel LED is lit), hold number buttons 4 and 6 together, without 5**:
the OS sends the factory image (flash 0x200000) out of MIDI OUT as a complete update file in the format of
[boot-and-firmware.md](boot-and-firmware.md), U1–U3 [code: 0x3432 tracks buttons 4–6 in that mode only and calls
the sender at 0x10DC]. It only sends; nothing is written. A recording of it is that unit's factory OS, and its
version bytes say which OS it is.

The mode numbers in the code: 0 Program, 1 MIDI Rx channel, 2 MIDI Tx channel, 3 Utility, 4 Save; MODE SELECT
steps down and wraps from 0 to 4 [code]. Panel keys reach the OS as ASCII codes: `0`–`9` the number buttons, `S`
MODE SELECT, `P` +, `N` −, `D` DEMO [code].

### Live and stored globals (X7)

| ID | Item | Detail | Tag |
|---|---|---|---|
| G1 | NRPN 0–47 | CC 98 (number) then CC 6 (value) writes the live value at once; the only gate is the channel | code |
| G2 | Storing | the globals are written to flash (0x21FF00) **only when MODE SELECT leaves the Rx, Tx or Utility mode**, or when a global dump (type `03`) is received with memory protect off | code |
| G3 | The globals dump | type `03` (and request `43`) sends the 256-byte **page in flash**, not the live values | code |
| G4 | So | an NRPN to a global (e.g. 40, master tuning) takes effect but a dump shows the old value until the mode is left with MODE SELECT. This fits the measured D8 in [midi-documented.md](midi-documented.md) | code; inferred (that D8 is this) |

## How it was found

Novation's OS 2.1.02 update file was decoded into its 43,008-byte program image (see
[boot-and-firmware.md](boot-and-firmware.md)), then disassembled with GNU binutils built for `h8300-elf` and decompiled in Ghidra with an H8/300H processor
module. The receive path was followed from the serial interrupt to the parser's tables (one 6-byte entry per status: handler,
data bytes, flags), and the CC/NRPN map read off its table. The documented CC column was then checked on the unit
(68 CCs each set exactly the program byte the manual says), which is good evidence the map was read right.

## Open questions

| ID | Question |
|---|---|
| Q1 | What the unit transmits: which CCs/NRPNs the panel sends, and clock out on `IS`/`ES` |
| Q2 | What program bytes 71, 124 and 126 do |
| Q3 | Whether product `41` is the K-Station |
| Q4 | Everything above on a unit (NRPN 104–107, CC 90, X6 and X7 first) |
| Q5 | The other SysEx senders (bank, sound and pair dumps) and the clock-out path |
