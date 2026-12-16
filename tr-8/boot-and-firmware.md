# Roland TR-8: boot and firmware

## Firmware images

Roland distributes the system program as a single file, `TR8_UPD.BIN`, inside a zip (`tr8_sys_vNNN.zip`). The file
is a **raw 4 MiB flash image** (file offset = flash offset) followed by a 16-byte trailer. It carries four modules;
there is **no encryption and no signature** [code].

| ID | Flash offset | Module | Tag |
|---|---|---|---|
| F1 | `0x8000` | updater | code |
| F2 | `0x30000` | main application (runs at `0x60000000`) | code |
| F3 | `0x280000` | second-processor firmware (audio DSP; `BSSESC2`) | code |
| F4 | trailer (last 16 bytes) | `{0x30, 0x3DF, 0x1000, 0x400000}` = first block, last block, block size, image size | code |

Each module has a 0x40-byte header (name, load address, compressed size, a **32-bit byte-sum** of the compressed
payload, destination, decompressed size). The payload is **Okumura LZSS** (4096-byte ring, initial position
`0xFEE`). The byte-sums verify, and the LZSS round-trips, for all three compressed modules in v1.61 [code]. A
bootloader occupies the start of the flash below the updater.

## Boot sequence

- The bootloader selects which module to run: normally the application; if a specific power-on input is set it runs
  the **updater** instead. Roland's update procedure has you hold **step button [1]** at power-on, which is that
  input [reported].
- For a normal boot it first sends the second-processor module to the audio DSP over an internal link, then
  decompresses the application to `0x60000000` and jumps to it [reported; code].
- The bootloader checks **no checksum and no signature** before running the application [code].

### Factory / test mode

The v1.61 image contains a factory **test mode** that no maker document or other project describes: the
debug-build source names `hmi\parameter\hmi_prm_testmode.cpp`, `driver\dev_test.cpp` and
`dsp_firm\dsp_efx\dsp_test0.cpp`, and strings `"HMI PrmDB Testmode"`, `"Testmode"` and "Debug Val 1"–"Debug Val 5"
[code]. **How it is entered (a power-on key combination and/or a SysEx), what its menu offers, and whether any item
is destructive are not yet decoded.** Treat it as a service path until proven otherwise.

## Firmware update

- The update is applied over **USB mass storage**: with the TR-8 held in update mode (step [1] at power-on) it
  mounts as a drive; you copy `TR8_UPD.BIN` to it and start the update from the panel [documented].
- The updater writes **only flash blocks `0x30`–`0x3DF`** (the updater and application region), verifying each block
  by read-back and each module by its byte-sum. It **never rewrites the bootloader or the updater** [code].
- Recovery: because the updater is never overwritten, step [1] at power-on always reaches it, so the original file
  can be reflashed if a modified application fails to boot [code; reported]. The one unrecoverable case is a power
  cut during the flash write, which Roland warns against.

## Open questions

| ID | Question |
|---|---|
| Q1 | How the test mode is entered, and what each item does (read-only vs destructive) |
| Q2 | What the second-processor (`BSSESC2`) module is, in detail — covered for the SYSTEM-1/8 ESC DSP by prior art |
