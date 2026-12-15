# SR18: undocumented MIDI

Everything firmware V1.02 accepts over MIDI beyond the documented dump and restore. Addresses are **image offsets**
in V1.02. SDRAM code runs at image offset − 0x14, and part of the image runs in L1 instruction SRAM (see
[hardware.md](hardware.md)).

**Much of this is now verified on a unit** (15 Dec 2026). Facts read from code and later confirmed on hardware are
tagged `measured`; the rest say `code`.

> **Caution before sending anything.** This firmware is a debug build with its asserts live, so a message a handler
> dislikes may stop the unit with `file.c:line expression` on its LCD. The property commands write without
> replying, so nothing on the wire tells you whether a write worked — you have to observe the effect.

## Summary

| ID | Find | Tag |
|---|---|---|
| X1 | The SysEx parser accepts two headers: Alesis SR18 **and Akai XR20** | code |
| X2 | Six command bytes are accepted; **two (`02`, `07`) are an undocumented parameter interface** | code |
| X3 | **`07` `SYX_CMD_CONTROL_BATCH`**: set properties by ID, in batches; **not gated** on anything | **measured** 15 Dec 2026 |
| X4 | **`02`**: the same, streaming (applied every 4 bytes, before `F7`); not gated | code |
| X5 | `04`, `05`, `06`: the backup's header, data packets and end; **gated on RESTORE mode** | **measured** 15 Dec 2026 |
| X6 | **No read command of any kind**: nothing replies with memory or parameters | code |
| X7 | `03`, the firmware-update command, is **not** accepted by the running application | code |
| X8 | **63 property IDs are known**, so the effects, the per-pad mix and the setup menus can all be set remotely — none of which the manual offers | **measured** 15 Dec 2026 |

## Messages

### Headers

From the byte-by-byte parser at 0x139FC, a state machine that resets to idle on any byte out of place [code]:

| ID | Header | For |
|---|---|---|
| H1 | `F0 00 00 0E 2D <cmd> … F7` | Alesis (`00 00 0E`), product `2D`: the SR18 |
| H2 | `F0 47 6E <cmd> … F7` | Akai (`47`), product `6E`: the XR20 |

### Commands

The dispatch at 0x13A70 accepts exactly these; any other value resets the parser [code]:

| ID | `cmd` | What it does |
|---|---|---|
| C1 | `00` | resets the parser |
| C2 | **`02`** | **streaming property set**: `02` then repeated `<id> <v0> <v1> <v2>`. Its collector (0x13842) acts on every 4 bytes without waiting for `F7`; same value encoding and setter as C6 |
| C3 | `04` | **backup header**: builds `04` plus two NUL-terminated strings, which are the **firmware and boot versions** — one unit sent `V1.02` and `V1.06d` [measured 15 Dec 2026] |
| C4 | `05` | **`SYX_CMD_BACKUP_PACKET`**: the backup's data packets (an assert at `file\restore.c:322` names it) |
| C5 | `06` | **end of backup**: a 2-byte block count checked against the packets received (error 5 on mismatch), then the restore closes |
| C6 | **`07`** | **`SYX_CMD_CONTROL_BATCH`**: sets properties (below) |

The backup commands go through a dispatcher at 0x0D8EE, and `04`'s handler (0x0D72A) requires the filesystem to be
in **RESTORE mode**; the two property commands are gated on nothing [code].

**All six commands are consumed, and none of them requests anything**: the dispatcher branches `< 5` to 0x0D934,
`== 5` to 0x0D864 and `== 6` to a `CALL` of 0x0D790, an ordinary function that decodes the block count [code].

### `SYX_CMD_CONTROL_BATCH` (`07`) — verified on a unit

```
F0 00 00 0E 2D 07   [ 02 <id> <v0> <v1> <v2> ] [ 02 … ] …   F7
```

