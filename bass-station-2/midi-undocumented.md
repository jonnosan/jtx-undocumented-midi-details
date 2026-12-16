# Bass Station II: undocumented MIDI

What the firmware does on MIDI beyond Novation's documents. **All read from the firmware images; none tried on a
unit.** Anchored on the AFX build **4.14.19 (675)**, with the pre-AFX build (reports v1.605), **4.14 (673)** and
**4.15 (696)** compared to date each feature. "Since (diff)" means the version was pinned by comparing those
images; "Since (guide)" means the oldest image read already had it, so the date is Novation's, not ours.

## Summary

| ID | Find | Since | Tag |
|---|---|---|---|
| X1 | The SysEx dispatcher reads **byte[5] as a message-CLASS selector**: `0x33`, `0x70`, `0x71`, `0x74`, `0x75` — the documents only ever show `0x33` | ≤pre-AFX | code |
| X2 | **`F0 00 20 29 00 71 00 33 F7` reboots the synth into its update bootloader** (sets a battery-backed flag, then a CPU reset); it is the first message of every firmware file | ≤pre-AFX | code |
| X3 | Class `0x70` = a **device-info query** that replies with two packed 32-bit fields | ≤pre-AFX | code |
| X4 | Class `0x74` = **tuning-table transfer**, class `0x75` = **commit RAM→flash** (page erase + write) | ≤pre-AFX | code |
| X5 | Undocumented class-`0x33` commands: **`04`/`44`** flash config block write/read, **`45`** settings write, **`46`** per-parameter transmit flags | ≤pre-AFX | code |
| X6 | **`50`** = set the AFX overlay bank over SysEx (the SysEx twin of NRPN 0:112) | v4.14 (diff) | code |
| X7 | v4.15 adds an **eight-command overlay-editor block `51`–`58`**, including **read-back** commands (`54` reads a 16-byte config slot, `58` reads a state byte) | v4.15 (diff) | code |
| X8 | The BS2 **answers a Universal Device Identity Inquiry** (undocumented) | ≤pre-AFX | code |
| X9 | The AFX overlay commands `49`–`4F` were **added in v4.14** (absent in the pre-AFX image); their 106-byte body decodes to an 81-byte slot ([file-formats.md](file-formats.md)) | v4.14 (diff) | code |
| X10 | **No remote front panel**: nothing reads the 7-segment display or injects a panel key over MIDI | all | code |

## Messages

### The message-class selector (byte[5])

Every frame is `F0 00 20 29 00 <class> …`. After matching the 5-byte prefix `F0 00 20 29 00`, the dispatcher
switches on byte[5]. The set is byte-identical across the pre-AFX and all AFX builds [code]:

| ID | byte[5] | class | what it does | tag |
|---|---|---|---|---|
| C1 | `0x33` `'3'` | the documented patch/config/overlay command set (byte[6] = proto 0, byte[7] = command) | code |
| C2 | `0x70` `'p'` | device-info query → a `0x70` reply, 19 bytes, two nibble-packed 32-bit fields (version / serial, not confirmed) | code |
| C3 | `0x71` `'q'` | **reboot into the bootloader** (see X2 and [boot-and-firmware.md](boot-and-firmware.md)); gated on length ≥ 9, byte[6] = 0, byte[7] = `0x33` | code |
| C4 | `0x74` `'t'` | tuning-table transfer: length 7 = request (24-byte reply), 9 = set one entry, 264 = bulk-load 128 14-bit values | code |
| C5 | `0x75` `'u'` | commit RAM→flash (unlock, page-erase, word-write loop) | code |

Any other byte[5] value is dropped.

### Undocumented class-`0x33` commands (byte[7])

Alongside the documented commands ([midi-documented.md](midi-documented.md)), these are present but undocumented
[code]:

