# Alesis QuadraVerb Plus: sources

## Documents

| ID | Title | Version, date | Where from | Used for |
|---|---|---|---|---|
| D1 | Alesis QuadraVerb owner's manual | V1 | archive.org (uploaded by the textfiles.com manual library): https://archive.org/download/QuadraVerb_V1_owners_manual/QuadraVerb_V1_owners_manual.pdf | channels, program change, modulation, configurations, the general CC list |
| D2 | Alesis QuadraVerb Plus users manual addendum | 25 pp. | ManualsLib: https://www.manualslib.com/manual/207550/Alesis-Plus.html | the Plus configurations (resonators, ring modulator, sampling, multi-tap delay, auto-pan/tremolo) and their parameters |
| D3 | Bob Page, QuadraVerb SysEx / program format notes | 1989 | public document (textfiles.com mirror): https://discmaster.textfiles.com/view/5646/audioversion4.94knowledgemediaresourcelibraryoctober1994.iso/unix/midi_doc/qdrvrbsy | the SysEx program dump format and the 7-to-8 bit packing. Credited to Bob Page, who published it under his name and asked to be credited |

## Firmware builds read

| ID | Build | Size | SHA-256 | Where from |
|---|---|---|---|---|
| B1 | QuadraVerb Plus OS EPROM **v2.03** (`27C512`) | 65,536 bytes | `001799079b3234683a393a1ba7b313b345310276be7c642a97aa5d9ccc93e22e` | a community firmware archive; not an Alesis-issued download, so no link is given. Check your own copy against the hash |
| B2 | QuadraVerb Plus OS EPROM **v2.00** (`27C512`) | 65,536 bytes | `ed3f93316bfd3c9c0a5476ac69a3bfe490f248e5ca5935bd640bedde75ea80f3` | as B1. Differs from v2.03 in ~73 % of its bytes (a recompile) |

The images themselves are never in this repo. Alesis issued no firmware download for the QuadraVerb, so no link to
an image is given; the versions, sizes and hashes are here so you can check a copy you obtain yourself.

## Tools

| ID | Tool | Used for |
|---|---|---|
| T1 | Ghidra, built-in 8051 (MCS-51) module | disassembling and decompiling the Plus OS EPROM (v2.03 in full; v2.00 compared) |

## Prior art

| ID | Project | Relevance |
|---|---|---|
| R1 | [Bob Page, QuadraVerb SysEx / program format notes](https://discmaster.textfiles.com/view/5646/audioversion4.94knowledgemediaresourcelibraryoctober1994.iso/unix/midi_doc/qdrvrbsy) (1989) | the QuadraVerb SysEx program format and the 7-to-8 bit packing are well covered by this long-standing public document (D3); the firmware's `0xF0` handler implements it. QuadraVerb SysEx editors exist that build on the same format |

No earlier public write-up was found of the Plus firmware's note handling (the Note On dispatch behind the
playable Resonators) or of its 8051 memory layout.
