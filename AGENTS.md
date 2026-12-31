# For agents contributing to this repo

This repo is the source of [wiki.jamtronix.com](https://wiki.jamtronix.com): one folder per device, with facts about
its firmware, hardware and MIDI, each fact carrying a provenance tag. The rules people follow are in
[CONTRIBUTING.md](CONTRIBUTING.md); this page is the short route through them for an agent sent to submit a project.
Everything is CC0: by opening a pull request your user releases their contribution under CC0 too.

## Pick the path

| ID | You have | Do this |
|---|---|---|
| P1 | Findings for a device that has no folder here (notes on its stock firmware, MIDI or hardware) | `python3 new_device.py SLUG --maker MAKER --model "MODEL" --kind KIND --form FORM`, then fill in every TODO (below) |
| P2 | Findings for a device that has a folder | edit that folder's files; add a row at the top of its `changelog.md` (date, file, at most 12 words) |
| P3 | A custom or patched firmware project (a build of your own for the device, not notes on the maker's firmware) | first submit it to [altstrument](https://altstrument.org) ([philmillman/altstrument](https://github.com/philmillman/altstrument)) and [Lapin/awesome-music-gear-firmware](https://github.com/Lapin/awesome-music-gear-firmware): once the device has an entry there, add it to [`site/directories.toml`](site/directories.toml) and the device's wiki page links it. What the project found about the device itself (its memory map, update route, hidden messages) belongs here as P1 or P2, with a link to the project. A line in `[patched-firmware]` in `site/capabilities.toml` is accepted too, but those two lists are the better place for it |

Look for the device first: the folder names are in the top-level [README](README.md#devices), and a device may sit in
a relative's folder (a rack version with its keyboard, a family under one model). `KIND` and `FORM` take the values
listed at the top of [`site/devices.toml`](site/devices.toml).

## Then

1. `python3 check.py SLUG` lists what is still missing in that folder: every TODO left, every table without a provenance
   tag, the firmware starter rows, the menu map, the block diagram, and the folder's entries in the top-level README and
   `site/*.toml`. Work down it until it ends `check: ok`. Python 3.11 or later, nothing to install.
2. `python3 menumap.py check SLUG` for each folder touched.
3. `python3 check.py` with no folder named: the whole repo must end `check: ok` too.
4. Open the pull request; its template is the checklist. The same checks run on it.

## What the check can't see

| ID | Rule | Detail |
|---|---|---|
| R1 | No firmware, dumps, presets, samples | give a build's version, size and SHA-256 instead (CONTRIBUTING X1) |
| R2 | No manual text | restate facts in your own tables and words; a quoted sentence is still a copy (X2) |
| R3 | Nothing that identifies a unit or a person | no serial numbers, no names of whoever shared a dump (X3) |
| R4 | Tags mean what they say | `measured` only for something tried on a real unit, with its date; `code` only for what you read in an image named in `sources.md`; `reported` links its source; `inferred` for your own reasoning. A folder of `documented` facts alone is a good start |
| R5 | Current understanding only | write what is true now; history goes in `changelog.md` |
| R6 | Findings, not plans | open questions go in an "Open questions" section (most pages have one) |
| R7 | Say a model helped | in the pull request, as the checklist asks |

## Questions that come up

| ID | Question | Answer |
|---|---|---|
| Q1 | My user looked at their unit (a chip's marking, a socket, the screen). Which tag? | `measured`, with the date they looked: ask them for it. Without a date it can't be `measured`; put it under Open questions |
| Q2 | My user remembers something but has no source or date | ask for one; otherwise it is an open question, not a fact. `inferred` is for a conclusion drawn from tagged facts |
| Q3 | The device was read *and* tried. What goes in row I6? | the highest that applies: tried on a unit, then firmware read, then documents only |
| Q4 | The manual has no public copy | name it in `sources.md` with its version and "printed copy; no public copy known", and link facts to that row |
| Q5 | A template section doesn't apply (Traps for a script, a second DSP) | keep the heading and say so in one line ("None: no script can drive the panel."): check.py wants every heading but Interesting strings |


The labels file of a Ghidra kit (optional, CONTRIBUTING N13) is described in [ghidra/README.md](ghidra/README.md). A front-panel
drawing (highly desirable, N14) is a `panel.json` beside the menu map, like [sr18/panel.json](sr18/panel.json); for a device with a
manual, its panel drawing gives the positions.
When a firmware image has been read, add `## Interesting strings` to `boot-and-firmware.md` (CONTRIBUTING N15; the
one template section a folder may leave out): curated, with addresses, like [fx2000](fx2000/boot-and-firmware.md#interesting-strings).
