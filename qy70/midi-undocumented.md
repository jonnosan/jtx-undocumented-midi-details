# Yamaha QY70: undocumented MIDI

Everything the Ver 1.10 firmware accepts that no Yamaha document for the QY70 describes. There are two headline
findings: a SysEx message that **injects events into the panel/UI event queue** (the inject half of a remote
panel), and a SysEx message that drops the unit into its factory **test mode**. **Nothing here has been tried on a
unit**, and the test-mode entry in particular is a service path that can run destructive operations.

## Summary

- **A remote event-injection message**: `F0 43 7E 00 xx 7F F7`. The handler maps byte 4 (`0x08`–`0x0E`) to one of
  seven internal event codes (`0x10`–`0x16`) and **pushes it into the central panel/UI event queue** — the same
  queue the front-panel key scanner feeds and the main loop drains. So this message lets MIDI inject UI events,
  the way a remote panel would, though limited to those seven fixed codes rather than arbitrary key presses [code].
- **A factory test-mode entry over SysEx**: `F0 43 10 18 5A 00 F7`. The handler sets a flag in battery-backed RAM
  (at `0x600ee1`) and reboots; with the RAM magic present, the unit comes up in test mode [code]. Read from the
  code, **untested on hardware**, and in no maker document. The same mode is also entered by a **power-on key
  combination** (SONG + PATTERN + the ▶▶ forward key) [reported: [Yamaha's FAQ](https://faq.yamaha.com/usa/s/article/U0003450)].
- **A second, gated service command**: `F0 43 10 xx 5A 01 F7` reaches a handler that acts **only** when a
  power-on hardware/config flag is set (otherwise a no-op), so it is a factory/jumpered path [code].
- **No screen-read command exists.** Nothing in the dispatch reads the LCD (or its RAM shadow) and transmits it,
  so the QY70 offers the *inject* half of a remote panel but not the *screen-read* half [code].

## Messages

### SysEx receive dispatch

The receive handler (`FUN_03ccbc`) keys on the Yamaha manufacturer ID `43` at message byte 1 and branches by the
model/form byte:

| ID | Incoming | Handler | What it is | Tag |
|---|---|---|---|---|
| U1 | `F0 43 2n 4C …` | `0x48a3a` | XG parameter change (documented XG, model `4C`) | code; documented |
| U2 | `F0 43 3n 4C …` | `0x48b3e` | XG bulk dump / block (documented XG, model `4C`) | code; documented |
| U3 | `F0 43 <device> 5F …` | `0x5ce14` | native sequencer bulk dump / receive (documented, model `5F`, 147-byte SEQ blocks) | code; documented |
| U4 | **`F0 43 7E 00 xx 7F F7`** | `0x03cede` → `0x05cc7c` | **undocumented event injection** into the panel/UI queue (see below) | code |
| U5 | **`F0 43 10 18 5A 00 F7`** | sets flag `0x600ee1 = 1`, then **reboots** | **undocumented test-mode entry** (see below) | code; untested on hardware |
| U6 | `F0 43 10 xx 5A 01 F7` | `0x76476` | **undocumented service command, gated**: acts only when a power-on hardware/config flag is set; otherwise a no-op. Byte 3 (`xx`) is not checked | code |

(The Universal Identity Request `F0 7E 0g 06 01 F7` is also handled, replying with the device identity — that one
is documented, so it is covered in [midi-documented.md](midi-documented.md).)

### The event injection (U4)

| ID | Item | Value | Tag |
|---|---|---|---|
| E1 | Message | `F0 43 7E 00 xx 7F F7`, where `xx` is `0x08`–`0x0E` | code |
| E2 | Mapping | the handler maps `xx` `0x08`–`0x0E` to internal event codes `0x10`–`0x16` | code |
| E3 | Effect | each code is pushed into a 128-entry ring buffer at `0x605894` (index at `0x605892`) — the **central panel/UI event queue** | code |
| E4 | Why it is a panel hook | the front-panel **key scanner** pushes into the *same* queue (via a two-byte producer), and the **main loop** drains it to drive the UI. So injected codes enter the UI the way a key press does | code |
| E5 | Limits | only the seven fixed codes `0x10`–`0x16` can be injected this way (not an arbitrary key matrix position); what UI action each of the seven stands for is not yet decoded | code; open |

### The test-mode entry (U5)

| ID | Item | Value | Tag |
|---|---|---|---|
| T1 | Message | `F0 43 10 18 5A 00 F7` | code |
| T2 | Effect | the handler writes `1` to the test-entry flag at `0x600ee1` (in the 32 KB battery-backed work RAM) and reboots | code |
| T3 | Result | on the next boot, with the RAM magic present, the firmware starts in its factory **TEST** mode instead of normally | code; inferred |
| T4 | Risk | test mode can run RAM read/write tests and a **Factory Set** (reset of user memory); treat the whole path as **destructive until proven otherwise** | code; inferred |

What the test mode shows and does, and the second (panel) way in, are in
[boot-and-firmware.md](boot-and-firmware.md).

## How it was found

- The 2 MB main-CPU mask ROM (Ver 1.10) was read in Ghidra with the H8/300H module. The SysEx receive handler
  `FUN_03ccbc` branches on the manufacturer ID `43` and then on the model/form byte; the branch targets above were
  read from that dispatch [code].
- The `7E` handler (`0x03cede`) maps its data byte to `0x10`–`0x16` and calls the queue producer `0x05cc7c`, which
  stores one byte into the ring buffer at `0x605894`. The same buffer's two-byte producer is called from the
  front-panel scan code, and the buffer is drained in the main loop — which is how the injected codes reach the
  UI [code].
- The `18 5A 00` branch does not reach any tone-generator or sequencer code: it writes the test-entry flag at
  `0x600ee1` (in the battery-backed work RAM `0x600000`–`0x607FFF`, so it survives the reboot) and triggers a
  reboot [code]. The `10 xx 5A 01` branch reaches `0x76476`, which is guarded by a flag set only when the
  power-on read of the key-matrix latch at `0x480000` returned a particular value [code].
- The panel entry (SONG + PATTERN + ▶▶ at power-on) is corroborated by prior art: [Yamaha's factory-reset FAQ](https://faq.yamaha.com/usa/s/article/U0003450),
  and [a MAME change](https://github.com/mamedev/mame/pull/16906) that pinned the boot-time key check to a read of `0x480000` [reported].

## Open questions

| ID | Question |
|---|---|
| Q1 | Name the seven `7E` event codes (`0x10`–`0x16`): trace the queue consumer in the main loop to see which UI action each one performs |
| Q2 | Confirm on a unit that `F0 43 10 18 5A 00 F7` enters test mode: send it, observe the screen, and run **no** write or Factory-Set item (read-only) |
| Q3 | What `0x76476` (U6) does when its power-on flag is set |
| Q4 | Whether the code matches the quirk reported by [ryanmgilmore/schwung-qy70-editor](https://github.com/ryanmgilmore/schwung-qy70-editor) that XG (`4C`) dump/parameter **requests** are ignored while the `5F` sequencer dump answers |
| Q5 | Read the MAIN and SUB ROM versions off a real unit (the test mode shows them); is it the 1.10 studied here? |
| Q6 | The sub-CPU ROM, which would map the tone-generator command path and the SWP00 driver, has not been read |
