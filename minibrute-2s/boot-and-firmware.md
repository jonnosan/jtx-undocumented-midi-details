# Arturia MiniBrute 2S: boot and firmware

## Firmware images

Arturia distribute **one update file for both the MiniBrute 2 and the MiniBrute 2S**. The file is
`minibrute2_Firmware_Update_<version>.led`; the latest is `1.0.18.73` (Feb 2018), and `1.0.12.37` is an earlier
build. Sizes and SHA-256s are in [sources.md](sources.md).

The `.led` is **plain ASCII hex** (two characters per byte, no line breaks): an **18-byte header** followed by
the raw flash image. The image is a textbook Cortex-M3 layout at base `0x08000000` (vector table first), ~143 KB
of content, the rest `0xFF` fill up to a short trailer; flash end `0x080230D6`. (code / image)

The 18-byte header is **byte-identical in both builds** — a constant descriptor
(`08 1c 68 74 | da 44 09 00 | 40 00 00 00 | 0a 00 00 00 | 08 00`), not a version or checksum field. (image)

## Boot sequence

Reset vector `0x0800DD2D`; the reset handler is recovered only as a stub in a static read, so a power-on
key/pad combination (if any) could not be confirmed from the code. There is no character display; any service
mode would be LED-only, and none was located. A `Rst CalbV` ("Reset / Calibrate") string is present in both
builds but is **unreferenced** by any code pointer or parameter descriptor — vestigial text, not a reachable
mode. (code / inferred)

## Firmware update

The update is installed through Arturia's MIDI Control Center over USB. The application contains flash
self-program code (FLASH unlock KEY1 `0x45670123` at `0x080021BC`), but:

- **no flash / erase / bootloader command exists in the SysEx (`42`) dispatch**, and the `.led` does not arrive
  as a `42`-family message — so the control protocol cannot start a write; (code)
- the app enumerates under Arturia's USB VID `0x1C75` (not an ST DFU device), and no jump to the STM32 system
  bootloader (`0x1FFF0000`) was found in the image — so **how the `.led` reaches flash is not established** from
  the application alone (a resident Arturia bootloader below/around the app, or an MCC USB flashing path, would
  be outside this image). (code / inferred)

**Custom firmware** would therefore need a valid Cortex-M3 image at `0x08000000`, the 18-byte container header,
and the trailer re-computed (two 16-bit trailer fields differ between the two builds — a candidate image checksum,
not solved here). No read-protection write and no image signature beyond that candidate checksum were found. The
write/loader path being unestablished, this is a feasibility note only, not a method.

**Version between builds:** `1.0.12.37` → `1.0.18.73` differs across the whole image (an independent recompile),
so the firmware version is not recoverable as an isolated flash constant off line; there is no ASCII version or
build-date string. The only human-readable change is one token added to the value-label table (see
[file-formats.md](file-formats.md)). (image)

## Open questions

- Any power-on pad/button combination (the reset path is a stub in the static read).
- How the `.led` reaches flash (resident bootloader vs MCC-over-USB), and the trailer checksum.
