# Korg opsix: boot and firmware

From Korg's OS 3.1.2 update file and the code in it. **Nothing here has been tried on a unit**, including the key
combinations.

## Firmware images

| ID | Item | Value | Tag |
|---|---|---|---|
| F1 | Distribution | Korg's System Updater fetches a product list, `https://systemupdater.korg.app/ProductVersionInfo.xml`, naming each product's current OS, its CPU module (`cm3` / `cm4`) and the zip's URL. The files are plain public downloads | code (the updater); the list fetched |
| F2 | Update file | a zip of `install.info` (version, a time estimate, an **md5 per file**), `.versioninfo.xml` (product, version, architecture) and `rootfs.tgz` | code |
| F3 | `rootfs.tgz` | an **overlay** unpacked over the installed system, not a whole root file system: the synth program, its data and waveforms, the three panel MCU images with their own md5 list, the USB gadget scripts, kernel modules, `e2fsck` | code |
| F4 | Panel MCU images | Cortex-M images at `0x08000000` (key scanner 18,776 bytes, panel 0 62,280, panel 1 19,568). Panel 0 checks for the ASCII marker `KORG` at its first and last words and halts if either is missing | code |
| F5 | Sound files (`.op6All`, `.op6lib`, `.op6favs`) | ASCII `Korg`, a little-endian u32 header length, a protobuf header naming the extension, a u32 body length equal to the rest of the file, then a protobuf body | code (the length checks in all three files read) |
| F6 | Factory sounds | the factory file is a `SoundListBundle`: product code `x18101`, a sound list, and 500 items of `ObjectInfo` (name, category, author, dates, product version) plus a full `Performance` (every parameter). It decodes with the rebuilt schema, apart from one 2-byte field per program in the arpeggiator settings | code (decoded) |

## Boot sequence

| ID | Step | Tag |
|---|---|---|
| B1 | Linux starts; a start-up script checks and mounts `mmcblk0p3` at `/Korg` and binds `/Korg/Updater` to `/Updater` | code |
| B2 | The USB gadget is built: MIDI and NCM functions, port names from the hostname | code |
| B3 | `Operator6` queries the MCUs: each reports status and version, and **panel 0 reports a start-up mode**. If a version check fails, or `/usr/Korg/firmware/UpdateMCUs` exists, or `--flash-firmware` is given, the MCUs are reflashed from the images in the OS | code (`0x004e8b40`) |
| B4 | The mode decides the start: 0 normal; 1 and 3 factory test with a test-data buffer; 2 and 5 factory test; 4 another special page; 6 USB Boot Mode (if the program is running in mode 6, it restarts panel 0 and starts normally) | code |

### Power-on key combinations

Panel 0 scans its key matrix once at power-on and compares the keys held with fixed sets, in this order. A key is
named by its matrix position, `(row << 4) | column` (rows 0–7, five return lines, active low). **Which front-panel
key each position is has not been worked out**, so these can't yet be given as button names.

| ID | Keys held (matrix positions) | Mode | Result | Tag |
|---|---|---|---|---|
| K1 | `33` + `40` + `31` | 6 | **USB Boot Mode**: panel 0 first drives a GPIO line high (port F pin 5, by the clock-enable bit it sets), very likely the CM3's USB-boot select | code; the pin's purpose inferred |
| K2 | `33` + `40` + `41` | 1 | factory test | code |
| K3 | `33` + `40` + `42` | 2 | factory test; the only mode that accepts the `03 11` / `07` test SysEx | code |
| K4 | `33` + `40` + `43` | 3 | factory test | code |
| K5 | `00` + `03` | 5 | factory test | code |
| K6 | `24` + `23` | 4 | a special page (not identified) | code |
| K7 | `24` alone | 0 | normal start, with a flag set in panel 0 (meaning not read) | code |

The factory test's pages, from the program's class names and texts: entry, all LEDs, knobs, switches and LEDs,
wheels, rotary encoder, calibration (pitch wheel, mod wheel, aftertouch), panel communication, a MIDI loop-back
test, validation, end [code]. A separate **Diagnostics** page under UTILITY offers build info, a test signal
generator, controller values, all LEDs on, CPU load and temperature, voice count and voice stealing; how it is
reached has not been read [code].

## Firmware update

| ID | Item | Value | Tag |
|---|---|---|---|
| U1 | Normal path | Korg System Updater over the USB network (TCP 50000/50001, Bonjour); the API has `FileSystemService.StartSystemUpdate(updater_path)`, and the update is staged in `/Updater` (transfer by `WriteFile` inferred) | documented; code |
| U2 | Checks | md5 per file in `install.info`; **no signature** | code |
| U3 | Recovery | **USB Boot Mode** (K1): the CM3's own USB boot, through Korg's USB Boot Utility; the unit appears as a USB storage device holding part of its eMMC | documented; code |
| U4 | MCUs | reflashed by the synth program from the images in the OS (B3) | code |

## Open questions

| ID | Question |
|---|---|
| Q1 | Which front-panel keys the matrix positions in K1–K7 are |
| Q2 | What mode 4's page and K7's flag are, and how the Diagnostics page is entered |
| Q3 | The base system (kernel, device tree, whether an SSH server runs): not in the OS update, only in the USB Boot Utility's image |
| Q4 | The Pi ↔ panel protocol, and which controller is on which UART or SPI bus |
| Q5 | The body types of `.op6lib` and `.op6favs`, and the arpeggiator's unknown field |
