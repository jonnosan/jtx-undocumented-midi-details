# Bass Station II: boot and firmware update

Read from the firmware images; nothing tried on a unit. The **application** is here; a separate **bootloader**
(not contained in the application image, so not read) receives updates and holds the service/calibration menu.

## Firmware images

| ID | Item | Detail | Tag |
|---|---|---|---|
| F1 | Distribution | Firmware is **not published as a standalone file**. A pre-AFX build is bundled inside Novation's legacy "Librarian & Firmware Updater" desktop app; the AFX builds are served by Novation Components, which downloads the image and streams it to the synth over MIDI SysEx | reported |
| F2 | Builds read | pre-AFX (reports **v1.605**), **v4.14 (673)**, **v4.14.19 (675)**, **v4.15 (696)**. 4.14 and 4.14.19 are near-identical (first difference a few bytes into the vector area, same reset vector); 4.15 is a recompile. Sizes and SHA-256 in [sources.md](sources.md) | measured; reported |
| F3 | Container | the distribution file is a **stream of SysEx messages**, `F0 00 20 29 00 <type> … F7`, addressed to **bootloader** function ids (not the running OS's `0x33`): `0x71` start (carries a per-build version field), `0x72` data, `0x73` final data, `0x76` end (ASCII `"Firmware"` + a 32-bit checksum/signature, nibble-packed) | code (from the files) |
| F4 | Packing | each `0x72`/`0x73` message carries **32 image bytes** packed as a continuous **MSB-first 7-bit bitstream** (37 payload bytes = 259 bits; unpacked per message). The decode is validated by the ARM Cortex-M vector table it produces — a default handler address repeated across ~100 aligned slots | code |
| F5 | Image format | a flat ARM Cortex-M image based at `0x08000000` with a header at offset `0x110` (version word, ASCII `"Main"`) and the live vector table at `0x118` ([hardware.md](hardware.md)) | code |

## Boot sequence

| ID | Step | Detail | Tag |
|---|---|---|---|
| B1 | Loader first | A bootloader (outside the application image) runs at reset, checks a battery-backed flag, and either stays in loader mode to receive an update stream or launches the application | inferred (from the flag + the reset handler); code |
| B2 | Launch app | the application's vector table is at image `0x118` (SP `0x2000C000`, the reset entry just after) | code |
| B3 | Power-on service menu | Holding **Save + Patch-Value-Left + Patch-Value-Right at power-on** shows `btl` (bootloader); pressing the right arrow three times reaches `cAL`, a pitch/mod-wheel calibration routine | reported (maker support article) |
| B4 | Service menu not in the app | The application image contains no `btl`/`cAL`/test strings, no reset-time key scan and no wheel-calibration flash writes — so B3 lives in the bootloader | code |
| B5 | Demo | a power-on demo tune exists in the application (a state machine that sets parameters and plays notes) | code |

## Firmware update

| ID | Topic | Detail | Tag |
|---|---|---|---|
| U1 | Entry | The **only** path into update mode in the application is a single SysEx, **`F0 00 20 29 00 71 00 33 F7`** (message class `0x71`, gated on length ≥ 9, byte[6] = 0, byte[7] = `0x33`). It sets bit 0 of the battery-backed register BKP_DR1 (after unlocking it via PWR_CR), runs a short transmit-drain delay, then performs an ARM `SYSRESETREQ` (`0x05FA0004` → SCB AIRCR) and spins | code |
| U2 | Then | the reboot hands control to the bootloader, which reads the flag, stays in loader mode and consumes the `0x72`/`0x73`/`0x76` stream (F3). There is no power-on key combo for this in the application | code; inferred |
| U3 | Stream | the update is sent as the SysEx container in F3; the end message carries a 32-bit checksum/signature over the transfer (not identified) | code |
| U4 | Clearing the flag | the application sets the flag but no caller clears it, implying the bootloader clears it after a successful update (so a failed update does not trap the unit) | inferred |

## Custom firmware feasibility

The application image is understood to the point of judging feasibility, and no further (checksums are not solved).
The image format, load base and vector layout are known; the update **checksum/signature in the end message is not
identified** and was not pursued. The bootloader itself was not dumped, so the loader's acceptance checks are
unknown. Building and flashing a modified image is therefore **not established** — it would need the bootloader's
image and its verification logic.

## Open questions

| ID | Question |
|---|---|
| Q1 | The bootloader image: the `btl`/`cAL` menu, the wheel-calibration flash layout, and the end-message checksum — needs a chip or boot dump |
| Q2 | Whether sending the `71` SysEx actually reboots a unit into the loader (recovery is the loader itself) |
| Q3 | The meaning of the `0x73` final-data vs `0x72` data distinction to the loader (a commit/verify marker?) |
