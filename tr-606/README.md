# Roland TR-606 Drumatix

The TR-606 (1981) has no MIDI. It is here as the smaller sibling of the TR-808, built on the same NEC µCOM-43
microcontroller, read so the two programs can be compared. Its only external control surface is the 5-pin DIN SYNC
socket, two trigger outputs and a pedal start, and that is where its one undocumented "port" is: a hidden factory
loader that fills the pattern memory through the status lines, the same mechanism as the TR-808.

This is the original Roland TR-606, **not** the modern Cyclone Analogic TT-606 clone, which is a separate device
with its own firmware and its own write-up at [../tt606/](../tt606/).

| ID | Item | Value |
|---|---|---|
| I1 | Maker | Roland (1981) |
| I2 | Model(s) covered | the stock TR-606 Drumatix (CPU NEC **µPD650C-128**). uPD650C-socket replacement firmwares are listed for comparison only |
| I3 | Firmware studied | the **µPD650C-128** mask program (2,048-byte image; the part is rated 2,000 bytes). Addresses in this folder are byte addresses in that image (`$000`–`$7FF`); `sub_xxx` is the routine at `$xxx`, `$nn` a cell of the CPU's internal 4-bit RAM. Roland's TR-808 program (µPD650C-085) was read alongside for comparison ([../tr-808/](../tr-808/)) |
| I4 | Units examined | **none**: no unit is owned and nothing was sent to or measured on any device. The image was run on a µCOM-43 board model to confirm the loader's control flow (see below) |
| I5 | Findings as of | 17 Dec 2026 |

No unit is owned and nothing was sent to or measured on any device. The **TR-606 Service Notes** (Roland,
January 1982) document the µPD650C port map, the STATUS / SYNC inputs and the INSTRUMENT-DATA (voice-slot) layout,
so those are now **documented**, not inferred. The firmware behaviour is read from the ROM image; MAME's TR-606
driver is a port-less skeleton (`MACHINE_NOT_WORKING | NO_SOUND`, no INPUT_PORTS, no I/O map), confirming only
CPU/instruction execution. Running the image on a µCOM-43 board model additionally confirmed the hidden factory
loader's control flow (PB0 held high at reset enters the loader; a normal boot reaches the main loop). The
remaining switch-position→function detail — which selector code is which user mode — is still **inferred**; every
fact here is tagged **documented**, **code**, **inferred** or **reported**.

## Status

| ID | Part | Status | File |
|---|---|---|---|
| S1 | Documented MIDI | **none: the TR-606 has no MIDI.** The DIN SYNC socket, trigger outputs and pedal start restated instead, with where the program differs from the documents | [midi-documented.md](midi-documented.md) |
| S2 | Undocumented MIDI | no MIDI surface. Undocumented: a **factory RAM loader on the sync/status lines**, an unreached chip-test-like tail, **triggers quantised to the ~1.8 ms interrupt**, the mode decode, and the battery-RAM data model the manual never states | [midi-undocumented.md](midi-undocumented.md) |
| S3 | Hardware and memory map | the port map **documented** by the TR-606 Service Notes (the CPU has no address bus), the interrupt, the internal RAM, the two external SRAMs | [hardware.md](hardware.md) |
| S4 | Boot and firmware update | complete from the image: reset sequence, the loader's entry, no power-on keys, no update path (mask ROM) | [boot-and-firmware.md](boot-and-firmware.md) |
| S5 | File and filesystem formats | the battery-RAM model as the code drives it (patterns, the per-pattern parameter block, tracks); the slot→voice map now **documented** by the service notes | [file-formats.md](file-formats.md) |

## Main findings

1. **No MIDI, no CV/gate, no cassette interface.** The program reads a handful of external lines — a tempo clock,
   START/STOP, and one more line — from the DIN SYNC socket; its only outputs are the LEDs, the voice triggers and
   a common analog trigger. There is no serial routine, no tape save/load routine and no CPU-generated DIN-sync-out
   routine in the ROM. (documented; code)
