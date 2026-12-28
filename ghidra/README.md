# Ghidra quick start kit

For a device whose firmware we have read, two things let you start your own Ghidra session where ours left off,
with your own copy of the image (we never publish images):

| ID | Part | Where | What it holds |
|---|---|---|---|
| G1 | **Ghidra quick start** | a section of the device's `boot-and-firmware.md`, rows J1 to J6 | how to get from the image to a loaded, correctly mapped program |
| G2 | **Labels file** | `ghidra-labels.csv` in the device folder; where the firmware is more than one image (a boot ROM and a disk OS, say), one file per image, `ghidra-labels-PART.csv`, each for its own Ghidra program | the routines, tables and RAM and I/O addresses we named, one line each |
| G3 | **Import script** | [`import_labels.py`](import_labels.py) here | reads a labels file into the open program: functions made and named, labels set, notes as comments |

## The J rows

| ID | Row | What it says |
|---|---|---|
| J1 | Image | which build, its size and SHA-256 (as in the folder's sources), and how to unpack it to the bytes Ghidra loads |
| J2 | Language | the exact Ghidra language ID and compiler spec, and any processor option to set |
| J3 | Memory blocks | each block to create: file offset or source, load address, length, and overlays or banks |
| J4 | Entry points | reset and interrupt vectors and any other entry, with what each is |
| J5 | Where to start | the few routines and tables that open up the rest: MIDI receive, the SysEx parser and its dispatch table, the display and key scan; the full list is the labels file |
| J6 | Traps | what cost us time: a composite image, a shifted base, overlays linked away from their file position, data in code |

## The labels file

CSV with a header line `address,name,kind,note`:

| ID | Column | Values |
|---|---|---|
| L1 | `address` | hex, with or without `0x`; `space::addr` for an overlay or another address space |
| L2 | `name` | our name for it: letters, digits and underscores |
| L3 | `kind` | `function`, `table`, `data`, `ram` or `io` |
| L4 | `note` | one line, at most 80 characters |

Only addresses and our own names and notes: no bytes from the image and no decompiled text.

## Using it

The script is Python 3 for **PyGhidra**, which comes with Ghidra 11.3 and later; start Ghidra with
`support/pyghidraRun` rather than the usual launcher (a plain launch has no Python 3).

1. Load your image as J1 to J3 say, and let Ghidra analyse it. Create every J3 memory block (RAM, external memory,
   I/O) before importing: a label in a space or range with no block has nothing to attach to and is skipped.
2. Script Manager → add this folder (or the downloaded `import_labels.py`) → run it and pick the device's
   labels file for that image.
3. Start from the J5 routines.

Without the GUI: `support/pyghidraRun -H PROJECT_DIR PROJECT -import IMAGE -processor LANGUAGE -scriptPath DIR -postScript import_labels.py LABELS.csv`
(the language from J2). The first run of `pyghidraRun` asks, twice, to install PyGhidra into a Python environment for
Ghidra: answer it once by hand before any scripted run.
With the Jython extension installed instead, change the script's `@runtime` line to `Jython`.
