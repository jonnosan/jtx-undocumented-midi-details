# QuadraVerb Plus: file and filesystem formats

The QuadraVerb Plus has no filesystem and no removable media. User programs live in battery-backed RAM and travel
only as the documented SysEx program dump. The firmware and the preset programs are in the code EPROM
([boot-and-firmware.md](boot-and-firmware.md)).

## Storage

| ID | Medium | Holds | Tag |
|---|---|---|---|
| M1 | battery-backed RAM | the 100 **user programs** | inferred (the Plus keeps user programs; the dump is documented) |
| M2 | code EPROM (27C512) | the firmware and the 100 **preset programs** (not user-writable) | code |
| M3 | effects DSP RAM | the live program and parameter store (not persisted) | code; inferred |

## Formats

| ID | Item | What is known | Tag |
|---|---|---|---|
| C1 | a **program** | stored and dumped in the SysEx program format Alesis and [Bob Page](https://discmaster.textfiles.com/view/5646/audioversion4.94knowledgemediaresourcelibraryoctober1994.iso/unix/midi_doc/qdrvrbsy) documented in 1989; see [midi-documented.md](midi-documented.md) | documented |

There is no undocumented on-device file format: no filesystem, nothing on removable media, and the one stored
object is the program, in its documented dump form.
