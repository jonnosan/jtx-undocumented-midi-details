# KP3+: boot and firmware

## Firmware images

The update ships as a **`KORG SYSTEM FILE`** (a `.VSB` file inside the updater), and the device's own update
function writes its payload to the on-chip flash.

| ID | Field | Value | Tag |
|---|---|---|---|
| B1 | Container | 256-byte ASCII header, then the payload | code |
| B2 | Header | the magic `KORG SYSTEM FILE`, a product name, `SYSTEM`, a version field (`00 00 01 04` for 1.04) and the three-byte model ID `00 01 1A` (the same bytes as the SysEx header) | code |
| B3 | Payload | 256 KB — the H8S on-chip flash, vectors at offset 0, code from `0x210`; **not encrypted or compressed** | measured (entropy ≈ 6.9 bits/byte); code |

## Boot sequence

From reset (`0x210`) the startup code writes the on-chip I/O registers, configures the bus controller (a write to
the wait-control register `0xFFFED2`), and clears on-chip RAM from `0xFFB000` to `0xFFEFC0` — a `0x3FC0` span that
matches the part's 16 KB of RAM. [code]

**The DSP program lives in this H8S flash and is streamed to the DSP over the host port at boot** — not from a
separate flash or the SD card. The `0x71` MIDI service command (see [midi-undocumented.md](midi-undocumented.md))
exposes the same host-port load mechanism. [code; the host-port identity inferred]

## Firmware update

The update is a plain public download from the maker (no form, no login); the Windows updater sends the `.VSB`
payload to the unit, which writes it to flash. The image carries no CRC or signature field of its own. [code / documented]

## Open questions

- Whether a power-on key combination opens a hidden service or test mode (not established from the code).
- The exact SD-card interface and its command path.
