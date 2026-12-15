# SR18: sources

## Documents

| ID | Title | Version, date | Where from | Used for |
|---|---|---|---|---|
| W1 | Alesis, *SR18 Reference Manual* | | alesis.com (SR18 product page) | the documented MIDI implementation, power-on keys, specifications |
| W2 | Alesis' archived SR18 download listing ("SR18 – Firmware Update [v1.02]", 223 KB zip) | archived 2010 | [Wayback Machine](https://web.archive.org/web/20100414120002/http://www.alesis.com/sr18?tt=5) | the release; the file itself sat behind a form and was never crawled |
| W3 | Owner reports on the 1.02 update | | an Alesis drummers' forum thread; [talkbass.com](https://www.talkbass.com/threads/alesis-sr-18-firmware-update-1-02-problem.973524/); [homerecording.com](https://homerecording.com/bbs/threads/sr-18-firmware-update-unit-is-dead.360106/) | version, date, procedure, "Download Ready", the failure reports |

## Firmware builds read

None of these files are in this repo. Check your own copy against the SHA-256.

| ID | Build | File | Size (bytes) | SHA-256 | Where from |
|---|---|---|---|---|---|
| R1 | V1.02 update zip | `sr18-fw-1.02.zip` | 228,060 | `d0d9c08ba78aacd1869b6d4e0fcb6f12f378b452fd0e4a6c403995df89c8ef3f` | an owner's copy, attached in an owners' forum thread |
| R2 | its one file | `ld32-app-1.02.syx` (dated 26 July 2008) | 407,845 | `01ab6ea6a5001d3afa3959c51eccc6de570aaa6baa3f1110c3422dc606197429` | inside R1 |
| R3 | R2 unpacked (F4–F6 in [boot-and-firmware.md](boot-and-firmware.md)): the image the addresses refer to | | 327,632 | `52488e8dd5e2cf06f917bc309edf5eea95fe93270535f7bd6382dfa02f706805` | made from R2 |

## Tools

| ID | Tool | Use |
|---|---|---|
| T1 | GNU binutils 2.43.1 built for `bfin-elf` (`objdump`) | disassembly |
| T2 | Our own Python | the unpacker (checks every block), string extraction, switch-table and assert-pointer scans for the memory map, the backup decoder and the setup editor |
| T3 | Ghidra 12.2 with the Blackfin module from [Ghidra-Rare](https://github.com/aleph-void/Ghidra-Rare) (a fork of [geepot/ghidra-blackfin](https://github.com/geepot/ghidra-blackfin)) | decompiling, cross-references, and the L1 code; the image laid out at its runtime addresses by a pre-script. Another module exists, [sualk/ghidra-blackfin](https://github.com/sualk/ghidra-blackfin) |

## Prior art

| ID | Project | What it covers |
|---|---|---|
| Y1 | Sound Quest MIDI Quest 13 | lists the SR18 (the documented dump) |
| Y2 | none found | no public firmware analysis of the SR18 or XR20 |
