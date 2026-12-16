# Korg volca bass: documented MIDI implementation

## Sources

The volca bass owner's manual and Korg's MIDI implementation chart (v1.01, 2013) and MIDI implementation text
(rev 0.01). The chart and text describe **receive only**; they state the unit transmits nothing and has no MIDI
Out jack. Details in [sources.md](sources.md).

## Conventions

- The unit has a **MIDI IN only** (5-pin DIN); the chart states no MIDI Out. (documented)
- MIDI channel 1–16, memorised; set by holding MEMORY at power-on and pressing a step key. (documented)
- Several received messages are gated by global parameters: channel voice/CC messages by **MIDI RX ShortMessage =
  On**, and the real-time/clock messages by **MIDI Clock Src = Auto** (ignored when Internal). (documented)

## Messages

| ID | Message | Function | Tag |
|---|---|---|---|
| M1 | Note On / Off | notes 0–127, velocity 1–127 | documented |
| M2 | Pitch Bend | received | documented |
| M3 | CC 5 | Slide Time (MIDI only — not settable from the panel) | documented |
| M4 | CC 11 | Expression (MIDI only) | documented |
| M5 | CC 40 | Octave (6 bands across 0–127) | documented |
| M6 | CC 41 / 42 | LFO Rate / LFO Int | documented |
| M7 | CC 43 / 44 / 45 | VCO 1 / 2 / 3 pitch | documented |
| M8 | CC 46 / 47 | EG Attack / EG Decay-Release | documented |
| M9 | CC 48 | Cutoff EG Int | documented |
| M10 | CC 49 | Gate Time (MIDI only) | documented |
| M11 | Song Position Pointer | selects step 1–16 (Clock Src = Auto) | documented |
| M12 | Clock / Start / Stop / Continue | followed when Clock Src = Auto; ignored when Internal | documented |
| M13 | Active Sensing | received | documented |
| M14 | All Notes Off (CC 123–127) | received | documented |

## Transmitted (per the chart)

The chart marks **every Transmitted column ✕** and **System Exclusive ✕ / ✕** (neither transmitted nor received).
In other words, the documented device sends nothing and speaks no SysEx.

## Where the unit differs from the documents

The firmware does **not** match the chart on the transmit and SysEx rows:

- The firmware contains a complete **MIDI transmitter** (clock, Start, Stop, Song Position, Active Sensing) and a
  full **Korg SysEx** request/reply + dump/load implementation — none of which the chart lists. The transmit path
  is wired to an **unpopulated MIDI OUT** footprint, so it is invisible on a stock unit but present in the code.
  See [midi-undocumented.md](midi-undocumented.md). (code)
- The documented **receive** set above is consistent with the code; it was read from the firmware's parser but
  not re-verified on a unit here (nothing was sent to hardware). (code)
