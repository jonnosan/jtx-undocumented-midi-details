# Alesis QuadraVerb Plus: documented MIDI implementation

What Alesis document for the QuadraVerb and its Plus addendum, restated in our own words, with the SysEx program
format as [reverse-engineered by Bob Page in 1989](https://discmaster.textfiles.com/view/5646/audioversion4.94knowledgemediaresourcelibraryoctober1994.iso/unix/midi_doc/qdrvrbsy). The last section says where the firmware adds to the documents.

## Sources

| ID | Document | Used for |
|---|---|---|
| D1 | Alesis QuadraVerb owner's manual (V1) | channels, program change, modulation, the configurations, the general CC-number list |
| D2 | Alesis QuadraVerb Plus users manual addendum | the Plus-only configurations (resonators, ring modulator, sampling, multi-tap delay, auto-pan/tremolo) and their parameters |
| D3 | [Bob Page, QuadraVerb SysEx / program format notes](https://discmaster.textfiles.com/view/5646/audioversion4.94knowledgemediaresourcelibraryoctober1994.iso/unix/midi_doc/qdrvrbsy) (1989) | the SysEx program dump format and the 7-to-8 bit packing |

Details and links in [sources.md](sources.md).

## Conventions

| ID | Item | Value | Tag |
|---|---|---|---|
| C1 | Ports | MIDI IN and one shared THRU/OUT jack. With MIDI THRU on it echoes everything received except SysEx; the same jack is the output for program changes and dumps | documented |
| C2 | Channels | receive on 1–16, or Omni. In Omni it responds on every channel and transmits on channel 1. MIDI settings are global, not stored per program | documented |
| C3 | SysEx program | a program is 147 bytes; it is packed for MIDI as a continuous bitstream (see Conventions below) | documented (D3) |
| C4 | Packing | the 147-byte program is treated as one continuous bitstream and sent MSB first. Because a MIDI data byte carries 7 usable bits (bit 7 is always 0), every 7 bits of program data become one MIDI data byte: 7 payload bytes (56 bits) map onto 8 MIDI bytes (8 × 7 = 56 bits) | documented (D3) |

## Messages

### Channel messages

| ID | Message | Function | Source | Tag |
|---|---|---|---|---|
| M1 | Program change | selects a program (00–99). Mode OFF / ON / TABLE: ON follows incoming program changes; TABLE is a 128-entry map from incoming program numbers (0–127) to its programs (00–99). It also *sends* a program change when a program is chosen from the front panel | D1 | documented |
| M2 | Control change | used as modulation sources (see M4). The manual gives a general CC-number list, not a per-CC behaviour chart | D1 | documented |
| M3 | Note on / note off | documented only indirectly, through the Plus Resonators and Sampling configurations, which the addendum says are "played" from MIDI notes (the firmware mechanism is in [midi-undocumented.md](midi-undocumented.md)) | D2 | documented |

### Modulation (the MOD button)

| ID | Item | Value | Tag |
|---|---|---|---|
| X1 | Slots | up to 8 modulation routings per program (one later manual page says 6; the overview says 8) | documented |
| X2 | Sources | pitch bend, aftertouch, note number, note velocity, or any CC number | documented |
| X3 | Targets | most parameters: reverb decay, pre-delay, input mix and mix level; delay time, feedback and mix; LFO speed and depth; EQ bands; rotary-speaker speed and motor. The Plus adds the multi-tap taps, pan/tremolo, ring-mod shift and resonator pitch/decay | documented |
| X4 | Amplitude | positive or negative | documented |

### System and sync

| ID | Message | Function | Tag |
|---|---|---|---|
| Y1 | SysEx | an enable page; Send MIDI Program dumps one program, all programs, or the edit buffer to a MIDI recorder or another QuadraVerb, in the D3 packed format | documented |
| Y2 | MIDI clock / tap tempo | **none**: no tempo, BPM, tap or clock feature anywhere in the manual, and no MIDI implementation chart (only the general CC list). Start/Stop and Song Position are not mentioned. Delay time is set in milliseconds | documented |

### Plus configurations (documented in the addendum)

| ID | Addition | What it is | Tag |
|---|---|---|---|
| P1 | Resonators (configuration 7: resonator → delay → reverb) | five tuned resonators whose pitches follow incoming MIDI notes chromatically; per-resonator Tune (−24 to +36 semitones), a shared Decay (0–99), and a Gate of MIDI GATED or CONTINUOUS; Decay is a modulation target | documented |
| P2 | Ring modulator (configuration 6: ring mod → delay → reverb) | spectrum shift with up and down outputs and their mixes | documented |
| P3 | Sampling configuration | up to 1.55 s, triggered by audio or the front panel; playable from MIDI notes (base note 60 at original pitch; a one-shot mode plays to the end) | documented |
| P4 | Multi-tap delay | within the 5-band EQ → pitch → delay path: up to 8 taps, each with time, level, pan and feedback | documented |
| P5 | Auto-pan and tremolo | in the EQ → pitch → delay → reverb configurations: speed and depth, no tempo sync | documented |

## Where the unit differs from the documents

| ID | Item | Finding | Tag |
|---|---|---|---|
| W1 | Note handling | the addendum presents the Resonators as effects that "generate a pitch"; the firmware shows that the pitch is actually driven by MIDI Note On, handled by a dedicated dispatcher branch ([midi-undocumented.md](midi-undocumented.md)) | code |
| W2 | Modulation slot count | the documents disagree (6 vs 8 slots); not resolved from the code here | documented |
