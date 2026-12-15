# SR18: undocumented MIDI

Everything firmware V1.02 accepts over MIDI beyond the documented dump and restore. **All of it is read from the
code; none of it has been sent to a unit.** Addresses are image offsets in V1.02 (which are also the runtime code
addresses).

> **Caution before sending anything.** This firmware is a debug build with its asserts live, so a message a handler
> dislikes may stop the unit with `file.c:line expression` on its LCD (useful for mapping, but it halts the box).
> The property commands below write without replying, and their IDs are not yet known, so a batch can be formed but
> not aimed.

## Summary

| ID | Find | Tag |
|---|---|---|
| X1 | The SysEx parser accepts two headers: Alesis SR18 **and Akai XR20** | code |
| X2 | Six command bytes are accepted. The manual describes only the backup they carry, never the bytes; **two (`02`, `07`) are an undocumented parameter interface** | code |
| X3 | **`07` `SYX_CMD_CONTROL_BATCH`**: set properties by ID, in batches; **not gated** | code |
| X4 | **`02`**: the same, streaming (applied every 4 bytes, before `F7`); not gated | code |
| X5 | `04`, `05`, `06`: the backup's header, data packets and end; **gated on RESTORE mode** | code |
| X6 | **No read command of any kind**: nothing replies with memory or parameters | code |
| X7 | `03`, the firmware-update command, is **not** accepted by the running application | code |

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
| C2 | **`02`** | **streaming property set**: `02` then repeated `<id> <v0> <v1> <v2>`. Its collector (0x13842) acts on every 4 bytes without waiting for `F7`; value = `v0 \| v1<<7 \| v2<<14`, **sign-extended from 21 bits** (so negative values work), passed to the same setter as C6 |
| C3 | `04` | **backup header**: `BackupStart` (0x00018) builds `04` plus two NUL-terminated strings |
| C4 | `05` | **`SYX_CMD_BACKUP_PACKET`**: the backup's data packets (an assert at `file\restore.c:322` names it; the constant compared is 5) |
| C5 | `06` | **end of backup**: a 2-byte block count checked against the blocks received (error 5 on mismatch), then the restore closes (0x0D790) |
| C6 | **`07`** | **`SYX_CMD_CONTROL_BATCH`**: sets properties (below) |

The backup commands go through a dispatcher at 0x0D8EE (`04` → 0x0D72A, `05` → 0x0D864, `06` → 0x0D790) and
0x0D72A requires the filesystem to be in **RESTORE mode**; the two property commands are gated on nothing [code].

**Backup data packets (`05`)** are 70 bytes: a sequence number, the block index, 64 bytes of serial flash and a
complemented checksum, in the **eighth-byte-carries-the-high-bits** packing (codec at 0x136D0) [code].

### `SYX_CMD_CONTROL_BATCH` (`07`)

From the parser at 0x0D2DE [code]:

```
F0 00 00 0E 2D 07   [ 02 <id> <v0> <v1> <v2> ] [ 02 … ] …   F7
```

| ID | Rule |
|---|---|
| B1 | Records are exactly 5 bytes, as many as fit in the message |
| B2 | Byte 0 of every record must be `02`; anything else aborts the whole batch (error 5) and nothing after it is applied |
| B3 | `<id>` is an unsigned index into the property table, bounds-checked (0x0D08C); an out-of-range id is skipped and the batch carries on |
| B4 | Value = `v0 \| (v1 << 7) \| (v2 << 14)`, 21 bits, least significant first |
| B5 | Trailing bytes short of a record are ignored; an empty batch is accepted and does nothing |
| B6 | Each record goes to the setter at 0x0D12C: look up, call the property's handler, then a change notification. No reply |

### The properties

The image names **about 63 properties** [code: strings]:

| ID | Group | Names |
|---|---|---|
| G1 | Pad and sound | `PROGRAM_BNK`, `_PAD`, `_SOUND`, `_TUNE`, `_ASNMODE` |
| G2 | Mixer | `PROGRAM_MIXLVL`, `_MIXPAN`, `_MIXEQ`, `_MIXDEST`, `_MIXFXLVL` |
| G3 | Voice | `PROGRAM_AMPLATK`, `_AMPLDCY`, `_AMPLREL`, `_FILTFREQ` |
| G4 | Reverb | 19 × `FX_REVERB_*` (input level, two filters, feedback, damping, width, pre-delay, early reflections, comb and allpass counts, a gate) |
| G5 | Compressor | 6 × `FX_COMPRESSOR_*` (threshold, attack, release, ratio, gain) |
| G6 | EQ | 4 bands: `FX_EQ_BAND0..3_FREQ` / `_GAIN`, `BAND1_Q`, `BAND2_Q` |
| G7 | Setup | `SETUP_MIDI_CLOCKIN`, `_CLOCKOUT`, `_THRU`, `_PGMCHANGE`; `SETUP_RECORD_QUANTIZE`, `_GATE`, `_SWING`, `_CLICK`, `_CLICKVOL`, `_VELOCITY`; `SETUP_TEMPO_MODE`, `SETUP_PANEL_BACKLIGHT`, `SETUP_BATTERY_THRESHOLD` |

**The IDs are not known yet.** The names are string literals in compiler order, not ID order, and nothing in the
image references them directly. The table is built at run time (registration at 0x0D478 stores each property at
`table[prop->Id]`, with the `Id` at offset 0x0C of the property struct), so the IDs are in the property structs in
the image's initialised data and are recoverable; that work isn't done [code].

### What can't be done over MIDI

| ID | Question | Answer | Tag |
|---|---|---|---|
| N1 | Read a parameter or memory | no: both property commands are writes with no reply and no address | code |
| N2 | Get factory patterns, kits or samples out | no. The only outbound bulk path is the backup (`BackupSend`, 0x000E2), which walks the **serial flash** in 64-byte blocks over SPI (opcode `03`, the standard SPI NOR read) and skips free blocks: user patterns, songs, setup and user kits, exactly what the manual says. The factory content (multisamples, factory programs and kits, effect presets) is on the **parallel flash**, read only by the audio engine's streaming cache | code |
| N3 | Start a firmware update from the running app | no: `03` is not in the dispatch, so only the boot loader takes update blocks | code |

The one candidate left for a request/read is `06`'s consumer, which wasn't found [code].

## How it was found

The V1.02 update file was unpacked (see [boot-and-firmware.md](boot-and-firmware.md)) and disassembled with
GNU binutils built for `bfin-elf`. The strings came first: asserts with file, line and expression named
`SYX_CMD_BACKUP_PACKET`, `SYX_CMD_CONTROL_BATCH` and the handler `OnPropetySysEx` (Alesis' spelling). The parser,
dispatch and handlers were then read from their entry points; each command byte is the value the code compares
against, not a guess.

## Open questions

| ID | Question |
|---|---|
| Q1 | The property IDs and ranges (from the property structs in initialised data) |
| Q2 | What consumes `06`, and whether anything reads |
| Q3 | Everything here on a real unit (which would also show what an assert looks like on the LCD) |
| Q4 | The status → message-type tables of the receive dispatch (built at run time; not found in the image) |
