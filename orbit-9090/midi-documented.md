# Orbit 9090: documented MIDI implementation

What E-mu document in the Orbit V2 manual's MIDI chapter, restated in our own words. The last section lists where
the unit behaves differently from, or more specifically than, the manual.

## Sources

| ID | Document | Covers |
|---|---|---|
| A1 | E-mu, *Orbit V2 Operation Manual* (FI560 Rev. A, 1997), Chapter 7 "MIDI Specifications" (printed pp. 109–124) | the MIDI chart, channel messages, every SysEx command, the preset data format, the preset and global parameter lists |
| A2 | E-mu, *Orbit Operation Manual* (FI517 Rev. A, 1996) | the V1 firmware: banks 0–3, 55 beats, note 126/127 start/stop |
| A3 | MMA, MIDI Tuning Standard | the bulk tuning dump the Orbit accepts |

Full details and links in [sources.md](sources.md).

## Conventions

| ID | Item | Value |
|---|---|---|
| V1 | Header | `F0 18 0A dd cc … F7`: `18` = E-mu, `0A` = Orbit, `dd` = device ID 0–15 (Master menu, MIDI Mode page), `cc` = command |
| V2 | Proteus ID | the Orbit also answers product `04` (Proteus): it takes Proteus presets, filling the extra parameters with defaults and setting instruments to "None" |
| V3 | Numbers | parameter numbers and values are 14-bit two's complement, **low 7 bits first** |
| V4 | Edit buffer | one, for the current preset (the one on the main screen); changing preset discards edits |
| V5 | Running status | supported |

## Messages

### Channel messages (received; nothing is transmitted on channels except V2's Beats MIDI Out)

| ID | Message | Function |
|---|---|---|
| C1 | `8n` / `9n` | note off (release velocity ignored) / on (velocity 0 = off) |
| C2 | `An`, `Dn`, `En` | poly aftertouch, channel aftertouch, pitch bend |
| C3 | `Cn` | program change 0–127; through the per-channel Program → Preset map when the channel is on bank 0 |
| C4 | `Bn 00 00 20 bb` | bank select: V1 banks 0–3 (512 presets), V2 banks 0–4 (640: 0–1 user RAM, 2–4 ROM) |
| C5 | `Bn` 0–31 | four realtime controllers A–D, each assigned one CC number in the Master menu |
| C6 | `Bn` 64–79 | three footswitches, each assigned one CC number; ≥ 64 = on |
| C7 | `Bn 07`, `Bn 0A` | channel volume, pan (0 left, 64 centre, 127 right) |
| C8 | `Bn 78` / `79` / `7B` | All Sound Off / Reset All Controllers / All Notes Off (the last two ignored in Omni) |
| C9 | `Bn 7C`–`7F` | Omni/Mono/Poly mode messages, obeyed only if Mode Change is enabled; each forces all notes and controls off |
| C10 | V2: X-Factor and tempo up/down | each driven by a CC 0–31, channel pressure or the pitch wheel, on channel 16 only (any channel in Omni) |

### System messages

| ID | Message | Function |
|---|---|---|
| Y1 | F8 clock | received, for Beats (Global Tempo = Ext) |
| Y2 | FA / FC | start / stop Beats (and V2 Songs), only while the Beats screen is showing and Song Start/Stop is enabled |
| Y3 | F3 Song Select | while the Beats screen is showing: 0–99 = beat, 100–127 = Song (V2) |
| Y4 | Notes on channel 16 | V1: note 126 starts and 127 stops Beats. V2: assignable Start, Stop and Mute keys |
| Y5 | F2, F6, FE, FF; Local | not received |

### SysEx received (`F0 18 0A dd cc …`)

