# Behringer DSP1000P: documented MIDI implementation

What the manual documents, restated in our own words. The last section says where the firmware differs from the
chart.

## Sources

The user manual's MIDI implementation chart and controller table, and its "MIDI control" section (details in
[sources.md](sources.md)). There is no separate SysEx document for the DSP1000P.

## Conventions

| ID | Item | Value | Tag |
|---|---|---|---|
| C1 | Channel | one MIDI channel, set on the MIDI menu's first page (a small `c`); `0` (shown as `-`) switches MIDI off | documented |
| C2 | Omni | the second MIDI page (`O`): receive/transmit on all channels | documented |
| C3 | Controller mode | the third page (`C`): 0 off, 1 receive only, 2 transmit only, 3 both | documented |
| C4 | Program-change mode | the fourth page (`P`): 0 off, 1 receive only, 2 transmit only, 3 both | documented |
| C5 | Store enable | the fifth page (`S`): 1 lets CC 28 overwrite a preset over MIDI; off at power-on | documented |

## Messages

| ID | Message | Function | Source | Tag |
|---|---|---|---|---|
| M1 | Program change 0–99 | recall a preset (1–100) | chart | documented; code (clamped to < 100) |
| M2 | CC 20 | preset select | controller table | documented; code |
| M3 | CC 21 | Edit A parameter (algorithm-dependent; the delay time on the delay presets) | controller table | documented; code |
| M4 | CC 22 | Variation | controller table | documented; code |
| M5 | CC 23 | Edit B parameter (feedback on the delay presets) | controller table | documented; code |
| M6 | CC 24–27 | EQ and engine parameters | controller table | documented; code |
| M7 | CC 28 | store the current settings to a preset directly (only when store-enable is on) | manual | documented; code |
| M8 | CC 29 | the IN/OUT (bypass) state | controller table | documented; code |
| M9 | CC 30 | the Mix-mode state | controller table | documented; code |
| M10 | Clock, transport, SPP, notes, bend, pressure | not used | chart | documented; code (real-time bytes dropped in the UART ISR) |
| M11 | SysEx | the chart marks it ✕ both ways | chart | documented; **but the firmware has an undocumented set — see [midi-undocumented.md](midi-undocumented.md)** |

Exactly CC 20 through CC 30 are acted on (eleven controllers); the firmware's control-change handler rejects any
other controller number [code].

## Where the unit differs from the documents

| ID | The document | The firmware | Tag |
|---|---|---|---|
| D1 | the chart marks SysEx ✕ sent and received | the firmware answers four undocumented SysEx commands and can transmit a whole-unit dump ([midi-undocumented.md](midi-undocumented.md)) | code |
| D2 | the "MIDI menu" has five pages | there are **six**: the manual itself describes a sixth page `d` for the SysEx dump after saying there are five | documented (the sixth page is described); code |
| D3 | page `d` = 1 "receive … the unit will wait for data" | no code path receives and stores an incoming dump over MIDI in this build (no `0F` handler, no 7→8 unpacker, no bulk EEPROM-write loop); the dump appears **send-only** | code; inferred |