| ID | cmd | behaviour | since |
|---|---|---|---|
| D1 | `04 <16 bytes>` | write a 16-byte configuration block to flash | ≤pre-AFX |
| D2 | `44` | read that 16-byte configuration block back (18-byte reply, command echoed as `04`) | ≤pre-AFX |
| D3 | `45 …` | write a settings value, sub-indexed by byte[8] | ≤pre-AFX |
| D4 | `46 <f>` | enable/disable the 76 per-parameter "active" flags (a transmit/stream enable) | ≤pre-AFX |
| D5 | `50 nn` | set the AFX overlay bank (internal parameter 0x68 = NRPN 0:112 over SysEx) | v4.14 (diff) |
| D6 | `51`–`58` | v4.15 overlay-editor block over a 25×16-byte overlay-config table: `51` clear-all, `52` clear-one, `53` write-16, **`54` read-16 back** (26-byte reply), `55`/`56` set a flag, `57` select, **`58` read a state byte** (10-byte reply) | v4.15 (diff) |

The patch-dump commands also accept **two body lengths** — 122 bytes (`0x7a`) and 154 bytes (`0x9a`) — the longer
being the current form; both are parsed [code]. Commands `0x42`/`0x43` are unimplemented in every build.

### Universal SysEx

| ID | message | behaviour | tag |
|---|---|---|---|
| U1 | **Device Identity Inquiry** `F0 7E <dev> 06 01 F7` (dev `0x7F` = broadcast) | the synth **replies** with a 17-byte Identity Reply `F0 7E 00 06 02 00 20 29 33 00 00 00 vv vv vv vv F7` — manufacturer `00 20 29`, **family `0x0033`**, member `0x0000`, four version nibbles filled at runtime. Undocumented | code (template read directly; version nibbles inferred) |
| U2 | **MTS real-time single-note tuning** `F0 7F <id> 08 02 …` | accepted into the 9 tuning tables (see midi-documented T1); `7F 7F 7F` = no-change is skipped, table ≥ 9 rejected | code |
| U3 | master volume (`7F … 04 01`), GM on/off, MMC, non-real-time tuning (`7E … 08 xx`) | **not handled** — only U1 and U2 on the universal path | code |

## How it was found

Four firmware images were decoded from their SysEx-stream distribution files and placed as ARM Cortex-M3 images
at `0x08000000` ([boot-and-firmware.md](boot-and-firmware.md)), then disassembled and decompiled. The receive
path was followed from the generic MIDI byte parser (which buffers `F0`…`F7` and hands each complete frame to a
callback) to the SysEx dispatcher, and the class/command switches read off directly.

Each feature's **version** was dated by comparing the images: the AFX overlay commands `49`–`4F` and the bank-
select `50` are absent in the pre-AFX image and present from build 673 (v4.14); the editor block `51`–`58` is
absent in 675 and present in 696 (v4.15). Features already in the oldest (pre-AFX) image — the message-class
architecture, the Identity Reply, the config/settings commands — can only be dated to "≤ pre-AFX" from the images;
where Novation's own guides name a version (greeting, microtuning, the v2.5 NRPNs) that is used instead.

The AFX build's 4.15 variant also carries a sorted byte allow-list table (ending at `0x5a`) immediately before the
Identity-Reply template in flash; it lists recognised command/parameter bytes and is a validation/transmit filter,
not executable code.

## Open questions

| ID | Question |
|---|---|
| Q1 | Confirm the Identity Reply on a unit and read the four version bytes |
| Q2 | What the `0x70` query's two 32-bit fields are (firmware version / serial / boot status?) |
| Q3 | What `04`/`44` store (the 16-byte config block), and the audible effect of the `46` flags |
| Q4 | What `45` sub-commands map to the documented global settings (MIDI channel, etc.) |
| Q5 | Whether `54`/`58` return **live** device state or merely echo the last write — the test of whether v4.15 enables a real remote state-read |
| Q6 | Whether sending `71` actually drops a unit into the loader (risky — recovery is the loader itself) |
