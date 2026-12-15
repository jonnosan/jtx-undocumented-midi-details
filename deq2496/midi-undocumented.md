# Behringer DEQ2496: undocumented MIDI

Everything the 2.5 firmware accepts or sends that Behringer's documents do not describe. "Index" below is a byte's
position in the whole edit-buffer message, counting the opening `F0` as 0.

## Summary

- **Five self-sent streams** give the meters, both gain reductions, the 61-band RTA and the measured sample rate
  as numbers, many times a second [code; measured 15 Dec 2026].
- **The edit buffer is a full read-back**: request preset 0 and every setting is in the reply, at the positions
  mapped below [measured 15 Dec 2026].
- **`62` sends every parameter as NRPNs** [code; not tried].
- **The write rules in stereo link** are not what the parameter table suggests (left writes set both sides; right
  writes mostly ignored) [measured].

## Messages

### The streams

Each is switched on by a `22` write of **offset 127 = 1** in its module (0 switches it off; NRPN increment and
decrement toggle it too), and needs SEND SYSEX on. The firmware's periodic task runs a module's update whenever
its page is shown **or** its stream is on, so a stream runs whatever page is on screen. Each message is thinned to
every 5th pass of its task (every 10th for `2A`) [code]. Rates and lengths below were measured on a unit.

| ID | Message | Switched by | Payload after the command byte | Rate | Tag |
|---|---|---|---|---|---|
| S1 | `26` meter | module 12 | `06`, then three 14-bit values: **left, right**, and a third that stayed 0 with no measurement mic (presumably the SPL reading). Display units (the bar graph, clamped at 239), not dB | about 9/s | code; measured (pink noise moved left and right together) |
| S2 | `27` DYN | module 4 | `08`, then eight 7-bit values; read 61 61 0 0 61 61 0 0 with no signal | about 9/s | code; measured (fields not yet named) |
| S3 | `28` DEQ | module 2 | `04`, then four 7-bit values; read 61 61 0 0 with no signal | about 10/s | code; measured (fields not yet named) |
| S4 | `29` RTA | module 9 | `40`, then **61 band values** (one byte each, display-scaled to the RTA's range) and three setting bytes | about 8/s | code; measured |
| S5 | `2A` sample rate | module 5 | `02`, then a 14-bit value: the **measured input sample rate ÷ 10** (read 9,472–9,727, i.e. about 96 kHz, on an internal 96 kHz clock) | about 5/s | code; measured |

### Other commands

| ID | Message | Function | Tag |
|---|---|---|---|
| X1 | `62` | send every parameter of modules 0–7 as NRPNs, through the same path as a panel edit; so it needs SEND CC on and CC mode NRPN. Firmware 2.5 `0x2D2F0` | code |
| X2 | `20` with preset 0 | replace the edit buffer; every module is re-applied and the screen shows "MIDI: EDIT BUFFER RECEIVED!" | code |
| X3 | `22` module 127, sent twice | a second select of the same menu steps to its next page, as a second key press does | measured 15 Dec 2026 |
| X4 | menu numbers 10 and 13 via module 127 | 10 is the COMPARE action (it swaps edited and stored settings); 13 is the auto-EQ page | code |

The command dispatcher (2.5 `0x2EC56`) handles exactly `01 20 21 22 24 34 60 61 62 76`; every other command byte
is ignored [code].

### The edit buffer (reply to `60 00`)

378 bytes: `F0 00 20 32 <ch> 12 20 <preset> 02 5D`, then one block per module 0–7 (0x15D bytes in all), the
channel mode (index 359: 1 = stereo link), the 16-character title (360–375), one more byte (376), `F7`. Positions
measured by writing each value and seeing which bytes moved [measured 15 Dec 2026]; the block sizes match the
firmware's unpacking code (2.5 `0x2DA8C`) [code].

| ID | Module | Indexes | Layout |
|---|---|---|---|
| E1 | 0 GEQ | 10–78 | 10–12 channel, GEQ mode, selected band; **band k (0–30): left at 13 + 2k, right at 14 + 2k**; gain offset left 75, right 76 |
| E2 | 1 PEQ | 79–185 | 79–81 page, channel, filter number; **5 bytes per filter n (0–9): left at 82 + 5n, right at 132 + 5n**: bandwidth, frequency (2 bytes), gain, then one more (presumably the filter mode) |
| E3 | 2 DEQ | 186–258 | 186–188 page, channel, band; **11 bytes per band b (0–2): left at 189 + 11b, right at 222 + 11b**: gain, threshold, ratio, attack (2), release (2), one byte (presumably the filter mode), frequency (2), bandwidth |
| E4 | 3 WIDTH | 259–271 | in offset order: index = 259 + offset |
| E5 | 4 DYN | 272–308 | compressor/expander **left at 275, right at 284**: mode, gain, threshold, ratio, attack (2), release (2), knee; **limiter left at 293, right at 299**: hold (2), threshold (2), release (2) |
| E6 | 5 I/O | 309–330 | in offset order: index = 309 + offset |
| E7 | 6 FBD | 331–341 | in offset order: index = 331 + offset |
| E8 | 7 BYPASS | 342–358 | 342 selected module; then **(left, right) pairs** for GEQ, PEQ, DEQ, DYN, WIDTH, LIMIT (343–354). The bypass relay is not stored |
| E9 | — | 376 | 2 when the buffer came from read-only preset 0, and a preset stored with 2 there came back locked: presumably the protection state [inferred] |

Values are stored in the units of the document's parameter table (for example DYN threshold 0–60 = 0 to −60 dB,
WIDTH 0–30 = 0.0 to 3.0). The DYN ratio steps, from the firmware's own label table: 1:1.1, 1.2, 1.4, 1.6, 1.8, 2.0,
2.5, 3.0, 3.5, 4.0, 5.0, 6.0, 8.0, 10, 20, 100 (indexes 0–15) [code].

### Write rules in stereo link

| ID | Write | Effect | Tag |
|---|---|---|---|
| W1 | a left-side offset (GEQ, PEQ, DEQ, DYN, limiter values) | sets **both** sides | measured |
| W2 | a right-side offset | ignored | measured |
| W3 | DEQ's two-byte right offsets (attack, release, frequency) | set **the right side alone** | measured |
| W4 | FBD's left on/off switch | sets the left side only; the right needs its own write | measured |
| W5 | PEQ frequency of a filter whose mode is OFF; DEQ band 3's attack, release and frequency; I/O noise gain | **never take** (two values tried each) | measured |
| W6 | BYPASS module flags (offsets 1–6 left, 7–12 right) | set both sides of the pair | measured |

## How it was found

The 2.5 update file was unpacked (see [boot-and-firmware.md](boot-and-firmware.md)) and its Blackfin application
decompiled whole in Ghidra with a community Blackfin module. The SysEx dispatcher, the outgoing-message header,
the five stream senders and the setters that set their flags were read; every finding above was then tried on a
V2 unit running 2.5 over DIN MIDI: one write at a time, each read back through the edit buffer and restored, with
the whole buffer compared before going on.

## Open questions

- Which of the DYN and DEQ stream values is which (they need programme through the unit with compression active).
- The meter stream's third value with a measurement mic connected.
- `62` on a unit with NRPN mode on.
- The selectors (page, filter modes, input, clock, protocol) were not mapped by write-and-read-back; the I/O
  input value 1 is the pink-noise generator [code; used once].
- Whether the live settings survive a power cycle without a preset recall.
