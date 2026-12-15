# TT-606: undocumented MIDI (the backup and restore protocol)

Cyclone document that SysEx carries backups, restores and updates, but not the format. This is the protocol as
captured from Cyclone Studio 2.0 talking to a TT-606 through a logging relay, then reimplemented and run against the
unit. The framing, 6-bit packing and pattern bit map were first decoded by
[rezosdrum-tools](https://github.com/baskooiker/rezosdrum-tools) (MIT) [reported]; every row below was confirmed
on a unit [measured, Nov 2026] unless tagged otherwise.

> **Backups carry the unit's serial number** in every packet, and a restore is checked against it. Never publish
> or share a backup file. Nothing in this repo contains one.

## Summary

| ID | Find | Tag |
|---|---|---|
| X1 | Framing `F0 00 01 7A <product> <cmd> <packed payload> F7`; the TT-606's product byte is `08` | measured; reported (first decoded) |
| X2 | A backup can be **requested** directly, with no Cyclone Studio, after a connect sequence | measured |
| X3 | A restore is refused unless **TAP is held**, which the host checks with a button query | measured |
| X4 | The first packet after the unlock is **dropped**; restart the stream from packet 0 | measured |
| X5 | Patterns restore; **track sections are ignored**, in any mode, even from an untouched backup | measured |
| X6 | The track format is decoded (records the generator writes match the unit's own byte for byte) | measured |

## Messages

### Framing and packing

| ID | Item | Detail | Tag |
|---|---|---|---|
| F1 | Header | `F0 00 01 7A` (Cyclone Analogic), product (`08` = TT-606; `00` is a wildcard in discovery), command | measured |
| F2 | Packing | every 2 payload bytes travel as 3: the low 6 bits of each, then one byte holding both high-bit pairs (`(b1 >> 6) << 2 \| (b0 >> 6)`) | measured; reported |
| F3 | Backup packet | command `14`; decoded payload = **serial (4 bytes)**, section, index, data; the last byte is a checksum = the sum of everything after the serial, mod 256 | measured |

### Commands

| ID | Command | Direction | Use |
|---|---|---|---|
| K1 | `13` (product `00`) | host → unit | discovery ping: `F0 00 01 7A 00 13 3F 3F 0F 3F 3F 0F 00 00 00 00 00 00 01 00 01 F7` |
| K2 | `10` (product `00`) | host → unit | connect: `F0 00 01 7A 00 10 3F 3F 0F 3F 3F 0F 00 00 00 F7`; the unit answers with its device info (its serial, then `FF FF FF FF`, …) |
| K3 | `13` | host → unit | **backup request**: payload `FF FF FF FF <serial> 01 00 00 00` |
| K4 | `13` | host → unit | **button query**: payload `<serial> <serial> 40 00` |
| K5 | `11` | unit → host | replies. To a button query: `14 B3` until TAP is held, then `13 40 00 00 40 …` (bit `0x40` = TAP) |
| K6 | `14` | both | backup packets (F3): the unit sends them for a backup, the host for a restore; the unit acks each restore packet with `14 B3` |

### Sequences

**Backup** [measured]:

| ID | Step |
|---|---|
| B1 | MIDI Stop; discovery pings (K1) and connect (K2) until the device info comes back; then a few seconds more of pings |
| B2 | Send the backup request (K3) |
| B3 | Collect `14` packets until one with section 127 (the end) |

The result is more complete than Cyclone Studio's own backup, which can drop a packet.

**Restore** [measured]:

| ID | Step |
|---|---|
| R1 | Connect as B1, then **settle: several seconds of discovery pings**. Without them the unit never answers the button query, however long TAP is held |
| R2 | Check the unit's serial matches the backup's |
| R3 | Unlock: repeat rounds of (discovery ping, the file's first packet, a button query) until a reply shows the TAP bit. The person at the unit holds TAP throughout. Packets streamed without the unlock are ignored |
| R4 | Stream every packet from the **first** again (the packet right after the unlock is dropped), each followed by its wire time (31,250 baud, 10 bits a byte) plus 20 ms. Each is acked `14 B3` |

### Backup contents

| ID | Sections | Contents | Tag |
|---|---|---|---|
| S1 | 0–3 | patterns 1–64, sixteen per section (one per coloured page). A pattern is 2 × pages packets: its 16-step pages, then its fill's pages | measured |
| S2 | 100–108 | the nine tracks | measured |
| S3 | 127 | the end of the backup | measured |
| S4 | others | settings, kits and so on: not decoded, passed through | — |

**A pattern packet's data** [measured]:

| ID | Bytes | Contents |
|---|---|---|
| P1 | 0 | pages << 5 \| sequence |
| P2 | 1–4 | `01 FE <step count> <flags>` (`01 FF …` = never written). The flags byte takes `00`/`20`/`40`/`80`, meaning unknown |
| P3 | 5–68 | 16 steps × 4 bytes |
| P4 | 69 | checksum |

**A step** is a 32-bit little-endian word. Each voice has two state bits (00 off, 01 hit, 10 flam, 11 roll) and an
accent bit; the cymbal's accent sits apart because byte 3 is full [measured; reported (map)]:

| ID | Byte | Bits |
|---|---|---|
| W1 | 0 | BD 0–1 state, 2 accent; SD 3–4, 5 |
| W2 | 1 | LT 8–9, 10; HT 11–12, 13 |
| W3 | 2 | RS 16–17, 18; CP 19–20, 21; CY accent 22 |
| W4 | 3 | CH 24–25, 26; OH 27–28, 29; CY state 30–31 |

**A track section** is one record per 16-bar page: `00 FF <total bars>`, then per bar `<slot − 1, + 0x80 for the
fill> FF 01` (`FF FF 01` = an empty bar); up to 240 bars. A page whose content has odd length ends with the usual
checksum, an even one with `00 00`; pages past the end of the track are `00` plus (section + index − 1). For an
empty track's first page the unit has written both the checksum and checksum − 1 for identical content, so that
byte isn't strictly checked [measured: generated records match the unit's own]. **But the unit ignores track
sections on restore** (X5): tracks have to be entered on the panel.

## How it was found

Cyclone Studio 2.0 (Mac, run under Rosetta) was put through a logging MIDI relay while it backed up and restored
the unit; the connect, settle and unlock steps were read off the log. A script then did the same without the app,
and the unit confirmed each step (acks, patterns playing). Pattern bytes were checked by restoring generated
patterns and listening.

## Open questions

| ID | Question |
|---|---|
| Q1 | The pattern flags byte (`00`/`20`/`40`/`80`): colour or time scale? |
| Q2 | The undecoded sections (kits, settings) |
| Q3 | A way to load tracks over MIDI (a different command, or none) |
| Q4 | The firmware-update messages |
