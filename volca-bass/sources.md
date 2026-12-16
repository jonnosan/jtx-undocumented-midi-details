# Korg volca bass: sources

## Documents

| ID | Title | Version / date | Where from | Used for |
|---|---|---|---|---|
| D1 | volca bass owner's manual | 2013 | korg.com support | sync jacks, global parameters, sequencer, MIDI channel |
| D2 | volca bass MIDI implementation chart | v1.01, 2013 | korg.com support | the documented receive set; the "nothing transmitted / no SysEx" rows |
| D3 | volca bass MIDI implementation (text) | rev 0.01, 2013 | korg.com support | CC numbers, SPP scope, the "no MIDI Out" statement |
| D4 | volca bass service manual | 2013 | hardware-project archive (community-hosted) | the main part number, 10 MHz crystal, the SYNC comparator, the hidden MIDI OUT footprint, the test-mode entry and inspection list |

## Firmware builds read

| ID | File | Size | SHA-256 | Where from |
|---|---|---|---|---|
| FW1 | `volcabass_sys_0102.wav` (System Updater 1.02, 2019-09-10) | 16,001,884 bytes | `a2bea4d82ec7d65d585e9fcc8d9f3df4445f9a3b68cad91a718b8462ef35610f` | Korg's maker-issued System Updater (`volcabass_updater_0102.zip`, korg.com support → volca bass software) |

The WAV is a maker-issued update file. The decoded flash image is **never** stored in this repo; the hash above
is of the WAV so you can check your own download. Decoding is: demodulate the BFSK audio to bits, strip the
packet framing, concatenate the data packets (see [boot-and-firmware.md](boot-and-firmware.md)).

## Tools

- A standard disassembler for ARM Cortex-M (Thumb-2); a current Ghidra's built-in ARM module handles the raw image
  at base `0x0` with no extension.
- A short Python demodulator (zero-crossing cycle timing → bits → packet framing with checksum validation) to turn
  the WAV into the flash image.

## Prior art

| ID | Project / write-up | Covers | Link |
|---|---|---|---|
| P1 | nitro2k01, "Korg monotribe firmware analysis" | the monotribe's audio-firmware packet format and checksum — the same lineage as the volca's | https://blog.gg8.se/wordpress/2011/12/04/korg-monotribe-firmware-20-analysis/ |
| P2 | Ludo6431, monotribe decoder (gist) | a Python decoder: the two tones, the LSB-first framing, the packet checksum | https://gist.github.com/Ludo6431/1431500 |
| P3 | `sowbug/TribeDuino` | a real-time Arduino decoder for the monotribe audio-firmware stream | https://github.com/sowbug/TribeDuino |
| P4 | `MicheleDataBeat/volcastudio-xl` | an editor for the **volca sample** that reads/writes its patterns over the same Korg SysEx grammar (`42 30 00 01 2D`, request `10`/`1C`, dump `40`/`4C`, 7-bit packed) — confirms the command structure, a different model id and payload | https://github.com/MicheleDataBeat/volcastudio-xl |

The monotribe work (P1–P3) is the audio-format lineage; the volca sample editor (P4) independently confirms the
Korg SysEx request/dump grammar. **No public decode of the volca bass firmware audio, its MIDI transmit/SysEx
surface, or its pattern format was found** — those are our own findings from the image.
