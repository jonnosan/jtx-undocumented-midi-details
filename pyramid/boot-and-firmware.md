# Squarp Pyramid: boot and firmware

## Firmware images

Squarp publishes every PyraOS as one file, `PyraOs.bin`, on its
[firmware page](https://squarp.net/legacy/pyramid/firmware/). [documented]

| ID | Point | Tag |
|---|---|---|
| F1 | The 4.03 file is the bare program for flash address `0x08010000`: neither packed nor encrypted, with the processor's vector table first | code |
| F2 | It has no header, and no checksum or signature was found in it | code |
| F3 | It doesn't hold the boot loader | inferred, from its start address |
| F4 | It is a debug build: checks that fail name their source file, so the program's structure is easy to follow | code |

## Boot sequence

The boot loader runs first (the update below is its work), then PyraOS. PyraOS checks the panel early on, and a held
control starts one of these instead of the sequencer (`0x0802B5B4`):

| ID | Hold at power-on | What it starts | Tag |
|---|---|---|---|
| B1 | menu encoder | the firmware update, see below | documented |
| B2 | FX | default settings, then a normal start. **Erases the saved settings and the CV calibration at once, without asking**; the track defaults are kept | documented (the defaults); code (`0x080693A4`) |
| B3 | encoder 5 | CV calibration, 1 to 5 V in five steps | documented; code (`0x08060378`) |
| B4 | encoder 1 | **self-test**, from the beginning | code (`0x0805F388`) |
| B5 | encoder 2 | self-test, from the touchpad on | as B4 |
| B6 | encoder 3 | self-test, from the MIDI ports on | as B4 |
| B7 | encoder 4 | self-test, CV, gate and pedal only | as B4 |

SETTINGS > SAVE > RESET SETTINGS runs the same routine as FX at power-on, on one CLICK and with no question, so it erases the
CV calibration as well. [code; emulated]

B4 to B7 are untried.

### The self-test

**Unplug everything else first**: the test puts 5 V on the CV, ENV and gate outputs, and sends Start and Stop. [code]

Each step waits for its action, with no way to skip it or leave except switching off. Nothing in it writes to the SD card or to
the settings. [code]

| ID | Step | What it wants | Starts here with |
|---|---|---|---|
| V1 | pads | press each of the 8 menu pads, then the 27 large ones | encoder 1 |
| V2 | encoders | press all 6, then turn each 16 steps right and 17 left; a step back starts the count again | |
| V3 | touchpad | touch the pad when asked, slide to all four edges, then over the whole surface | encoder 2 |
| V4 | tilt sensor | lean the unit back, then forward; skipped on later hardware | |
| V5 | MIDI | cable MIDI A to MIDI IN, then MIDI B to MIDI IN. It sends Start on A and Stop on B until each comes back | encoder 3 |
| V6 | CV | cable CV OUT, then ENV OUT, to CV IN; it checks 5.0, 2.5 and 0.0 V | encoder 4 |
| V7 | gate | cable GATE OUT to GATE IN | |
| V8 | pedal | plug in a double pedal and press each switch | |

All from code. The test ends on "PYRAMID FULLY OPERATIONAL" and stays there until the unit is switched off.

## Firmware update

| ID | Step | Tag |
|---|---|---|
| P1 | Put `PyraOs.bin`, with that name, on a FAT32 SD card | documented |
| P2 | Switch on while holding the menu encoder and wait a few seconds; the version shows on the start-up screen | documented |
| P3 | PyraOS never opens `PyraOs.bin` itself, so the boot loader must do this. A unit whose PyraOS doesn't start should therefore still take an update | inferred |
| P4 | Whether the boot loader checks the file before writing it | unknown |

## Open questions

| ID | Question |
|---|---|
| Q1 | Do encoders 1 to 4 start the self-test as the code says? |
| Q2 | What does the boot loader check? It isn't in any update file |
