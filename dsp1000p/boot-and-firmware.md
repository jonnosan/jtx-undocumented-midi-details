# Behringer DSP1000P: boot and firmware

## Firmware images

| ID | Item | Value | Tag |
|---|---|---|---|
| F1 | Where it lives | a socketed 28-pin EPROM on the front-panel board, labelled "DSP1000P REV 1.0a"; 32 KB | code; the socket observed |
| F2 | Distribution | **none** — there is no in-field update: no flash, no loader, no update file. A new program means burning a chip | code; inferred |
| F3 | Read as | the chip reads as a 27C256 (32 KB); read on a programmer as a 27C512 it gives two identical halves (the extra address line has nothing to drive) | code |
| F4 | On-chip format | plain 8051 code, **once data bits 3 and 4 are un-crossed** (the board swaps them; see [hardware.md](hardware.md)); no checksum, header or compression | code |
| F5 | DSP microcode | the upper part of the image (from about `0x3E13`) is the DSP's microcode/coefficient tables, streamed to the DSP over the host port at boot | code; inferred |

## Boot sequence

From power-on the reset handler sets the stack, clears RAM, starts the ~1 ms timer tick and the UART, boots the
DSP over the host port, then reads the front-panel keys **once** and acts on the exact code held [code]:

| ID | Held at power-on | Does | Tag |
|---|---|---|---|
| K1 | EFFECT + STORE (~2 s) | **factory reset**: rewrites all 100 presets from a default table in the EPROM, counting the numbers up on the display. Documented | documented; code |
| K2 | a single button (one of the EFFECT/STORE pair) | **shows "1.0"** on the display and holds it until the key is released — an **undocumented version display**; the manual describes no such thing | code; the button identity (EFFECT vs STORE) not yet pinned |

There is **no test, self-test, diagnostic or service mode** anywhere in the image: the only fixed display
patterns are this version string and the Mix-mode two-dash display. Normal running shows the current preset
number [code].

## Firmware update

| ID | Item | Value | Tag |
|---|---|---|---|
| U1 | In-field update | none; the code cannot rewrite its own program (no flash, no writable program memory) | code; inferred |
| U2 | Settings vs program | the 1 KB I²C EEPROM holds presets and settings and is written in normal use; the **program** EPROM is read-only to the CPU | code |
| U3 | Custom firmware | feasible by **replacing the EPROM**: no checksum gates the image, and a patched image need only be re-scrambled (D3/D4 swapped) before burning. An electrically-erasable 28-pin part (or a 27C512 carrying two 32 KB images selected by its A15 pin) can stand in. **Native downloaded code is not possible** without added hardware — the CPU fetches code only from the EPROM, the serial EEPROM is not in the code space, the 256-byte RAM is not executable and there is no external RAM; a download-and-run scheme would have to be a bytecode interpreter built into a replacement image | code; inferred |

## Open questions

- The exact button (EFFECT or STORE) that triggers the power-on version display.
- Whether the manual's MIDI page `d` = 1 (receive a dump) is implemented at all in this build (see
  [midi-undocumented.md](midi-undocumented.md)).
