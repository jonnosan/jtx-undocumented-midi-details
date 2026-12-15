# A-Station: boot and firmware

## Firmware images

| ID | Item | Detail | Tag |
|---|---|---|---|
| F1 | Releases | the manual covers OS 1.1; **2.1.02** (2005) is the last. The unit examined was on 1.0.06 | documented; measured |
| F2 | Distribution | Novation's legacy download `a-station-os2.zip`: the OS as `astat2102.syx`, upgrade notes, an updater app | documented |
| F3 | The file | a start message (type `7F`), **96 data blocks** (type `7E`) and an end message (type `7D`), all with the header `F0 00 20 29 01 40 7F tt 00 11 02 00 00` (`11 02` = the version) | code |
| F4 | A data block | `<block number> 00 20 00`, then 522 bytes holding 456 decoded bytes | code |
| F5 | **Packing** | the 522 bytes are a **continuous LSB-first stream of 7-bit groups** (each byte contributes its 7 bits at the top of an accumulator that is emptied 8 bits at a time from the bottom), and the decoded bytes are **16-bit words stored low byte first**, so each pair must be swapped | code |
| F6 | Decoded block | 448 bytes of image, a 4-byte check value (not decoded) and 4 zeros | code |
| F7 | Image | 96 × 448 = **43,008 bytes (0xA800)** of H8/300H code at address 0, big-endian; the same length is in the image's own descriptor at 0x100 | code |
| F8 | Start and end messages | carry a few more bytes, not decoded | code |

## Boot sequence

| ID | Step | Detail | Tag |
|---|---|---|---|
| B1 | Reset | vector 0 → 0x142, which sets the 32-bit stack pointer to 0xFFFD10; every other vector points at a bare interrupt return (0x140) | code |
| B2 | MODE held at power-up | the update loader, which takes the `7F`/`7E`/`7D` messages. It is not in the image the file rewrites | documented; code (absence) |

## Firmware update

| ID | Topic | Detail | Tag |
|---|---|---|---|
| U1 | Procedure | hold MODE at power-up, then send the `.syx` over MIDI IN | documented |
| U2 | In practice | 1.0.06 → 2.1.02 worked sent as 98 messages with **250 ms gaps** from a computer through a MIDI interface; the display ended on "Tn oF"; the stored settings (channels, clock source) survived | measured 5 Dec 2026 |
| U3 | What changes | 2.1.02 answers dump requests (1.0.06 didn't), adds clock sources `A`, `IS`, `ES` and changes how the clock source is coded | measured; documented |

## Open questions

| ID | Question |
|---|---|
| Q1 | The 4-byte check value per block, and the start and end messages' extra bytes |
| Q2 | The loader: where it lives and whether it can be read |
| Q3 | Whether the DSP has its own program, and where it comes from (nothing recognisable as DSP56300 code is in the image) |
