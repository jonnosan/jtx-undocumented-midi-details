# Arturia MiniBrute 2S: file and filesystem formats

## Storage

The MiniBrute 2S has no removable media and exposes no decoded on-chip user-data format. Presets and global
settings live in the microcontroller's own non-volatile storage and travel only as **opaque SysEx dumps** — the
MIDI Control Center saves them as `.MiniBrute2` (full) or `.MiniBrute2_ds` (settings only), and the byte layout
inside those dumps was not decoded here. There is nothing else to document as a stored format.

How the settings move over the wire — the control-id model, the preset recall/store commands, and the five
undocumented parameter slots — is in [midi-undocumented.md](midi-undocumented.md). The firmware image format is
in [boot-and-firmware.md](boot-and-firmware.md).

## Formats

There is no decoded stored-data format: no removable media, and the on-chip preset/settings store is only ever
seen as the opaque MCC SysEx dump described above. One rodata table is worth noting, not as user data but because
it names values the editor shows.

### Value-label table (a rodata curiosity, not user data)

One fixed-width-4 label table in the image (`0x0801F7EC`) names the on-screen/MCC values: `Hold`; the quantise
grid (`Qnt8 … 1/32`); the arpeggiator modes (`Up Down Inc Exc Rand Ordr UpX2 DnX2`); the sync-clock types
(`Gate 1PPS Korg 24PQ 48PQ`); the bank labels (`BnkA`–`BnkD`); and a trailing enum
`None Chro Funk Boya Coun Blue Motu Gold`. The trailing enum has **zero code references** — the device uses only
its numeric index, so these are labels for an external consumer (the editor), not a device parameter. It is
**not** the pad-scale list (the manual's scales do not match these abbreviations); the most likely reading is a
set of factory-sequence names. The single token `Gold` was **added** in `1.0.18.73` (`1.0.12.37` ends at `Motu`),
consistent with new factory content in the point release. (code / inferred)
