# Lexicon PCM 80: undocumented MIDI

What the host firmware does beyond the documents, and what reading it settled. The biggest finding is structural:
the host ROM is **x86**, which tells you what tool to read it with. The exact SysEx command bytes are **not yet
decoded**; this file records what is known and marks the gap.

## Summary

- **The host ROM is 16-bit x86, not 68000.** The reset vector decodes as `JMP C000:0000` and the whole image
  decompiles as 8086-family (NEC V40) code. This is the key to reading any of the rest [code].
- **One 256 KB ROM holds the host program and the downloaded DSP/Z80/LexiChip microcode**; the non-x86, high-entropy
  regions of the image are that downloaded code [documented: service manual; code].
- **The SysEx bulk-dump codec is located** (`FUN_d000_c4c9`): 7-byte grouping with a running checksum, i.e. the
  7-into-8 packing the documented dumps use [code].
- **The ROM 8-bit checksum is 0** — a hand-built EPROM must carry a corrected final byte to pass POST [measured].
- **The SysEx family frame is carried over from the PCM 90** (read from [an editor for it](https://cycling74.com/tools/lexicon-pcm90-editor)); the PCM 80's own product id and its full command set
  are still to be decoded [reported; open question].
- **Remote control is parameter-level, not panel emulation.** The family's decoded command set is all dumps and
  parameter get/set plus a **display request that returns the LCD as ASCII** (the *screen-read* half of a remote
  panel) — but it has **no front-panel-key injection**. So you can read the screen and get/set any parameter over
  SysEx, which drives the unit directly; you cannot emulate button presses the way the E6400 or Orbit let you
  [reported, from the [PCM 90 editor](https://cycling74.com/tools/lexicon-pcm90-editor); the PCM 80's own command set is to be confirmed].

## Messages

### SysEx family frame (from the sibling PCM 90)

An [open-source Max/MSP editor for the **PCM 90**](https://cycling74.com/tools/lexicon-pcm90-editor) encodes Lexicon's SysEx request/dump format, and its patch files
give the frame below. The PCM 80 is expected to use the same frame shape; the one byte that must differ is the
product id, which has not yet been read from the PCM 80 image.

Frame: `F0 06 08 00 7F <cmd> <operands…> F7`

| ID | Byte | Meaning | Tag |
|---|---|---|---|
| N1 | `06` | Lexicon manufacturer id | reported |
| N2 | `08` | product id — **this is the PCM 90's id; the PCM 80 has its own, not yet decoded** | reported; open question |
| N3 | `00` | device id | reported |
| N4 | `7F` | class / "all" | reported |
| N5 | `<cmd>` | command byte (see below) | reported |

Commands seen in the [PCM 90 editor](https://cycling74.com/tools/lexicon-pcm90-editor) (expected but **not confirmed** for the PCM 80):

| ID | cmd | Function | Tag |
|---|---|---|---|
| N6 | `02` | current-program dump request | reported |
| N7 | `08` | **display request** — the unit replies with its front-panel LCD as ASCII | reported |
| N8 | `0B` / `16` / `17` | parameter requests | reported |
| N9 | `1A` | algorithm and name | reported |
| N10 | `03` | table dump | reported |
| N11 | `05` | chain dump | reported |

### In the PCM 80's own code

| ID | Item | Function | Tag |
|---|---|---|---|
| N12 | Bulk-dump codec (`FUN_d000_c4c9`) | processes data in 7-byte groups while accumulating a running checksum — the 7-into-8 SysEx packing behind the documented dumps | code |

## How it was found

- The image was read in Ghidra with its **built-in x86 16-bit real-mode** processor module. The reset entry at ROM
  offset `0x3FFF0` is `EA 00 00 00 C0` (`JMP C000:0000`); the init code sets `SS=0x200`, `SP=0x800` and far-jumps
  into the start-up. Ghidra recovered about **1132 functions** — the clean decode is itself the evidence the CPU
  is x86, not 68000 [code].
- The image is a **debug build**: it carries assert/debug strings (for example `Z80 is dead`,
  `Z80 Request during 'disable' time`, and an `APRand: Run host says %d, z80 says %d …` line), the build date
  `Aug 10 1995`, and the version string `(C) Lexicon 1994 V1.1`. A second copyright, `Copyright 1990 Lexicon Inc`,
  tags an embedded `V#X2.00` blob — the downloaded DSP/LexiChip microcode [code].
- The bulk-dump codec was found by its `÷7` indexing and running-checksum arithmetic, which match the documented
  7-into-8 dump format [code].
- The SysEx family frame comes from a third party: the [PCM 90 Max/MSP editor](https://cycling74.com/tools/lexicon-pcm90-editor)'s patch files (JSON), read as data,
  not run [reported]. See [sources.md](sources.md).

## Open questions

| ID | Question |
|---|---|
| Q1 | The PCM 80's own SysEx **product id** (the byte in position N2 that differs from the PCM 90's `08`) |
| Q2 | The **full command-byte decode** from the V40 code — which of the PCM 90's commands the PCM 80 accepts, and any command Lexicon never documented. The Ghidra project and the 1132-function decompile are kept for this; nothing has been sent to a unit to test it |
| Q3 | Whether the PCM 80 answers a **display request** with its LCD as ASCII, as the PCM 90 does |
| Q4 | The parameter-**write** opcodes (the editor sends as well as requests), and a final check that the PCM 80 adds no command the PCM 90 lacks — in particular no front-panel-key injection |
