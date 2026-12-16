# DEVICE: file and filesystem formats

What user data the device stores and how. The firmware image format is in
[boot-and-firmware.md](boot-and-firmware.md); how a dump travels over MIDI or USB is in the midi-* files. This
file is the data once it is off the wire or off the disk.

## Storage

The medium or media that hold user data (an internal flash filesystem, battery-backed RAM, a memory card, mask
ROM with nothing writable, …) and how each is reached. A table is good. If the device exposes no stored user-data
format — nothing on removable media and nothing decoded on-chip — say so and why; that is the whole doc.

## Formats

A filesystem's block or allocation structure first if there is one, then one sub-section per stored item type,
each a field table carrying provenance tags. Where a stored record is only ever seen as a MIDI dump payload,
summarise it here and link the full byte table in the midi-* file rather than copying it. "Not decoded" is a
valid answer.
