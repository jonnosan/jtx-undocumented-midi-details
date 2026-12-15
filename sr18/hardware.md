# SR18: hardware

Alesis' service manual is titled "SR-18 (LD32)", P/N 8-31-0183-A [reported]; we haven't seen it. The CPU and storage
below come from the firmware.

## Specifications

| ID | Item | Value | Tag |
|---|---|---|---|
| H1 | CPU | **Analog Devices Blackfin**: 896 `LINK` and 1,264 `UNLINK` frame instructions, 6,497 load-immediate-half words, long calls in the `E3xx` form. The part is reported as an ADSP-BF531 | code (architecture); reported (part) |
| H2 | Board | "LD32", shared with the Akai XR20; the firmware senses which product it is in | reported (name); code (sensing) |
| H3 | Storage | three areas, below | code |
| H4 | Outputs | Main L/R (two TS jacks), Aux L/R (one TRS jack), phones; an instrument input mixed into the output | documented |
| H5 | MIDI | IN; OUT/THRU on one jack | documented |
| H6 | Power | 12 V DC 500 mA, **centre-negative** (the rear-panel symbol; the manual doesn't say), or 6 × AA | documented; measured (polarity, from the unit's panel) |

**The three storage areas** [code]:

| ID | Where | Holds | Driver |
|---|---|---|---|
| S1 | Banked parallel flash | **the samples**, plus factory programs, kits and effect presets: sample descriptors (2 bytes per sample, loop index, rate, channels) and a streaming cache with RAM copies of end and loop regions | `drivers\flash.c`, `tables\cache.c` |
| S2 | Serial (SPI) flash, paged, with a RAM shadow | **the filesystem**: user and preset patterns, songs, setup, user drum sets | `drivers\sflash.c`, `file\sflashcache.c` |
| S3 | Application flash | the firmware image (the update file replaces only this) | the boot loader |

So a firmware update should not disturb patterns or sounds: they are on other chips [inferred]. No PCM audio and no
instrument names are in the image [code].

## Chips

| ID | Part | Role | Address | Tag |
|---|---|---|---|---|
| C1 | Blackfin (ADSP-BF531 reported) | CPU, with L1 instruction memory (some handlers are reached through pointers to 0xFFA0xxxx, outside the image) | SPI status register at 0xFFC00508 (the Blackfin's SPI_STAT) | code; reported (part) |
| C2 | SPI NOR flash | the filesystem (S2) | on SPI | code |
| C3 | parallel flash, banked | samples and factory tables (S1) | not placed | code |
| C4 | product sense | a probe in L1 instruction memory, result stored at 0x42EBE4 (0 = Alesis SR18, else Akai XR20), tested in about 16 places | written at 0x023BC, read at 0x03878 | code |

## Memory map

The update file loads the image at 0x00020000–0x0006FFD0 (a staging area), but **at run time the sections are
scattered** by a boot loader that isn't in the file, so the runtime map has to be found section by section [code]:

| ID | Section | Runtime address | Evidence |
|---|---|---|---|
| A1 | Code | = image offset (base 0) | 26 switch tables, 554 entries, all landing in code |
| A2 | Strings and tables (most) | image offset + 0x3E72AC | 522 of 645 assert pointers resolve exactly |
| A3 | An earlier string block | image offset + 0x3E2768 | 120 of the remaining 123 |
| A4 | Others (e.g. 0x401008, the property table) | delta unknown | — |
| A5 | Receive action table | runtime 0x42540C = image 0x3E160 | 33 of 33 entries land on code |

What the 320 KB image holds [code]:

| ID | Image offset | Size | Contents |
|---|---|---|---|
| M1 | 0x00000–0x1E000 | ~120 KB | application code |
| M2 | ~0x22000–0x3E000 | ~110 KB | DSP lookup tables (smooth curves), some strings interleaved |
| M3 | 0x3E000–0x46000 | ~32 KB | strings, mostly asserts; `V1.02` at 0x42AF4 |
| M4 | 0x46000–0x4FFD0 | ~40 KB | the C library and its strings |

The app never constructs an address in its own staging range (no `.H = 0x2` or `0x6` anywhere), which settles that
it doesn't relocate itself: the boot loader does [code].

## Sources

| ID | Source | Used for |
|---|---|---|
| Z1 | Firmware V1.02, disassembled | everything tagged code |
| Z2 | Alesis, SR18 Reference Manual | outputs, MIDI, power |
| Z3 | Reports of the service manual's title and parts list | board name, CPU part |

Details in [sources.md](sources.md).