| ID | `cc` | Message | Function |
|---|---|---|---|
| S1 | `00` | `00 ll mm` | **preset data request**: one preset (0–639), or a rank of 64 (codes 1024–1033 = ranks 0–9), or a group (−1 bank 0 #64–127, −2 #0–63, −3 presets 0–255, −4 256–639) |
| S2 | `01` | `01 ll mm <136 words> cs` | **preset data**: 281 bytes; preset number, then each parameter from 0 upward as a 14-bit word; checksum = sum of the parameter bytes mod 128 |
| S3 | `02` | `02 pl pm` | parameter value request (reply T1) |
| S4 | `03` | `03 pl pm vl vm` | parameter value: sets a preset parameter of the current preset, or a global parameter |
| S5 | `04` / `05` | | user tuning table request / data (128 words in 1/64 semitones from key 0) |
| S6 | `06` / `07` | | program map request / data |
| S7 | `08` | | master settings request |
| S8 | `0A` | | **version request** (reply T2) |
| S9 | `0C` | | configuration request (reply T3) |
| S10 | `0E` / `12` | | instrument list / preset list request (replies T4, T5) |
| S11 | `30` / `31` | `30 ll mm` / `31 <beat, tempo, X, preset as 14-bit pairs>` | V2: user Beat data request / set |
| S12 | `32` / `33` | `32 ll mm` / `33 ll mm <80 bytes>` | V2: Song data request / set (Songs 0–27) |
| S13 | universal | `F0 7E dd 08 01 tt <name> <128 × 3 bytes> F7` | MIDI Tuning Standard bulk dump (program number and name ignored) |

### SysEx sent

| ID | Message | Form |
|---|---|---|
| T1 | parameter value | `F0 18 0A dd 03 pl pm vl vm F7` |
| T2 | version | `F0 18 0A dd 0B 02 r1 r2 r3 F7`: the revision as three ASCII digits (a decimal point after the first) |
| T3 | configuration | `F0 18 0A dd 0D pl pm s1 l1 m1 s2 l2 m2 F7`: number of presets, then each sound set's ID (`0B`, `0C`) and instrument count |
| T4 | instrument list | `F0 18 0A dd 0F` + 14 bytes per instrument (its number in lsb/msb, 11 ASCII characters, 0), in panel order |
| T5 | preset list | `F0 18 0A dd 13` + 13 bytes per preset (12 ASCII characters, 0), from preset 0 |
| T6 | preset data, tuning table, program map | as received. From the front panel: Master → Send MIDI Data |

### Parameter numbers

| ID | Numbers | What |
|---|---|---|
| P1 | 0–135 | the preset: name (0–11), links 1–3 and their key ranges (12–22), primary and secondary layers (instrument, sound start, tuning, volume, pan, delay, key range, envelopes…), filters (130–135: type 0–17, Fc 0–255, Q 0–15 for each layer). The order of a preset dump (S2) |
| P2 | 256 / 257 / 258 / 259 | MIDI basic channel / volume / pan (−8 = "P") / current preset 0–639. Volume, pan and preset act on **the basic channel** |
| P3 | 260–274 | master tune, transpose, bend range, velocity curve, MIDI mode (0–3), overflow, controllers A–D numbers, footswitch numbers, mode change enable, device ID |
| P4 | 336–350 | V2 Beats: Global Tempo (0 = external clock), Song Start/Stop, Beat/Song number, X-Factor, Beats mode, X-Factor and tempo controls, Beats MIDI Out, mute/start/stop keys, retrigger channel and rate |
| P5 | 384–399 / 400–415 / 416–431 | per channel: MIDI enable / program change enable / mix output (0–3: Main, Sub 1, Sub 2, P) |

Instruments in presets are stored as sound-set codes (instrument number plus a per-set offset; the manual's note 9
gives the arithmetic).

## Where the unit differs from the documents

| ID | Topic | What OS 2.00 actually does | Tag |
|---|---|---|---|
| D1 | Version reply | `F0 18 0A 00 0B 02 "200" F7` from a V2 unit at device ID 0 | measured 5 Dec 2026 |
| D2 | Other channels' volume, pan and preset | there is no parameter for them: set the basic channel (256) to the channel, read or write 257–259, then set it back. Works; the basic channel moves while you do it | measured 13 Dec 2026 |
| D3 | Settings persistence | Master settings written over SysEx survive a power cycle | measured 5 Dec 2026 |
| D4 | Playback of dumps | leave about 100 ms between presets when sending dumps back in | documented |
| D5 | Clock outside Beats | the chart says clock is received in Beats mode only, while the LFO pages say synced LFOs follow external clock too: not settled | documented (both); untested |
| D6 | Start/Stop and Song Select | ignored unless the Beats screen is showing, and that screen can only be opened from the panel (see [midi-undocumented.md](midi-undocumented.md)) | documented; code |
| D7 | Song Position Pointer | not received: Beats always start from the top | documented |
| D8 | SysEx command table | commands `00`–`33`; besides the documented ones, only `14`, `16`, `17` and `19` do anything ([midi-undocumented.md](midi-undocumented.md)); the other 31 slots are ignored | code (table at 0x7A42) |
| D9 | MIDI receive | a 512-byte ring filled in the receive interrupt, which also handles F8 there | code |
