# Studio Bridge: undocumented control (USB, and what MIDI doesn't do)

**In progress.** Nothing in TASCAM's documents describes a way to read or control the recorder from a computer except
DAW control mode (where the unit is the controller). The firmware has one: a USB vendor channel, shared with the rest
of TASCAM's mixer/recorder family. This page has what is mapped so far.

> **Hazard: this channel can freeze the unit.** On 14 Dec 2026, after about 250 context probes (`61 <block> 62
> <channel> <parameter as a flag>`, see "Grammar") on top of about 150 sweep messages, the Studio Bridge hung
> completely: no answer on USB (the host could not even read the sample rate), the display frozen, the armed tracks'
> REC lights out and STOP lit. A power cycle brought it back completely normal; nothing was changed or damaged.
>
> **A single MIDI Start (FA) left its MIDI OUT a few seconds before the first USB error**, with nobody touching the
> panel. So a unit entering this failure **can start everything clocked from it**. What triggered it at that moment
> is unknown: the last control message was one to three minutes earlier.
>
> **An immediate reply proves nothing**: every probe pass ended with the identity query answering normally, and the
> freeze came a minute or two later. Probe this channel only with someone at the unit who can power it off, and with
> anything it could start switched off. The four queries in the summary table were run many times over hours without
> trouble and are the known-safe set [measured 14 Dec 2026].

## Summary

| ID | Find | Tag |
|---|---|---|
| X1 | A **USB vendor control channel** on the ordinary USB cable, working alongside audio and MIDI with no kernel driver detached | measured 14 Dec 2026 |
| X2 | Four queries answer: **identity** (`31`), **sample rate** (`18`), **per-channel state stream** (`71`, level and arm flags) and **record-arm/recording state** (`3B`) | measured 14 Dec 2026 |
| X3 | No other id answers a bare request (every id 0x01–0xFF tried except a deny list), and nothing answers inside a block context for parameters 0x41–0x5E | measured 14 Dec 2026 |
| X4 | The firmware pushes nothing unsolicited: panel changes are not announced, state must be polled | measured 14 Dec 2026 |
| X5 | TEAC's SysEx wrapping of the same messages is **ignored** on the DIN MIDI IN | measured 14 Dec 2026 |
| X6 | A **virtual key press** (`1C`/`1D`) exists in TEAC's library; its key codes are unknown and it has not been tried | code (host library) |

## Messages

### Transport

| ID | Direction | Setup packet | Use |
|---|---|---|---|
| U1 | OUT | `bmRequestType 0x40`, `bRequest 0x1D`, value 0, index 0 | send a command message (≤ 64 bytes) |
| U2 | IN | `bmRequestType 0xC0`, `bRequest 0x1E`, value 0, index 0, length 64 | read the unit's reply queue |

A message is a list of entries `[id][type][payload]` ended by `00 00`. Types: 0 end, 1 flag (no payload), 2 u8,
3 u16 LE, 4 u32 LE, 5 blob (`[len][bytes]`). Replies carry entry `A1` = 1 when the unit is ready (TASCAM's app waits
for it before each command) and `12` for debug text [code: host library; measured].

**The reply queue is a stream, not one answer per question.** A long answer takes many `1E` reads; a sweep that asks
the next question before draining the last answer credits the leftovers to the wrong id. Drain first [measured].

### Command ids

Read from TEAC's `usctl` library (statically linked into the settings-panel app, with its factory-test source paths
left in) and the Update Manager's build of it [code: host apps]. The last column is what our unit did.

| ID | id | Command | On the Studio Bridge, 14 Dec 2026 |
|---|---|---|---|
| C1 | `31` | query: version, build and identity (replies `32`–`37`) | **answers** |
| C2 | `32` / `33` | version (u16, 100 = V1.00) / build (u16) | **100 and 17** |
| C3 | `34`–`37` | product name, build date, build time, signature | **"Studio Bridge", "Aug 19 2024", "20:01:05", "M24R_A"** |
| C4 | `3B` | record function | **answers: the 24 tracks' arm state** (below) |
| C5 | `18` / `17` | debug: get / set an internal frequency | **get answers 48000** (the sample rate); set not tried |
| C6 | `71` / `72` | meter query / data | **answers: a four-block per-channel stream** (below) |
| C7 | `14` / `15` | auto power save get / set | no reply (a Model 12 feature) |
| C8 | `38` | serial number get / set | not sent |
| C9 | `41`–`62` | channel assign, fader, mute, stereo pairing (mixer models) | no reply as bare flags |
| C10 | `13` | debug: all LEDs on/off | not sent |
| C11 | **`1C` / `1D`** | **debug: key down / key up**, a virtual front-panel key (u32 key code) | not sent: key codes unknown; no call site in the app's UI, so whether the firmware still implements it is unknown |
| C12 | `21`–`28` | firmware update and checksum | **never send** |
| C13 | `A2` | config erase | **never send** |
| C14 | (Update Manager) | get / put date and time; set serial; set Bluetooth address (other models); the update sequence `setUpdateMode`, `WriteStart`, `DataTransfer`, `DataCheck`, `getstatus`, `getbuf` | ids not read out yet; the update steps are never to be sent |

### `3B`: record-arm and recording state

