# Alesis QuadraVerb Plus: boot and firmware

From the Plus OS EPROM read off line. **Nothing here has been tried on a unit.**

## Firmware images

| ID | Item | Value | Tag |
|---|---|---|---|
| F1 | Store | the OS is a single socketed EPROM, a 27C512, holding the whole 8051 code space (64 KB). The "Plus" *is* this EPROM: a Plus is an EPROM swap into original QuadraVerb hardware | code; inferred |
| F2 | Image format | a raw 8051 code image, 65,536 bytes (the full code space), no header or container | code |
| F3 | Builds read | v2.03 and v2.00, each 64 KB. The two differ in about 73 % of their bytes, so v2.00 is a recompile, not a patch — a byte-diff gives nothing useful. Versions and SHA-256 in [sources.md](sources.md) | code |

## Boot sequence

| ID | Step | Tag |
|---|---|---|
| B1 | At power-on the 8051 fetches from `0x0000`, which is `LJMP 0x11B9`, jumping into the OS entry | code |
| B2 | The OS runs from the EPROM; there is no separate loader stage and no readable boot strings (the display text is packed) | code |
| B3 | MIDI is brought up on the 8051 serial port, feeding the status-byte dispatcher (around `0x6E00`) | code |

## Firmware update

| ID | Item | Value | Tag |
|---|---|---|---|
| U1 | Update path | **none in the field**: no MIDI firmware-update message, no loader. The firmware is the socketed EPROM | code; inferred |
| U2 | Changing it | a different firmware (a factory revision, or a custom build) means burning a new 27C512 and swapping the socketed chip — which is exactly what going from a QuadraVerb to a QuadraVerb Plus is | code; inferred |
| U3 | Recovery | reverting is the same operation in reverse: swap the EPROM | inferred |

## Open questions

| ID | Question |
|---|---|
| Q1 | The reverb/effects coefficient format the MCU writes into external memory (the interesting unknown; would want the schematic) |
| Q2 | What the v2.03 ↔ v2.00 recompile changed in behaviour (no useful byte-diff is possible) |
| Q3 | Whether other Plus EPROM revisions exist beyond v2.00 and v2.03 |
