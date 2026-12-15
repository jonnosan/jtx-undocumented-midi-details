# Yamaha QY70: undocumented MIDI

Everything the Ver 1.10 firmware accepts that no Yamaha document for the QY70 describes. The headline is a single
SysEx message that drops the unit into its factory **test mode**. **Nothing here has been tried on a unit**, and
the test-mode entry in particular is a service path that can run destructive operations.

## Summary

- **A factory test-mode entry over SysEx**: `F0 43 10 18 5A 00 F7`. The receive handler sets a flag in
  battery-backed RAM (at `0x600ee1`) and reboots; with the RAM magic present, the unit comes up in test mode
  [code]. This is read from the code, **untested on hardware**, and found in no maker document or other project.
- The same test mode is also entered by a **power-on key combination** (SONG + PATTERN + the ▶▶ forward key),
  which is the documented/reported service route [reported].
- The SysEx receive dispatch keys on the Yamaha ID `43` and branches to the XG (`4C`), native sequencer (`5F`), a
  `7E`-form message, and the test-mode entry; the role of the `7E` form is not yet read [code].

## Messages

### SysEx receive dispatch

The receive handler (`FUN_03ccbc`) keys on the Yamaha manufacturer ID `43` at message byte 1 and branches by the
model/form byte:

| ID | Incoming | Handler | What it is | Tag |
|---|---|---|---|---|
| U1 | `F0 43 2n 4C …` | `0x48a3a` | XG parameter change (documented XG, model `4C`) | code; documented |
| U2 | `F0 43 3n 4C …` | `0x48b3e` | XG bulk dump / block (documented XG, model `4C`) | code; documented |
| U3 | `F0 43 <device> 5F …` | `0x5ce14` | native sequencer bulk dump / receive (documented, model `5F`, 147-byte SEQ blocks) | code; documented |
| U4 | `F0 43 7E 00 xx 7F F7` | `0x03cede` | a Yamaha `7E`-form message; **role not yet read** | code |
| U5 | **`F0 43 10 18 5A 00 F7`** | sets flag `0x600ee1 = 1`, then **reboots** | **undocumented test-mode entry** (see below) | code; untested on hardware |

### The test-mode entry (U5)

| ID | Item | Value | Tag |
|---|---|---|---|
| T1 | Message | `F0 43 10 18 5A 00 F7` | code |
| T2 | Effect | the handler writes `1` to the test-entry flag at `0x600ee1` (in the 32 KB battery-backed work RAM) and reboots | code |
| T3 | Result | on the next boot, with the RAM magic present, the firmware starts in its factory **TEST** mode instead of normally | code; inferred |
| T4 | Risk | test mode can run RAM read/write tests and a **Factory Set** (reset of user memory); treat the whole path as **destructive until proven otherwise** | code; inferred |

What the test mode shows and does, and the second (panel) way in, are in
[boot-and-firmware.md](boot-and-firmware.md).

## How it was found

- The 2 MB main-CPU mask ROM (Ver 1.10) was read in Ghidra with the H8/300H module. The SysEx receive handler
  `FUN_03ccbc` branches on the manufacturer ID `43` and then on the model/form byte; the branch targets in the
  table above were read from that dispatch [code].
- The `18 5A 00` branch does not reach any tone-generator or sequencer code: it writes the test-entry flag at
  `0x600ee1` and triggers a reboot. The address `0x600ee1` sits in the 32 KB battery-backed work RAM
  (`0x600000`–`0x607FFF`), so the flag survives the reboot [code].
- The panel entry (SONG + PATTERN + ▶▶ at power-on) is corroborated by prior art: a reported Yamaha service note,
  and a MAME change that pinned the boot-time key check to a read of the key-matrix latch at `0x480000` [reported].

## Open questions

| ID | Question |
|---|---|
| Q1 | Confirm on a unit that `F0 43 10 18 5A 00 F7` enters test mode: send it, observe the screen, and run **no** write or Factory-Set item (read-only) |
| Q2 | What the `7E 00 xx 7F F7` handler (U4) does |
| Q3 | Whether the code matches the reported quirk that XG (`4C`) dump/parameter **requests** are ignored while the `5F` sequencer dump answers |
| Q4 | Read the MAIN and SUB ROM versions off a real unit (the test mode shows them); is it the 1.10 studied here? |
| Q5 | The sub-CPU ROM, which would map the tone-generator command path and the SWP00 driver, has not been read |
