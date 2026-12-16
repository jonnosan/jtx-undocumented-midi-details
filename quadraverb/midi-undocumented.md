# Alesis QuadraVerb Plus: undocumented MIDI

What the Plus firmware does with MIDI beyond what the addendum spells out. The headline is that the firmware
receives MIDI notes, and that is the mechanism behind playing the Resonators. **Nothing here has been tried on a
unit; it is read from the code.**

## Summary

- The MIDI message dispatcher (around `0x6E00`) branches on the status byte and handles **Note On (`0x90`) and
  Note Off (`0x80`)** as well as Program Change, Control Change and SysEx [code].
- Note On has its own handler at `0x6A90`. This is what lets the Plus **Resonators be played from MIDI notes** —
  the addendum only says the Resonators "generate a pitch"; the firmware shows they are driven by note-on [code].
- The handler derives the resonator value by a **ROM table lookup indexed by the note number** (an 8051 `MOVC`
  read of a table near `0x1300`), so the note → pitch mapping is a **stored table, not computed**. The exact table
  contents (whether it is 12-TET across the range, and any velocity term) are **not yet decoded** [code; open].
- **No remote-panel command.** The SysEx surface is only the documented program-data format: there is **no
  screen-read** (nothing transmits the character LCD) and **no button-inject** (nothing feeds a synthetic key into
  the panel scan). Fitting a 1989 design, the QuadraVerb has no panel-remote hook [code].

## Messages

### MIDI dispatch

| ID | Message | Function | Tag |
|---|---|---|---|
| N1 | Status-byte dispatcher | the receive path feeds a dispatcher (around `0x6E00`) that branches on the MIDI status byte | code (`0x6E00`) |
| N2 | Note On (`0x90`) | handled by a dedicated routine; the mechanism behind the Plus Resonators (and, per the addendum, the Sampling configuration) responding to played notes | code (`0x6A90`) |
| N3 | Note Off (`0x80`) | handled; consistent with the MIDI-gated resonator behaviour the addendum describes (a resonator takes input only while its note is held, then rings out on release) | code |
| N4 | Program Change | handled in the same dispatcher (documented; see [midi-documented.md](midi-documented.md)) | code; documented |
| N5 | Control Change | handled in the same dispatcher, feeding the per-program modulation routings (documented) | code; documented |
| N6 | SysEx (`0xF0`) | handled in the same dispatcher; implements the program dump format [Bob Page documented in 1989](https://discmaster.textfiles.com/view/5646/audioversion4.94knowledgemediaresourcelibraryoctober1994.iso/unix/midi_doc/qdrvrbsy) (147-byte programs, 7-to-8 bit packing) | code; documented |

## How it was found

- The Plus OS EPROM (v2.03, 64 KB) was loaded into Ghidra's built-in 8051 module and about 412 functions were
  recovered. It is not a debug build: there are no readable strings (the display text is packed), so routines were
  followed by their behaviour, not by names [code].
- The MIDI serial-receive path leads to the status-byte dispatcher around `0x6E00`. Its branch table shows arms for
  Program Change, Control Change, SysEx (`0xF0`), **Note On (`0x90`) and Note Off (`0x80`)** [code].
- The Note On arm calls the handler at `0x6A90`. That the Plus accepts notes at all is the point: it is the
  firmware-level confirmation of the addendum's "play the Resonators from a keyboard" feature. The addendum
  describes the feature only as the Resonators generating a pitch [code; documented].

## Open questions

| ID | Question |
|---|---|
| Q1 | The exact note-number → resonator-pitch mapping inside the `0x6A90` handler (how up to five held notes are assigned to the five resonators, and how per-resonator Tune offsets combine with the note number) |
| Q2 | Velocity response of the note handler, if any |
| Q3 | How the Sampling configuration's note handling (base note 60 at original pitch) shares, or differs from, the same code path |
| Q4 | Whether anything is transmitted in response to received notes |
