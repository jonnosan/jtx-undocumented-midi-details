# SR18: the factory sound ROM

The factory sounds live in the upper banks of the same banked parallel NOR as the boot loader and app
([boot-and-firmware.md](boot-and-firmware.md), D1–D2): **32 MB in 32 × 1 MB banks**, mapped into the Blackfin
async bank at `0x20000000` in a 1 MB window, with the visible bank chosen by a latch at `0x20100000`. All of the
layout below was read with the unofficial monitor's **peek** ([firmware-v2.07.md](firmware-v2.07.md)) and
cross-checked against the firmware's own loader (`tables/tbl.c`). It is our own reverse engineering — not a service
manual, and **no sample data or image is published here**; the tools below read your own unit.

## Downloading a bank

The NOR is memory-mapped, so a bank is read with plain peek once it is selected. The bank latch takes the bank
number shifted left 8 (`bank << 8`); a byte write of `[0x00, bank]` to `0x20100000` selects it, and the window at
`0x20000000` then reads that bank. This is wrapped, bank-aware and non-destructive (the latch is restored to bank
0 afterwards), in the SR-18 driver of **[jtx-remote](https://github.com/jonnosan/jtx-remote)**:

| ID | Call | What |
|---|---|---|
| R1 | `SR18.select_bank(n)` | make bank `n` (0–31) visible |
| R2 | `SR18.read_flash(off, len)` | read `len` bytes from absolute NOR offset `off`, crossing banks as needed |
| R3 | `SR18.read_bank(n)` | download one whole 1 MB bank |

`read_bank(0)` is the boot loader + app; the sound ROM is banks 1–31 plus the directory at bank-0 offset
`0x80000`. Reading is slow — the monitor returns peek data as nibble pairs over MIDI (31250 baud), ~1.4 KB/s, so a
full 32 MB is several hours. [Provenance: code (the firmware's flash-address helper writes `bank<<8` to the latch);
measured 18 Dec 2026 (the byte-write bank switch and a full bank-by-bank read verified on a unit).]

## The resource directory (TOC)

At flash `0x80000` is a directory of named chunks:

| ID | Field | Detail |
|---|---|---|
| C1 | `u32 count` | number of entries (11 on the V1.02 ROM) |
| C2 | entries | `count` × **16 bytes: `u32 offset` · `u32 length` · `char name[8]`** |
| C3 | offset | **self-relative**: a chunk's flash address = *(the entry's own offset field address)* + `offset` |

The firmware locates each table by the TOC field's address, not by the name string. The three tables it builds,
each stored as a `u32 count` followed by `count` 16-byte records, with the item counts read from a dump:

| ID | Name | Records | Count (max) |
|---|---|---|---|
| C4 | `SAMP TBL` | the raw **samples** | **498** (≤ 1000) |
| C5 | `MSAMPTBL` | the **multisamples** (the named, playable "sounds") | **634** (≤ 1500) |
| C6 | `PATT TBL` | the preset **patterns** | **182** (≤ 200) |

The other TOC entries are the programs/kits (`AUX`/`BAS`/`DRM PGMS`), FX presets (`COMP`/`EQ`/`REV SYX`), `SONG TBL`
and `VERSION`. [Provenance: code; counts measured 18 Dec 2026.]

## Sample records and the inline PCM

A `SAMP TBL` record is 16 bytes — `u32 offset` · `u32 length` · `char name[8]` — and the sample names are
**8-character hexadecimal IDs** (e.g. `107be6f3`), kept in ascending sorted order so the firmware finds one by
**binary search** on the name (a sort assert, `tbl.c:1318`, guards the ordering). A multisample's key zones refer
to samples by this ID.

At the sample's data is a **12-byte header**, with the 16-bit PCM following inline:

| ID | Field | Detail |
|---|---|---|
| S1 | `NSamples` | frame count (`u32`) |
| S2 | `SampleRate` | Hz, asserted ≤ 86,805 |
| S3 | `NBytesPerSample` | asserted **== 2** (16-bit) |
| S4 | `NChannels` | 1 or 2 |
| S5 | `LoopIndex` | `0xFFFFFFFF` = no loop, else ≤ `NSamples` |

[Provenance: code (`tbl.c` ~1268). The exact byte order within the 12 bytes is read from the loader; the
`NBytesPerSample == 2` assert is independently corroborated by a bricked-unit report quoting
`tbl.c:1282 p->NBytesPerSample == 2`
([alesisdrummer.com](https://www.alesisdrummer.com/index.php?topic=9193.0)).]

## Multisamples and programs

| ID | Structure | Detail |
|---|---|---|
| X1 | **Multisample** (`MSAMPTBL`) | a 16-byte index record `{offset, length=0x124, name[8]}` → a 292-byte keymap descriptor of up to **16 key/velocity zones**, each 18 bytes: an 8-byte sample-ID key + level/key-range/tune params. The named sounds (`Kick`, `AmbKik`, `CloseKk1`, `DeepKik`, …) are here |
| X2 | descriptor address | `MSAMPTBL_base + 4 + record.offset + index*16` (an index-scaled term; without it only 71/634 align, with it all 634 do) |
| X3 | **Program** (`AUX/BAS/DRM PGMS`) | a 504-byte body: header (`MonoPoly`, `MidiPgmNumber`, `PercSynth`, `NPads`≤24) then 20-byte pads; a pad holds an 8-byte sound (multisample) name at offset +2 plus mix/amp/filter params (the same fields the `PROGRAM_*` control-batch SysEx sets, [midi-undocumented.md](midi-undocumented.md)) |

So the whole sound set is enumerable from a dump: **634 named sounds built from 498 raw samples, in 182 patterns**,
and which program (kit) and multisample use each sample can be followed by name. [Provenance: code; measured
18 Dec 2026.]
