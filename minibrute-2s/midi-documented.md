# Arturia MiniBrute 2S: documented MIDI implementation

## Sources

The MiniBrute 2S user manual (v1.0) and the MIDI Control Center (MCC) manual. **Neither prints a MIDI
implementation chart or a SysEx specification** — the MIDI behaviour is described only in prose, and the editable
settings are presented as MCC controls, not as wire messages. Details in [sources.md](sources.md).

## Conventions

- Arturia's MIDI manufacturer ID is **`00 20 6B`** (three bytes). (documented)
- The modern Arturia editor protocol ("MCC v2") frames every message as
  `F0 00 20 6B <dev> 42 <cmd> <pr> <p> <c> [value…] F7`, where `<dev>` is the unit's device ID (or `7F` for
  all-call) and `42` is a fixed sub-ID. The byte-level frame is not documented by Arturia; it is read from the
  firmware and set out in [midi-undocumented.md](midi-undocumented.md). (code)

## Messages

| ID | Message | Function | Source | Tag |
|---|---|---|---|---|
| M1 | Note On / Off | The pads and the step sequencer send notes; the device plays received notes | manual | documented |
| M2 | Clock + Start/Stop | Follows external MIDI clock; clock source is INT / USB / MIDI / CLK, selectable, with analog sync alongside (24 ppq over MIDI) | manual | documented |
| M3 | Mod-Wheel strip | Sends CC #1 by default, reassignable | manual | documented |
| M4 | Transport | Can send CC or MMC (configurable) | manual | documented |
| M5 | Panel knobs | Send **no** CC | manual | documented |
| M6 | Settings | The MCC-editable settings (channels, sync type, pad curve, scales, CV options, transport, …) are carried as SysEx and stored by MCC as opaque dumps (`.MiniBrute2` full / `.MiniBrute2_ds` settings only) | manual + code | documented |

## Where the unit differs from the documents

- The maker documents **no** SysEx and **no** implementation chart, yet the firmware has a full SysEx control
  protocol and an Identity Reply (see [midi-undocumented.md](midi-undocumented.md)). (code)
- **Transport reception** (which of Start / Stop / Continue the 2S acts on and sends) is described only loosely in
  the prose and is **not verified** here — there is no chart to restate and nothing was sent to a unit.