| ID | Rule | Tag |
|---|---|---|
| B1 | Records are exactly 5 bytes; up to **25** fit in one message (the receive buffer is 128 bytes) | code |
| B2 | Byte 0 of every record must be `02`; anything else aborts the whole batch and nothing after it is applied | code |
| B3 | `<id>` is bounds-checked; an out-of-range id is **skipped and the batch carries on** | code |
| B4 | Value = `v0 \| (v1 << 7) \| (v2 << 14)`, 21 bits, least significant first, **sign-extended** (so negative values work for pan, tuning and dB) | code |
| B5 | Each record is applied and a change notification raised. **No reply, ever** | code |
| B6 | **Nothing set this way is saved.** A power cycle reverts it; only the panel's own save makes a setting persist | **measured** 15 Dec 2026 |

**How it was proven.** `SETUP_MIDI_THRU` (`0x3B`) was chosen because its effect is observable over MIDI alone:
with MIDI THRU on, a note sent to MIDI IN is echoed from MIDI OUT. `02 3B 00 00 00` stopped the echo and
`02 3B 01 00 00` restored it [measured 15 Dec 2026].

### The property IDs

Recovered from the `Property` structs in the image, not guessed — each 24-byte struct holds its **handler** as its
first word (a runtime address, called by the message dispatcher), a pointer to its name at 0x08, and its `Id` at
0x0C. 60 of the 63 handler words are function entries; those of `PROGRAM_SOUND`,
`PROGRAM_MIXLVL` and `PROGRAM_TUNE` are not, and remain unexplained [code]. **63 IDs, a dense ascending run with one gap:**

| ID | Range | Properties |
|---|---|---|
| P1 | `0x01`–`0x13` | `FX_REVERB_` ENABLE, INPUTLEVEL, FILTER0_ENABLE, FILTER0_FREQ, FILTER1_ENABLE, FILTER1_FREQ, FEEDBACK, DAMPING, WIDTH, PREDELAY, NEARLY, EARLYLEVEL, NCOMB, NALLPASS, GATE_ENABLE, GATE_THRESHOLD, GATE_ATTACK, GATE_HOLD, GATE_RELEASE |
| P2 | `0x14`–`0x19` | `FX_COMPRESSOR_` ENABLE, THRESHOLD, ATTACK, RELEASE, RATIO, GAIN |
| P3 | `0x1A`–`0x23` | `FX_EQ_` ENABLE, BAND0_FREQ, BAND0_GAIN, BAND1_FREQ, BAND1_GAIN, BAND1_Q, BAND2_FREQ, BAND2_GAIN, BAND2_Q, BAND3_FREQ |
| P4 | `0x24` | not matched to a name; `FX_EQ_BAND3_GAIN` by position [inferred] |
| P5 | `0x25`–`0x32` | `PROGRAM_` BNK, **PAD (`0x26`)**, SOUND, MIXLVL, MIXPAN, TUNE, AMPLATK, AMPLDCY, AMPLREL, FILTFREQ, ASNMODE, **MIXDEST (`0x30`)**, MIXFXLVL, MIXEQ |
| P6 | `0x33`–`0x38` | `SETUP_RECORD_` QUANTIZE, GATE, SWING, CLICK, CLICKVOL, VELOCITY |
| P7 | `0x39`–`0x3F` | `SETUP_MIDI_` CLOCKIN, CLOCKOUT, **THRU (`0x3B`)**, PGMCHANGE; `SETUP_PANEL_BACKLIGHT`, `SETUP_BATTERY_THRESHOLD`, `SETUP_TEMPO_MODE` |

**Finding the table without knowing the data base.** The names sit contiguously in read-only data, so the
*differences* between their offsets form a signature; a run of pointers sharing those differences locates the
table, and the base falls out of the match. Two traps: the pointers are **strided** by the struct size rather than
adjacent, and **value-name tables** (enum labels such as `SOFT`, `LOUD`, `GROUP1`) have the same shape — they are
told apart by the handler field, a real function address for a property and a small integer for an enum.

### Notes on specific properties

