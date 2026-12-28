# Kurzweil K2000R, K2500R and K2600R: undocumented MIDI

Everything the firmware accepts or sends that no maker's document for this device describes.

## Summary

None found. The K2000 OS 2.0J was read off line: its receive parser checks the documented header, `F0 07 dd 78` ([below](#receive-envelope-in-the-k2000-20j-code)), but the per-type dispatcher behind it was not located, so no undocumented message type is known (code). The K2500 and K2600 OS were not read, and no unit was tried. The remote panel and screen read are documented by Kurzweil ([midi-documented.md](midi-documented.md#remote-panel-and-screen)); what others have measured while using them is below. The Pong game's notes on channel 16 are described by Kurzweil's support FAQ, though not by the manual ([midi-documented.md](midi-documented.md#channel-and-real-time-messages), [menu-map.md](menu-map.md#states)).

## Messages

| ID | Message | Function | Tag |
|---|---|---|---|
| U1 | none found | — | — |

### Receive envelope in the K2000 2.0J code

Addresses are of 2.0J at its run-time base, `0x100000` ([B4](boot-and-firmware.md#B4)).

| ID | Item | Where | What | Tag |
|---|---|---|---|---|
| H1 | Receive code | `0x15B1CC`–`0x15B788`, bytes from `0x15B3E8` | the block that receives incoming SysEx; `0x15B1CC` itself is a byte-compare helper, and the enclosing routine's start is not cleanly bounded | code |
| H2 | Start and end | `0x15B618`, `0x15B620` | `F0` begins a message, `F7` ends it | code |
| H3 | Manufacturer | `0x15B5E4` | compared with `07`, Kurzweil | code |
| H4 | Product | `0x15B5B4` | compared with `78`: the documented product byte applies to the K2000, which [psobot/k2000](https://github.com/psobot/k2000) had verified only on a K2500 | code |
| H5 | Device ID | `0x15B58C`, `0x15B5D0` | compared with the stored SysEx ID, with `7F` accepted as any, as Kurzweil documents ([V2](midi-documented.md#V2)) | code |
| H6 | `7E` | in the same parser | also recognised; probably the universal non-real-time header that Sample Dump Standard uses ([V5](midi-documented.md#V5)) | code; the purpose inferred |
| H7 | After the header | calls to `0x160300` and `0x10BED0` | `0x10BED0` shifts a seven-entry history of MIDI events, the MIDI Scope monitor's buffer; `0x160300` reads the message body | code |
| H8 | Body reading | `0x160300`, values through `0x15FE20` | the body is read field by field, branching on sub-type bytes; `0x15FE20` reads multi-byte values as 7-bit groups, least significant first, the value encoding Kurzweil documents | code |
| H9 | No jump table | the receive path as a whole | SysEx is handled by a byte-by-byte state machine, not by one table of message types, so there is no single dispatcher to find | code |

The order `F0`, `07`, device ID, `78` and a type byte matches the documented frame ([V1](midi-documented.md#V1)). Strings in the image corroborate the documented object model: object and bank dump prompts, a per-sample dump, a bad-object error and a MIDI Scope monitor that names every incoming message type (code).

### Practical notes from others

| ID | Note | Tag |
|---|---|---|
| N1 | ALLTEXT answers in about 132 ms (321 bytes) and GETGRAPHICS in about 963 ms (2,561 bytes) on a K2000R; there is no partial-screen request, so a remote reads the text first and the graphics only when the text changed | reported ([lentferj/k2kremote](https://github.com/lentferj/k2kremote)) |
| N2 | the GETGRAPHICS layer omits the text characters; a full picture is the text drawn over the graphics | reported ([lentferj/k2kremote](https://github.com/lentferj/k2kremote)) |
| N3 | a gap of at least 120 ms between SysEx messages keeps a K2000R responsive | reported ([lentferj/k2kremote](https://github.com/lentferj/k2kremote)) |
| N4 | the whole protocol, screen read included, works on the K2000, K2500 and K2600 from one Python client | reported ([psobot/k2000](https://github.com/psobot/k2000)) |
| N5 | the effects unit's SysEx travels on the scanner's serial line inside the K2000, not on MIDI | reported ([rommix0/kurzweil-k2000-reborn](https://github.com/rommix0/kurzweil-k2000-reborn)) |

## How it was found

The K2000 OS 2.0J image was disassembled in Ghidra and the receive parser read for its header checks ([Ghidra quick start](boot-and-firmware.md#ghidra-quick-start)). A pitfall for others: the `cmpi` chain of the VAST DSP-name lookup at `0x115C48` compares bytes from `01` to `44` and can look like a type switch, but each case loads a DSP block-name string; judge a dispatcher by what each case does, not by its constants. Also read the remote and library projects ([psobot/k2000](https://github.com/psobot/k2000), [lentferj/k2kremote](https://github.com/lentferj/k2kremote)), the emulator's design notes ([rommix0/kurzweil-k2000-reborn](https://github.com/rommix0/kurzweil-k2000-reborn)), MAME's driver and Kurzweil's support pages.

## Open questions

| ID | Question |
|---|---|
| Q1 | Whether the K2 answers a Universal Identity Request, and with what |
| Q2 | Whether message types between `11h` and `14h`, or above `19h`, do anything |
| Q3 | Whether the boot loader listens to MIDI at all |
| Q4 | Which documented message types each branch of the state machine implements ([H9](#H9)): naming them, and settling whether PANEL, ALLTEXT and GETGRAPHICS are carried out or only recognised, needs the functions bounded by hand |
| Q5 | Whether 2.0J implements ALLTEXT, GETGRAPHICS and PANEL, or only recognises the header; [lentferj/k2kremote](https://github.com/lentferj/k2kremote) reports them working on a K2000R ([N1](#N1)) |
