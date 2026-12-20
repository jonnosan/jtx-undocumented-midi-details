# Novation Drum Station: sources

## Documents

| ID | Title | Version, date | Where from | Used for |
|---|---|---|---|---|
| D1 | D-Station user guide (owner's manual) | version 1.1, © 2002; MIDI chart version 1.0, 10 May 1996 | [Novation's legacy downloads](https://downloads.focusrite.com/novation/synthesisers-legacy/drumd-station) ([the PDF](https://fael-downloads-prod.focusrite.com/customer/prod/downloads/D-Station%20User%20Guide%20-%20EN.pdf); the same file is on [archive.org](https://archive.org/download/synthmanual-novation-drum-station-owners-manual/novationdrumstationownersmanual.pdf)) | all documented MIDI, the panel and modes, the version display, specifications |
| D2 | DrumStation Rack owner's manual, first version | 1996 (a scan) | [Zoe Blade's notebook](https://notebook.zoeblade.com/Downloads/Documentation/Novation/DrumStation_Rack_V1_owners_manual.pdf) | the first version's text |
| D3 | Addendum to the first manual | 21 May 1996 | [Zoe Blade's notebook](https://notebook.zoeblade.com/Downloads/Documentation/Novation/DrumStation_Rack_V1_amendments.pdf) | 8-voice polyphony, fixed CC map, the Bass Station CC sharing, percussion-map corrections |

Facts are paraphrased from these documents, not quoted. Although D1 is titled D-Station, it calls the unit
DrumStation throughout and its MIDI chart is the 1996 one, so it fits the first version too (inferred).

## Firmware builds read

None. For reference, the dump that [MAME](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp)
uses (not read by us, not linked):

| ID | ROM | Size | CRC32 | SHA-1 |
|---|---|---|---|---|
| R1 | `v1.2.u15` (program) | 32,768 bytes | `ab9a8654` | `1914254c714d35031a456c71b1f9f9191df9126d` |
| R2 | `v1.2.u28` (samples) | 524,288 bytes | `dbbc9cfe` | `61474c0bc6cfff3efe95527c57e4891f886b02aa` |

## Tools

| ID | Tool | Used for |
|---|---|---|
| T1 | [MAME](https://github.com/mamedev/mame)'s driver source | the hardware and memory map (read, not run) |
| T2 | a hex viewer | the SysEx dump's header and byte range |

## Prior art

| ID | Project | What it covers |
|---|---|---|
| A1 | [MAME's `drumsta.cpp` driver](https://github.com/mamedev/mame/blob/master/src/mame/novation/drumsta.cpp) (R. Belmont, AJR) | a working emulation since [26 Oct 2026](https://github.com/mamedev/mame/commit/6ec57cdad9): chips, data-space map, keys, knobs, DSP loading, DACs, the v1.2 ROMs |
| A2 | [polynominal.com: Drum Station](https://www.polynominal.com/novation-drum-station/index.html) and [Drum Station V2](https://polynominal.com/novation-drum-station-v2/index.html) | the versions, OS 1.3 in the V2, ADSP-2181 and AD1859; lists the service manual and an EPROM dump as wanted |
| A3 | [Zoe Blade's notebook: DrumStation](https://notebook.zoeblade.com/DrumStation.html) and [her guide](https://notebook.zoeblade.com/DrumStation_guide.html) | the first manual and addendum, a program dump file and how to load it |
| A4 | [Sonicstate: Novation Drumstation](https://sonicstate.com/synth/novation_drumstation/) | owners' notes (an undersized early power supply, voice stealing) and a Windows SysEx editor, whose link is dead |
| A5 | [Sound On Sound's review](https://www.soundonsound.com/reviews/novation-drumstation) (1996) | the original unit and its polyphony |

We found no SysEx specification, firmware disassembly, service manual or test-mode report.
