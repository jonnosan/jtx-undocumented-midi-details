# DEVICE: hardware

## I/O

Every physical connection: ID, port (panel label), dir, connector, signal, notes. Analogue audio says mono
unbalanced, mono balanced or stereo (two channels on one jack); other ports say what they carry. "not stated"
where the sources don't say. Every DC power input gives its polarity: centre positive, centre negative or
"polarity not stated". Every USB device port says whether it can power the whole unit. Put the table's source above
it: `All rows: documented (owner's manual), unless a row says otherwise.`, and tag any row with another basis in the row.

## Block diagrams

Every device has this section, with at least one Mermaid diagram (check.py refuses a page without). A device that only
moves MIDI or control shows its data paths, and says that solid arrows carry data. [drum-station](../drum-station/hardware.md#block-diagrams) (digital) and
[bass-station](../bass-station/hardware.md#block-diagrams) (analogue) are the examples for sound. Mermaid `flowchart LR`, with their four
colours (`classDef` lines copied as they are) and their key above the first diagram, itself a small diagram of coloured boxes (it may run top to bottom):
blue digital, amber analogue, green converter, grey socket. Solid arrows carry sound, dotted ones control. At most about 12 boxes in a diagram, a few words in each.

### Physical: chips and sockets

One line on what is analogue and what is digital, then every chip or circuit between the sockets.

### Logical: inside the CHIP, stock firmware

One for each digital chip that makes, shapes or controls sound: oscillator, envelopes, filter, LFO, amplifier, drive, effects, as
the stock program has them. A chip whose program is unknown gets one box that says so.

### Logical: modified firmware

The same with each published custom firmware or uploaded voice. "None known." if there is none.

### Block by block

ID, block, how it works, made in (analogue, digital and which chip, converter), tag. Say "none" for a usual block it lacks.

## Specifications

ID, item, value, tag: CPU and clock, program memory, RAM, sound engine, I/O.

## Chips

ID, part, role, address, tag.

## Memory map

ID, address range, contents, tag. Say how the addresses were found (schematic, code).

## Sources

Schematics, service manuals and parts lists used here (details in [sources.md](sources.md)).
