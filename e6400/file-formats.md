# E6400: file and filesystem formats

Where the E6400 keeps user data and what is known of its layout, read from EOS 4.62. The OS-update floppy image
format is in [boot-and-firmware.md](boot-and-firmware.md); the remote-disk and preset-dump commands that move data
over MIDI or SCSI are in [midi-undocumented.md](midi-undocumented.md). Below is the storage itself.

## Storage

| ID | Medium | Holds | Reached by | Tag |
|---|---|---|---|---|
| M1 | 2 MB flash SIMM | the boot block (0x000000), the OS/EOS (0x010000), and **Resident Flash** (0x140000–0x1FFFFF): user presets and sequences | EOS (Master → Bank → Flash); the floppy update writes the OS region only | code |
| M2 | SCSI drives and the floppy | **EOS banks**, arranged drive → folder → bank → presets / samples / sequences | the panel and the remote-disk commands (midi-undocumented.md, L1–L14) | code |

## Formats

| ID | Item | What is known | Tag |
|---|---|---|---|
| C1 | the **OS-update floppy image** | magic `0x12345678`, a header (build name, length, checksum) and the uncompressed 68020 image; the soft key **CpySys** writes the installed OS back to a floppy in this same format. Full layout in [boot-and-firmware.md](boot-and-firmware.md) (M1–M5) | code |
| C2 | the **on-disk EOS bank** (preset / sample / sequence) | **not decoded from this firmware.** Only the disk *hierarchy* is visible, through the remote-disk listing: drives → folders → banks → items, each item carrying a type letter (D/F/B/P/S), a three-digit number and a 16-character name ([midi-undocumented.md](midi-undocumented.md), L14) | code |
| C3 | **Resident Flash** user presets and sequences | stored at 0x140000–0x1FFFFF and left untouched by OS updates; their in-flash record layout is not decoded | code |

The byte-level EOS bank format (the `.E4B`/EOS file format other tools read) has not been worked out from the
firmware here; it is an open area.
