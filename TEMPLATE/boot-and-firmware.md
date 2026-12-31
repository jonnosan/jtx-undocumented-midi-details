# DEVICE: boot and firmware

## Firmware images

Where the firmware lives, how builds are distributed, the image format.

## Interesting strings

For a folder whose firmware has been read: a curated table of the image's human-meaningful text, not a `strings`
dump. First credits and build dates, loader and updater words, menu, parameter and algorithm labels, and above all
anything that points at a hidden or test mode. Split label tables on the device's field width so they read as
word lists. Give each row its address, what kind of text it is, the text (shortened with … if long) and what it is.
Leave the section out when no image has been read.

| ID | Address | Kind | Text | What it is |
|---|---|---|---|---|

## Boot sequence

From power-on to the running OS, including power-on key combinations and any hidden modes.

## Firmware update

How an update is installed, what it writes, what it checks, how to recover.

## Open questions
