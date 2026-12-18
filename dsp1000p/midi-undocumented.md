# Behringer DSP1000P: undocumented MIDI

Everything the firmware accepts or sends that the manual's chart does not describe (it marks SysEx ✕ both ways).
All of this is **read from the code and untested on a unit**.

## Summary

- An undocumented **SysEx command set** — `F0 00 20 32 dd 07 cc F7`, five bytes from `F0` to `F7`, no arguments
  — with four commands: `40` identify, `44` read the two output meters, `45` read the state, `4F` dump the whole
  unit [code].
- `4F` is a **whole-unit backup on request**, needing no panel action [code].
- `44` reads the **two output level meters live** (the values behind the front-panel L/R ladders) [code].
- The SysEx surface is **send-only**: every command is a query the unit answers; nothing writes a setting, presses
  a key or reads the panel, and an incoming dump is rejected [code; inferred]. Presets can be restored over MIDI
  only as CCs, one at a time (documented, and present in the code:
  [midi-documented.md](midi-documented.md#backing-up-and-restoring-presets-as-ccs)).

## Messages

Frame: `F0 00 20 32 dd 07 cc F7`. `00 20 32` is Behringer; **`07` is the DSP1000P's model byte** (the DSP2024P's
is `10`). `dd` is the device byte: low nibble = MIDI channel − 1, **bit 5 set = any channel**, **bit 6 set = any
model**, so `7F` reaches any unit. Replies carry the unit's own channel − 1 as `dd` and the same model byte `07`
[code]. The reply's multi-byte payloads are packed 7 data bytes into 8 (a continuous MSB-first bitstream) [code].

| ID | Send | Reply | Function | Tag |
|---|---|---|---|---|
| X1 | `F0 00 20 32 7F 07 40 F7` | `F0 00 20 32 dd 07 00 01 01 F7` | **identify**: subcommand `00`, then `01 01` — likely a version/revision (the power-on display shows "1.0", the label says REV 1.0a) | code; the meaning inferred |
| X2 | `F0 00 20 32 7F 07 45 F7` | `F0 00 20 32 dd 07 05 aa bb F7` | **read the state** (fields below) | code |
| X3 | `F0 00 20 32 7F 07 44 F7` | `F0 00 20 32 dd 07 04` + 8 bytes `F7` | **read the two output level meters**: the DSP words at 0xFA and 0xFB, packed, then three zero pad bytes. These are the same two values that drive the front-panel L/R LED ladders (the panel meter update reads the same two addresses) | code |
| X4 | `F0 00 20 32 7F 07 4F F7` | `F0 00 20 32 dd 07 0F` + 1,176 bytes `F7` (1,184 in all) | **dump the whole unit**: the 1 KB serial EEPROM (all 100 presets and the settings) as **147 blocks of 7 bytes packed into 8**, the last block ending with the ASCII marker `AllOK`. The panel's MIDI page `d` = 2 sends the same thing | code |

### The `45` state reply fields

`aa` and `bb` are two bytes read from the firmware's flags [code]:

| ID | Field | Meaning | Tag |
|---|---|---|---|
| F1 | `aa` bit 0 | IN/OUT (bypass) active (the flag inverted) | code |
| F2 | `aa` bit 1 | Mix mode (the flag inverted) | code |
| F3 | `bb` bit 5 | store enable (MIDI page `S`: CC 28 may store; off at power-on) | code |
| F4 | `bb` bit 4 | Omni on | code |
| F5 | `bb` bits 3–2 | program-change mode (0 off, 1 rx, 2 tx, 3 both) | code |
| F6 | `bb` bits 1–0 | controller mode (0 off, 1 rx, 2 tx, 3 both) | code |

## How it was found

The 32 KB program EPROM was dumped and the **data lines D3 and D4 un-crossed** (the board swaps those two bits
between the EPROM and the CPU; swapping them back gives plain 8051 code — see [hardware.md](hardware.md)), then
decompiled in Ghidra with its 8051 processor. The MIDI input runs through a UART interrupt into a 16-byte ring;
the main loop dispatches by status nibble, and the `Fn` branch is the SysEx parser. That parser compares the
command byte against exactly `40`, `45`, `44` and `4F` and builds each reply; `44`'s DSP reads and `4F`'s EEPROM
read and packing were followed, and the device-byte wildcard bits read off the receive state machine.

Nothing was sent to a unit: every row above is the firmware's behaviour as read, not as measured.

## Open questions

- Whether the `44` meters are pre- or post-processing, and their scaling (not measured).
- Whether the MIDI page `d` = 1 **receive** path exists at all in this build. The request parser rejects an
  incoming dump (command byte `0F`), there is no 7→8 unpacker in the image and the EEPROM-write routine is only
  the preset/settings store — so it appears unimplemented or non-restoring; one panel handler is left to read to
  settle it.
- The exact meaning of the `01 01` in the identify reply.