2. **A hidden factory RAM loader, the same mechanism as the TR-808.** At reset, if port line PB0 is held high (by a
   fixture; no panel key can do it with the status gate open), the CPU never enables its interrupt and instead
   writes the pattern RAM one nibble per PB0 strobe from the status lines, then rejoins normal flow at `$133` (the
   808 halts in a one-instruction loop instead). Write-only: nothing is read back. (code; that Roland loaded the
   factory patterns this way is inferred by direct analogy to the 808)
3. **An unreached 49-byte tail** at `$7CF`–`$7FF`, byte-identical to the TR-808 image (and all but the first byte
   of the TB-303's), that reads like a chip test; nothing jumps to it. (code; purpose inferred)
4. **Triggers are quantised to the ~1.8 ms interrupt.** The step engine requests a hit (`SFB 2`) and busy-waits
   until the next interrupt emits the common-trigger pulse (port I bit 2), so every drum hit lands on the scan
   grid — unlike the 808, which pulses its common trigger from the main loop. A real 606/808 difference. (code)
5. **No user-reachable test/service/calibration mode, no power-on key combination, no remote-panel path.** Before
   the main loop the program reads only PB0. (code)
6. **The port map is documented by the TR-606 Service Notes.** The service notes' µPD650C functional description
   and the main-board schematic give the port→pin assignments, and they match how the ROM drives each port; only
   the switch-position→function detail (which selector code is which user mode) is still inferred. (documented; code)
7. **The battery-RAM data model**: one step is 2 nibbles (7 voices plus a shared accent) across two µPD444C SRAMs,
   2,048 nibbles in all. The slot→voice identity is now **documented** by the service notes' INSTRUMENT-DATA
   labelling: port D bits 0–3 = CH, OH, CY, HT and port F bits 0–3 = LT, SD, BD, AC (accent). (documented; code; the
   address decomposition inferred)

## Standing goals

| ID | Goal | TR-606 |
|---|---|---|
| G1 | Factory / test / service modes | **present, not user-reachable**: the factory RAM loader (a fixture on PB0 at reset). **Absent** as a panel or power-on test mode; the unreached tail is NEC's, not reachable (code; inferred) |
| G2 | Remote panel: read the screen | **absent**: no MIDI/serial, no screen, and nothing sends LED or memory state out (code) |
| G3 | Remote panel: inject a key | **absent**: the only externally drivable inputs are the sync/status lines and the write-only loader (a fixture on PB0) (code) |
| G4 | Anything else undocumented | yes: triggers quantised to the ~1.8 ms interrupt; port-A bit 1 is the TAP input and bit 2 carries no signal (the 606 has no RESET line, unlike the 808); no tape or CPU DIN-sync-out routine in the ROM. See [midi-undocumented.md](midi-undocumented.md) (documented; code) |

## Sources

[sources.md](sources.md). Provenance tags are explained in the [top-level README](../README.md#provenance).

## Compared with the TR-808 and the TB-303

The TR-606, TR-808 and TB-303 all run NEC µPD650C mask code (`-128`, `-085` and `-133`): a 2 KB program inside a
4-bit µCOM-43 CPU with no address bus, the RAM hung off the ports, a slot-dispatched panel/sync interrupt, the same
RAM strobe conventions, the same PB0 factory loader and the same unreached tail. The sibling analysis is
[../tr-808/](../tr-808/); the row-by-row firmware lineage across the three is
[../compare-upd650c-tr808-tr606-tb303.md](../compare-upd650c-tr808-tr606-tb303.md). The modern reinterpretation of
this instrument, the Cyclone Analogic TT-606, is at [../tt606/](../tt606/).

Where the 606 differs from the 808: it has 7 analogue voices instead of 16 sounds, no hand-clap/cowbell trigger
set, and it **raises its common trigger inside the interrupt** rather than from the main loop, tying every hit to
the ~1.8 ms grid.