A 24-byte blob, byte *n*−1 = track *n*, following each track's REC button [measured 14 Dec 2026]:

| ID | Value | REC button | Meaning |
|---|---|---|---|
| A1 | `00` | unlit | not armed |
| A2 | `02` | blinking | armed, standby |
| A3 | `01` | lit | recording |

Steady across repeated reads. It does **not** show the transport: armed tracks stay `02` through play and stop.

### `71`: the per-channel stream

One `71` query returns about 160 reads' worth of entries: `61 <block>`, then per channel `62 <channel 1–24>` and
`72 <value>`, for four blocks [measured 14 Dec 2026]:

| ID | Block | Holds | Evidence |
|---|---|---|---|
| B1 | 4 | **level**, a linear peak: dBFS = 20·log10(value / 32767) | 0–1 on quiet channels, 29 (−61 dBFS) on idle gear noise, ~11,000–14,000 (about −9 dBFS) with sound in the room |
| B2 | 6 | an arm flag: 1 on exactly the armed tracks | two tracks armed → those two read 1 |
| B3 | 7 | a second arm flag, the same | the same |
| B4 | 3 | all zeros in every reading; by the family's numbering (below) the **computer bus**, expected non-zero while the computer plays audio in | measured (zeros); inferred (meaning) |

24 channels = the 22 inputs plus the main mix L/R. Blocks 6 and 7 are not the INPUT or MON switches (no block
flags the tracks whose switches are pressed). TASCAM's app reads only block 4, for its meter bridge.

### Grammar

Read from the library's channel setters [code: host library]: a request sets a context, then names a parameter.

    61 <block>   62 <channel>   <parameter id> [value]

A parameter sent with a value (type 2) sets it; sent as a bare flag (type 1) it looks like a request, but the
family's kernel driver uses a trailing bare flag to mean "apply", so **a flag is not proven read-only**.

**What the family adds** (the Linux kernel's TASCAM US-16x08 mixer driver, 2017, reverse-engineered from USB captures
and independent of TEAC's library) [reported]:

| ID | Fact | Bearing on the Studio Bridge |
|---|---|---|
| K1 | The same channel exactly: request `1D`/`40` out, `1E`/`C0` in, the same entry format; its meter query is our `71` | an independent confirmation of the above |
| K2 | Blocks: 1 output, 2 master, 3 input from the computer bus, 4 input channel | block 4 = level matches; block 3 = computer bus |
| K3 | Parameter ids run to `B2`: route `41`–`43`, buss out `44`, bypass `45`, EQ `51`–`55`, fader `81`, pan `82`, mute `83`, phase `85`, compressor `91`–`97`, meter request `B1` (reply `B2`) | the Studio Bridge's own replies carry `72`, above the 0x41–0x5E range tried in context; **0x60–0xFF inside a block is untried** |
| K4 | One read-shaped request never sent here: `62 02 <ch> 61 02 04 B1 01 00 00`, a channel's compressor meter | untried |

These are the family's **mixer** commands (digital faders, mutes, assign on the Model 12/16/24). The Studio Bridge's
mixer is analogue, which likely explains why none of them answer [inferred].

### TEAC's control SysEx (ignored)

TASCAM's Update Manager wraps the same messages in SysEx: `F0 4E 50 23 00`, then the message's bits LSB first
repacked 7 to a byte (bit *i* of the stream is bit `i & 7` of message byte `i >> 3`; output byte *j* carries stream
bits 7*j* to 7*j*+6), then `F7` [code: Update Manager]. Sent to the Studio Bridge's DIN MIDI IN (proven to arrive: the
unit forwards its MIDI IN to USB cable 0, where it echoed) and on all four USB MIDI cables, the identity and record
queries got **no reply** anywhere [measured 14 Dec 2026]. Not tried: with DAW control mode on.

## How it was found

The channel was read out of TASCAM's ModelMixer Settings Panel for Mac, which links TEAC's internal `usctl`
factory-test library statically (its `ustest/usctl.c`, `usmsg.c`, `usbdevs.c` source paths remain in the binary);
Ghidra decompiled every `usctl_*` function. That is how TASCAM's app reads meters and the firmware version. The
Update Manager's build of the same library added the SysEx wrapping and the extra commands. Each query was then
tried on the unit over USB; a sweep of every id in the getters' flag shape found the four that answer; a 240-second
watch of the reply queue (44,228 reads) while the panel was worked showed only the ready status.

No other public work on the Studio Bridge or the Model series was found (searched 14 Dec 2026); the key codes for
`1C`/`1D` are not public anywhere we could find [reported]. TASCAM's other published control protocols (HS-series
RS-232C, DA-6400 Telnet and others) are for other product lines.

## Open questions

| ID | Question |
|---|---|
| Q1 | Parameters 0x60–0xFF inside each block (K3), with someone at the unit |
| Q2 | The transport state: no query found yet |
| Q3 | The virtual key press `1C`/`1D`: is it implemented, and what are the key codes? A read-only watch for debug text (`12`) while pressing keys found nothing |
| Q4 | A setter for the `3B` blob (arming tracks remotely) |
| Q5 | Block 3 while the computer plays audio in |
| Q6 | The date/time get/put ids |
| Q7 | Whether TEAC's SysEx is parsed with DAW control mode on |