| ID | Finding | Tag |
|---|---|---|
| S1 | **`PROGRAM_MIXDEST` (`0x30`) is the Main/Aux output routing**, and the stored values are **0-based: 0 = Main, 1 = Aux**, where the panel displays 1 and 2 | **measured** 15 Dec 2026 |
| S2 | `PROGRAM_PAD` (`0x26`) selects which pad the other `PROGRAM_*` writes apply to | **measured** 15 Dec 2026 |
| S3 | **There is no MIDI-channel property.** `SETUP_MIDI_*` is exactly CLOCKIN, CLOCKOUT, THRU and PGMCHANGE, and no channel property exists anywhere in the image, so the per-layer channels **cannot be set this way** — only from the panel, or through a restore, whose setup format is now mapped byte by byte ([boot-and-firmware.md](boot-and-firmware.md)) | code |
| S4 | Each `SETUP_*` property is a get/set on one field of the setup the restore carries: e.g. THRU is setup byte `0x03`, BACKLIGHT `0x53` (0 off … 10 full) | code |
| S5 | `PROGRAM_MIXDEST`'s handler stores the value as a raw byte with **no range check** | code |

### What can't be done over MIDI

| ID | Question | Answer | Tag |
|---|---|---|---|
| N1 | Read a parameter or memory | no: both property commands are writes with no reply and no address | code |
| N2 | Get factory patterns, kits or samples out | no. The only outbound bulk path is the backup, which walks the **serial flash** in 64-byte blocks over SPI and skips free blocks: user patterns, songs, setup and user kits. The factory content is on the **parallel flash**, read only by the audio engine's streaming cache | code |
| N3 | Start a firmware update from the running app | no: `03` is not in the dispatch, so only the boot loader takes update blocks | code |
| N4 | Trigger the backup dump remotely | **no known way**, and this is a well-supported negative rather than a proof. No command requests it and none of the 63 properties triggers it. No direct caller of the backup's start or send function was found anywhere, L1 code included; it is probably reached through a pointer in the unplaced data section (hardware.md, A4) | code |

## How it was found

The V1.02 update file was unpacked (see [boot-and-firmware.md](boot-and-firmware.md)) and disassembled with GNU
binutils built for `bfin-elf`, then loaded into Ghidra with a Blackfin module, laid out at its runtime addresses,
and decompiled. The strings came first: this is a debug build, so asserts carry file, line and the
expression itself, and they named `SYX_CMD_BACKUP_PACKET`, `SYX_CMD_CONTROL_BATCH` and the handler
`OnPropetySysEx` (the maker's spelling). The parser, dispatch and handlers were then read from their own entry
points — a linear sweep desynchronises wherever data sits among the code — so each command byte is the value the
code compares against, not a guess.

**The property IDs** came from the `Property` structs in initialised data, located by the difference-signature
method described above.

**The hardware verification** (15 Dec 2026) was done by sending to a unit and observing effects, because nothing
replies: `SETUP_MIDI_THRU` was toggled and the MIDI-THRU echo watched; `PROGRAM_MIXDEST` was changed and the
result heard on the outputs; and the backup format was confirmed by restoring a config and reading the value back
from the panel. Captures were taken before and after each change and diffed.

**Two methodological notes**, both of which cost time here and may save it elsewhere:

- **Prefer a check the data can fail.** The 7-bit packing was settled in one step by asking which scheme makes a
  checksum come out, after reading bytes and finding them "plausible" had pointed the wrong way.
- **Beware a check that cannot fail.** Two different checksum relations on these packets both held perfectly and
  are algebraically the same statement, true of any data whatsoever. It looked exactly like a confirmed
  hypothesis. Which byte was the real checksum had to be settled by behaviour instead.
- **A checksum cannot see where high bits go.** Moving bit 7 between the bytes of one packed group keeps the sum,
  and a packer that inverts its unpacker round-trips anyway. Text in the payload, which never carries bit 7, settles
  the order.
- **A header can shift the code base by a few bytes**, and "every switch-table entry lands in code" stays true.
  Counting how many absolute call targets land exactly on a function prologue is the sharper test.
- **A uniform array makes a wrong data delta look right**: off by a multiple of the record size, it still lands on
  "a valid struct". Pin it by the array's ends, or by what the code does with the address.

## Open questions

| ID | Question |
|---|---|
| Q1 | Which pad index is the kick (a test deliberately set all twelve at once, so the index was never isolated) |
| Q2 | The value range of each property; only `MIXDEST` has been pinned |
| Q3 | The status → message-type tables of the receive dispatch (built at run time; not found in the image) |
| Q4 | The runtime address of the initialised-data section holding the `Property` structs (hardware.md, A4), and through it, what starts the backup |
