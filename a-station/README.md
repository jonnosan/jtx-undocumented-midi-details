# Novation A-Station

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Novation (2001) |
| I2 | Model(s) covered | the A-Station rack synth. The firmware also accepts a second product ID, very probably the K-Station's (the keyboard version), so some of this may apply there [code; inferred] |
| I3 | Firmware studied | **OS 2.1.02** (2005, the last), decoded from Novation's own update file. All firmware addresses are for that build |
| I4 | Units examined | one A-Station, updated from OS 1.0.06 to 2.1.02 on 5 Dec 2026; its documented SysEx, CCs and NRPNs used over MIDI since. **The undocumented findings below are from the code and untried** |
| I5 | Findings as of | 15 Dec 2026 (boot and update path: evening) |

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | complete from the user guide and the OS 2.1.02 notes, with several measured corrections | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | the receive side read from the code: every CC and NRPN through one map, the SysEx types, the transport; a hidden factory-OS send; live versus stored globals. What the panel **transmits** is not traced | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | CPU confirmed from the code (H8/300H); chips reported from photos; image layout, the running memory map (flash, RAM, banks) and the MIDI input path mapped | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | the boot, the power-on keys, the loader (inside the OS image) and the update file, with its checksums, read from the code | [boot-and-firmware.md](boot-and-firmware.md) |

## Main findings

1. **NRPN 104–107 edit one bit-field of a packed parameter** without resending the others: the value carries the
   field number and its new setting [code].
2. **CC 90 sets Distortion Level**, which the manual says has no CC; CC 113 and NRPN 24–26 reach program bytes the
   manual calls reserved [code].
3. **CC 121 (Reset All Controllers) does nothing**, though the manual lists it as received [code].
4. **Start is the only transport message used**: Stop, Continue, Song Position and Song Select are ignored [code].
5. **Dump requests need the bank and program bytes**, even for the globals, or there is no reply; and a program
   is stored only with control byte 1 [measured 5–6 Dec 2026].
6. **OS 1.0.06 ignores every dump request**; OS 2.1.02 answers them [measured 5 Dec 2026].
7. **The OS runs from RAM**: flash holds the **factory OS**, which nothing in the OS can overwrite, and the
   updated OS; the boot copies the newest valid one to RAM, checking a 32-bit word sum [code].
8. **Hold DEMO at power-on** (then MODE SELECT with it, release, MODE SELECT): an undocumented **factory-OS restore**
   [code].
9. **MIDI Tx channel mode, buttons 4 and 6 held**: the unit **sends its factory OS out of MIDI OUT** as an update
   file [code].
10. **The globals dump sends the stored globals, not the live ones**, and globals are stored only on leaving the
    mode: an NRPN to a global takes effect but doesn't show in a dump until then [code].
11. The OS update file is fully decoded: every block carries its word sum, and the end message the whole image's
    [code: checked against the file].

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).
