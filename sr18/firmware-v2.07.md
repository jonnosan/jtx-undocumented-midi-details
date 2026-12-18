# SR-18 / XR20 "V2.07": an unofficial firmware with a SysEx monitor

**V2.07 is not an Alesis release.** It is stock Alesis SR-18 firmware **V1.02** (the last official build) with a
small SysEx **monitor** spliced in, and its on-screen version string set to **`V2.07`** so you can tell at the
panel which build is running. Everything else is byte-for-byte stock. The monitor adds four commands over MIDI —
**ping, peek, poke, call** — and nothing else:

- **ping** — is the monitor running? (a stock unit ignores it);
- **peek** — read any address: SDRAM, L1, memory-mapped registers, and the memory-mapped flash;
- **poke** — write any address (RAM or memory-mapped);
- **call** — run the routine at any address and read back its result.

A stock SR-18 has **no read command of any kind** — nothing in its MIDI surface ever replies with memory or
parameters ([midi-undocumented.md](midi-undocumented.md)). The monitor is what turns that into a yes, and it is
the first custom firmware for this platform (the LD32 board, shared by the SR-18 and the Akai XR20). With peek,
poke and call you can read the whole device, set things the panel-only menus never exposed to MIDI (e.g. a layer's
receive channel, below), and even **reflash the application over MIDI from normal running mode** (see
[Reflashing over MIDI](#reflashing-over-midi-f7)). The point is to explore and operate a running unit over MIDI
without a new flash for every experiment.

Like our [EOS 4.63](../e6400/eos-4.63.md) for the E-mu E6400 and [PyraOS 4.03-M1](pyraos-4.03-m1.md) for the
Squarp Pyramid, V2.07 is distributed as a **patch you apply to your own stock image, never as an image**: the
[patcher](#the-patcher) below holds only our added bytes, the addresses they go to, and SHA-256 hashes, and it
needs your own copy of Alesis' stock `ld32-app-1.02.syx`. The approach of shipping a patch for owners to apply
themselves follows [rfidmusic/EOS-4.71-beta](https://github.com/rfidmusic/EOS-4.71-beta), an unofficial EOS for
the E-mu Ultra samplers. A ready host CLI that talks to the monitor (ping/peek/poke/call and the channel-set) is
[jonnosan/jtx-remote](https://github.com/jonnosan/jtx-remote)'s `sr18` plugin; the patcher below is the
self-contained reference.

> **Flashing anything here can brick the unit.** Alesis' *own* V1.02 update bricked units mid-transfer for
> several owners ([boot-and-firmware.md](boot-and-firmware.md), U4). Use a shelved / spare unit, never one in
> service; flash over a clean USB-MIDI link; keep your stock `ld32-app-1.02.syx` — resending it is the way back.
> poke writes any address and call runs any code, so both can crash or corrupt a running unit. The monitor itself
> does not write flash; the [reflash path](#reflashing-over-midi-f7) does, and is the sharpest edge here.

## Status

Built off line and run in a Blackfin simulator, then flashed and exercised on one SR-18. Every row below was
confirmed on the real unit on **18 Dec 2026** unless its tag says otherwise. The unit runs V2.07 now; stock V1.02
reflashes at any time (see [Installing](#installing)).

| ID | Item | Result | Tag |
|---|---|---|---|
| T1 | Flashed by the stock update path | the V2.07 `.syx` was accepted on the boot loader's hold-REC download path exactly like a stock update, and the unit booted it | measured |
| T2 | ping | a stock unit never answers; V2.07 replies with a monitor id (revision `0x01`, signature `'M'` = `0x4D`) | measured |
| T3 | peek | reads of SDRAM, L1 and the memory-mapped flash all returned the expected bytes (the app region of flash read back byte-for-byte against the decoded image) | measured |
| T4 | poke | wrote and read back SDRAM bytes; a poked layer-channel byte changed MIDI reception at once (below) | measured |
| T5 | call | calling firmware routines returned their result in D0; used to drive the setup-save and the reflash/reboot helpers below | measured |
| T6 | Channel set | a guest layer's receive channel set over MIDI, with nobody at the panel, and made to survive a power-cycle | measured |
| T7 | Reflash over MIDI | one app flash sector reprogrammed over MIDI from normal running mode (no keys held), read back and verified, and the unit rebooted onto the new build by the watchdog — fully hands-free | measured |
| T8 | Off line | the monitor was assembled, disassembled, and run in a Blackfin simulator before it was flashed; the flash writer was proven against a simulated AMD/Spansion NOR before any hardware | code (simulated) |

## Checking which version is running

V2.07 shows **`V2.07`** on the hidden version page (hold **SYSTEM SETUP** at power-on; stock reads `V1.02`). Over
MIDI, **ping**: a V2.07 unit replies `F0 00 00 0E 2D 08 40 01 4D F7` (monitor revision `0x01`, signature `'M'`); a
stock unit ignores command `0x08` and says nothing. The ping's revision byte is the monitor protocol's own id and
is unrelated to the `V2.07` version string. [measured]

## Installing

1. Get your own stock Alesis **V1.02** update file, `ld32-app-1.02.syx` (407,845 bytes, SHA-256 in
   [sources.md](sources.md) R2). It was distributed behind a name-and-email form; an owner's copy is the usual
   source (sources.md R1).
2. Save the [patcher](#the-patcher) as `sr18-v2.07-patch.py` and run
   `python3 sr18-v2.07-patch.py ld32-app-1.02.syx ld32-app-v2.07.syx`. It refuses any file that isn't byte-for-byte
   stock V1.02 and checks its own output against a known SHA-256.
3. Flash `ld32-app-v2.07.syx` the way Alesis documents for a V1.02 update: **hold REC at power-on** until the
   screen reads `Download Ready`, then send the `.syx` from a computer (SysEx Librarian on a Mac, MIDI-OX on
   Windows) over a **clean USB-MIDI link** — not a noisy DIN run.
4. Confirm it took: **ping** answers (above), and SYSTEM SETUP shows `V2.07`.

**Recovery.** The update runs in the **boot loader**, below the application and untouched by V2.07, so a bad app is
always re-flashable: put stock `ld32-app-1.02.syx` back on and flash it the same way. If the user filesystem is
also wrong, the **SAVE/COPY + ERASE at power-on** factory reset remounts it ([boot-and-firmware.md](boot-and-firmware.md),
B2). V2.07 writes only the application region of flash; the boot loader and the factory sample ROM are left alone.

## The SysEx monitor protocol

Every message carries the SR-18 header `F0 00 00 0E 2D` (the Akai XR20 header `F0 47 6E` reaches the same code;
replies use the SR-18 header). The monitor's command byte is **`0x08`** — the lowest value the stock parser
rejects, so it can never collide with a stock message. The byte after it is the **op**. Numbers on the wire are
**7-bit, least-significant-septet first** — matching the stock firmware's own value encoding — an **address is 5
bytes** (35 bits, enough for the full 32-bit Blackfin space) and a **length is 2 bytes**. Raw data (peek replies,
poke payloads) travels as **nibble pairs, high nibble first**, two wire bytes per data byte, so a data byte can
never look like `F7`.

| Dir | Message | Meaning | Tag |
|---|---|---|---|
| H→D | `08 00` | **ping** | measured |
| D→H | `08 40 <ver> <sig>` | ping reply: monitor revision + signature `'M'` | measured |
| H→D | `08 01 a0..a4 n0 n1` | **peek** `n` bytes from `addr` | measured |
| D→H | `08 41 a0..a4 n0 n1 <2n nibbles>` | peek reply: the bytes | measured |
| H→D | `08 02 a0..a4 n0 n1 <2n nibbles>` | **poke** `n` bytes to `addr` (any address; no floor) | measured |
| D→H | `08 42 a0..a4 <sum7>` | poke reply: 7-bit sum of the bytes written, read back | measured |
| H→D | `08 03 a0..a4` | **call** the routine at `addr` (entered with its two argument registers zeroed) | measured |
| D→H | `08 43 d0..d4` | call reply: the routine's 32-bit result (D0) | measured |
| D→H | `08 7F <op>` | error: the op was malformed or unknown | measured |

The monitor builds each reply in a small buffer and feeds it to the firmware's own one-byte UART-send routine
(runtime `0x1569c`) — the same routine the stock backup uses, called from the same main-loop context, so it is
safe to call synchronously. Keep peek/poke payloads modest (the stock assembled-SysEx buffer is ~128 bytes) and
let the host library chunk larger transfers.

A minimal host side, as bytes (any `python-rtmidi`-style port; no dependencies of ours):

```python
SR18 = [0x00, 0x00, 0x0E, 0x2D]          # replies use this header; XR20 sends 0x47,0x6E instead
MON  = 0x08

def sept(v, n):                          # n 7-bit bytes, least-significant first
    return [(v >> (7 * i)) & 0x7F for i in range(n)]

def nibs(data):                          # each byte as two 7-bit bytes, high nibble first
    return [x for b in data for x in (b >> 4, b & 0x0F)]

def ping():                 return [0xF0, *SR18, MON, 0x00, 0xF7]
def peek(addr, n):          return [0xF0, *SR18, MON, 0x01, *sept(addr, 5), *sept(n, 2), 0xF7]
def poke(addr, data):       return [0xF0, *SR18, MON, 0x02, *sept(addr, 5), *sept(len(data), 2), *nibs(data), 0xF7]
def call(addr):             return [0xF0, *SR18, MON, 0x03, *sept(addr, 5), 0xF7]

def unsept(b, n):           return sum(x << (7 * i) for i, x in enumerate(b[:n]))
def unnib(b):               return bytes((b[i] << 4) | b[i + 1] for i in range(0, len(b) - len(b) % 2, 2))

def read_peek(reply):       # a 0x41 reply -> bytes (strip F0..header..08 41 a0..a4 n0 n1 ... F7)
    body = reply[6:-1]      # drop F0+header(5)=6 and trailing F7
    return unnib(body[1 + 5 + 2:])   # drop op(1) + addr(5) + len(2)
```

## How it is spliced in

The decoded image is a **Blackfin boot stream** that loads the application to SDRAM and L1
([boot-and-firmware.md](boot-and-firmware.md), F7). Instruction protection is off in this firmware (it never
programs the instruction CPLBs), so **any loaded SDRAM address is executable** — which lets the monitor live
*inside* the existing image rather than as an appended block the boot loader wouldn't scatter in. V2.07 makes three
changes to the flat image and nothing else:

| ID | Image offset | Stock there | V2.07 | What it does | Tag |
|---|---|---|---|---|---|
| C1 | `0x13A8A` | `30 60` | `40 60` | **parser**: one immediate in the command-byte test, so the parser accepts command `0x08` and accumulates its payload to `F7` like a backup packet | code |
| C2 | `0x0D3B2` | `08 08 ED 17` | a `JUMP.L` | **dispatcher**: in the handler for the assembled-SysEx message (`FUN_d368`, runtime `0xd39e`), a 25-bit `JUMP.L` to the monitor; it replicates the two instructions it displaces (resume the stock `0x07` path, else return) and adds `command 0x08 → the monitor` | code |
| C3 | `0x3E338` (runtime `0x004255E4`) | 512 bytes of assert-string text | the 512-byte monitor blob | the monitor itself: the dispatcher trampoline, ping/peek/poke/call, and the reply builder | code |

The monitor is placed over **expendable assert-string rodata** — a loaded SDRAM data block of plain text the
firmware only ever prints on a crash — so the image stays **exactly stock length** (it still ends at flash
`0x6FFD0`) and flashes like stock. The patcher checks that region really is string bytes before overwriting it.
The one further change is the five version-string bytes at image `0x42AF4` (`V1.02` → `V2.07`); there is **no
firmware-version gate** in the boot loader ([boot-and-firmware.md](boot-and-firmware.md)), so this is cosmetic —
a visible marker, not a requirement.

## Setting a layer's MIDI channel over MIDI

A stock SR-18 has no MIDI way to set a layer's receive channel — there is no channel property in the
set-parameter surface, so it is panel-only ([midi-undocumented.md](midi-undocumented.md)). The monitor does it
host-side over poke, with nobody at the panel:

1. **peek** the `Setup` struct (runtime `0x42EE90`) to read the current per-layer channels. The layer headers tile
   16 bytes each from `Setup + 0x14` as `[channel, IN, OUT, NOTEMAP]`, so the channel bytes are **`0x42EEA4`**
   (drums), **`0x42EEB4`** (perc), **`0x42EEC4`** (bass), 1-based (0 = OMNI). [code]
2. **poke** the layer's channel byte. The reception path computes `Setup + layer*16` and reads `+0x14` directly,
   so the change takes effect at once — no re-cache. [code; measured]
3. To make it **survive a power-cycle**, **call** the firmware's own **no-argument** setup-save handler (runtime
   `0xF67A`): it serialises the setup (via `SetupToStored`) and writes the setup file to the serial flash — the
   same path the panel SAVE uses, so it is safe by construction. The no-argument form matters because the monitor's
   call enters a routine with its argument registers zeroed. Without this a poked channel reverts on the next boot.
   [code; measured]

This writes only the setup file on the serial filesystem flash; it does not touch patterns, songs or the sample
ROM. The same peek/poke/call trio reaches the rest of the device the same way.

## Reflashing over MIDI (F7)

The application runs from SDRAM and L1, not from the NOR flash — the NOR is only the boot *source*, copied to RAM
at power-on. So a small routine placed in SDRAM can **erase and reprogram the NOR while the app runs**, and the
monitor can place it (poke) and run it (call). This gives a reflash of the application **over MIDI, from normal
running mode, with no keys held** — and, with a watchdog reset, a hands-free reboot onto the new build. It was
built off line, proven against a simulated flash, then **run on the unit** (18 Dec 2026): one app sector
reprogrammed over MIDI, read back, and self-rebooted (T7).

**The flash.** The application and boot loader live in an **AMD/Spansion command-set parallel NOR**, memory-mapped
into the Blackfin async bank at `0x20000000` (flash offset *N* reads at `0x20000000 + N`). It is a 32 MB part
(`FLASH_BYTES = 0x2000000`) in 32 × 1 MB banks (`FLASH_NUM_BANKS = 0x20`), the active bank selected by a register
at `0x20100000`; the boot loader (`0x0`–`0x1FFFF`) and the app (`0x20000`–`0x6FFD0`) are in bank 0. Command cycles
go to **word** offsets `0x555` / `0x2AA` (byte addresses `0x20000AAA` / `0x20000554`). This protocol was read off
the unit's own boot loader through the monitor and disassembled — our own reverse engineering, not a service
manual. [code; app region proven by peek, measured]

- **Sector erase:** `AA→0x555, 55→0x2AA, 80→0x555, AA→0x555, 55→0x2AA, 30→sector`, then poll to completion.
- **Page program** (32-byte / 16-word page): `AA→0x555, 55→0x2AA, 25→page, (nwords−1)→page, <16 words>, 29→page`,
  then poll.

**The RAM writer** ([`flashwrite.S`](#the-flash-writer-flashwrites) below) replicates those two sequences,
self-contained because the boot loader's own flash helpers are not resident in normal running mode. It **masks
interrupts** around each operation (so no audio or MIDI interrupt reads the busy NOR, which would return status
instead of code), toggles the flash write-enable GPIO, and polls the DQ6 toggle bit for completion with an
iteration cap so a stuck chip cannot hang the unit. It is poked into an SDRAM scratch address, its parameters
(op, flash offset, source pointer, word count) poked into a small block, and invoked by **call**.

**The flow (host side, through the monitor):** poke the writer and a page buffer into SDRAM; per sector in the app
region, call erase then call program for each page; **peek the NOR back and compare to the image** before trusting
it; then reboot.

**The reboot.** `RAISE 1` (the usual software way to force the reset event) **hangs this firmware**, so the
self-reboot uses the **watchdog** ([`wdreset.S`](#the-watchdog-reboot-wdresets)): set a short `WDOG_CNT`
(`0xFFC00204`), then `WDOG_CTL` (`0xFFC00200`) `= 0x0000` (reset event, enabled), and the chip resets a few ms
later and re-runs the boot ROM — independent of the reset vector. The watchdog registers are ordinary system
registers (`0xFFC002xx`), safe to touch; the Blackfin **core** registers (`0xFFE00000`+) are not — a byte access
there faults and halts the firmware, so the monitor's host library refuses that region.

**Why this doesn't lower the recovery floor.** The writer touches **only the app region** (`0x20000`–`0x6FFD0`);
it never writes the boot loader (`0x0`–`0x1FFFF`) or the sample banks. A botched app write therefore still leaves
the boot loader's hold-REC → `Download Ready` path working, so resending stock `ld32-app-1.02.syx` always recovers.
Verify-before-reboot means a bad write aborts with the unit still in that recoverable state. Erasing or
programming flash is the single most dangerous thing here; do it only on a spare unit.

## Source of the added code

Blackfin assembly, assembled with GNU binutils' `bfin-elf-as` / `-ld` / `-objcopy`. The monitor is the 512-byte
blob the [patcher](#the-patcher) embeds; the flash writer and the watchdog-reboot are poked into RAM at run time by
the reflash flow, not part of the flashed image. All addresses, offsets and calling conventions are from the
firmware image and our own reverse engineering — no service manual.

### The monitor (`monitor.S`)

Entry (`_tramp`) is at the blob's offset 0, reached by the `JUMP.L` at C2. There the firmware has already loaded
`R0 = 7`, `R1 = buf[0]` (the command byte), `P5 = {bufptr, length}`. `command 7` resumes the stock path, `command
8` is the monitor, anything else returns as stock would. The monitor reads `op = bufptr[1]`, dispatches, and
replies through the UART routine at `0x1569c`.

```asm
/*
 * SR-18 / XR20 "V2.07" — SysEx monitor (ping/peek/poke/call). Blackfin, position-independent.
 * Placed in-place over assert-string rodata at runtime 0x004255E4; instruction CPLBs are off, so it
 * runs there. _tramp is the JUMP.L target from the assembled-SysEx handler FUN_d368 (runtime 0xd39e):
 * R0 = 7, R1 = buf[0], P5 = {bufptr,length}. All addresses are from the image + our RE, no manual.
 *
 * Wire (replies use the SR-18 header F0 00 00 0E 2D 08):
 *   08 00                         -> 08 40 <ver> <sig>            ping
 *   08 01 a0..a4 n0 n1            -> 08 41 a0..a4 n0 n1 <2n nibs>  peek
 *   08 02 a0..a4 n0 n1 <2n nibs>  -> 08 42 a0..a4 <sum7>          poke
 *   08 03 a0..a4                  -> 08 43 d0..d4                 call
 *   08 <other>                    -> 08 7F <op>                   error
 * Numbers 7-bit LSB-first (addr 5 bytes, len 2); data bytes as nibble pairs, high nibble first.
 */
	.text
	.equ	UART_TX, 0x0001569c	/* send one byte, R0 = byte; main-loop safe */
	.equ	MON_VER, 0x01		/* monitor revision */
	.equ	MON_SIG, 0x4d		/* 'M' */

/* ===== trampoline: JUMP.L target from FUN_d368 (runtime 0xd39e). R0 = 7, R1 = buf[0], P5 = bufstruct ===== */
	.global	_tramp
_tramp:
	CC = R1 == R0;			/* buf[0] == 7 ? (R0 still 7 from the firmware) */
	IF !CC JUMP .Lnot7;
	P1.L = 0xd3a2; P1.H = 0x0000;	/* ==7: resume the stock property path */
	JUMP (P1);
.Lnot7:
	R2 = 8;
	CC = R1 == R2;
	IF !CC JUMP .Lign;		/* not 7, not 8 -> ignore, as stock does */
	R1 = P5;			/* ==8: the monitor (R1 = bufstruct) */
	CALL _monitor;
	P1.L = 0xd3a8; P1.H = 0x0000;	/* return via FUN_d368's epilogue */
	JUMP (P1);
.Lign:
	P1.L = 0xd37a; P1.H = 0x0000;	/* FUN_d368's not-ours return path */
	JUMP (P1);

/* ===== _monitor(R1 = bufstruct): [P5+0]=bufptr -> buffer[0]=cmd(8); [P5+4]=length ===== */
	.global	_monitor
_monitor:
	LINK 0x10;
	[--SP] = (R7:4, P5:3);
	P1 = R1;
	P3 = [P1 + 0];			/* P3 = bufptr -> buffer[0] = cmd */
	R7 = B[P3 + 1] (Z);		/* R7 = op */
	CC = R7 == 0; IF CC JUMP .Lping;
	CC = R7 == 1; IF CC JUMP .Lpeek;
	CC = R7 == 2; IF CC JUMP .Lpoke;
	CC = R7 == 3; IF CC JUMP .Lcall;
/* ---- error: 7F <op> ---- */
	CALL _reply_head;
	R0 = 0x7f (Z); CALL _tx;
	R0 = R7;       CALL _tx;
	JUMP .Lfin;
/* ---- ping: 40 <ver> <sig> ---- */
.Lping:
	CALL _reply_head;
	R0 = 0x40 (Z); CALL _tx;
	R0 = MON_VER;  CALL _tx;
	R0 = MON_SIG (Z); CALL _tx;
	JUMP .Lfin;
/* ---- peek: 41 a0..a4 n0 n1 <2n nibbles> ---- */
.Lpeek:
	P0 = P3; P0 += 2;		/* -> a0 */
	CALL _dec5;  R4 = R0;		/* addr */
	CALL _dec2;  R5 = R0;		/* n */
	CALL _reply_head;
	R0 = 0x41 (Z); CALL _tx;
	R0 = R4; CALL _emit5;
	R0 = R5; CALL _emit2;
	P4 = R4;
.Lpeek_loop:
	CC = R5 == 0; IF CC JUMP .Lfin;
	R6 = B[P4++] (Z);		/* byte in R6 (callee-saved across _tx) */
	R0 = R6 >> 4;        CALL _tx;	/* high nibble */
	R0 = R6 << 28;
	R0 = R0 >> 28;       CALL _tx;	/* low nibble */
	R5 += -1;
	JUMP .Lpeek_loop;
/* ---- poke: 02 ... -> 42 a0..a4 <sum7> ---- */
.Lpoke:
	P0 = P3; P0 += 2;
	CALL _dec5;  R4 = R0;		/* addr */
	CALL _dec2;  R5 = R0;		/* n; P0 -> first nibble */
	P4 = R4;
	R6 = 0;				/* 7-bit sum */
.Lpoke_loop:
	CC = R5 == 0; IF CC JUMP .Lpoke_done;
	R0 = B[P0++] (Z); R0 <<= 4;	/* high nibble */
	R1 = B[P0++] (Z); R1 <<= 28; R1 >>= 28;	/* low nibble */
	R0 = R0 | R1; R0 = R0.B (Z);
	B[P4++] = R0;
	R6 = R6 + R0;
	R5 += -1;
	JUMP .Lpoke_loop;
.Lpoke_done:
	CALL _reply_head;
	R0 = 0x42 (Z); CALL _tx;
	R0 = R4; CALL _emit5;
	R0 = R6 << 25; R0 = R0 >> 25; CALL _tx;	/* sum & 0x7f */
	JUMP .Lfin;
/* ---- call: 03 a0..a4 -> 43 d0..d4 ---- */
.Lcall:
	P0 = P3; P0 += 2;
	CALL _dec5;  R4 = R0;		/* target */
	P1 = R4;
	R0 = 0; R1 = 0;
	CALL (P1);
	R4 = R0;			/* d0 */
	CALL _reply_head;
	R0 = 0x43 (Z); CALL _tx;
	R0 = R4; CALL _emit5;
	JUMP .Lfin;
.Lfin:
	R0 = 0xf7 (Z); CALL _tx;	/* end of SysEx */
	(R7:4, P5:3) = [SP++];
	UNLINK;
	RTS;

/* ===== helpers ===== */
_tx:					/* send R0 (one 7-bit byte) via UART_TX (ABI-clean) */
	[--SP] = RETS;
	P1.L = 0x569c; P1.H = 0x0001;	/* 0x1569c */
	CALL (P1);
	RETS = [SP++]; RTS;
_reply_head:				/* F0 00 00 0E 2D 08 */
	[--SP] = RETS;
	R0 = 0xf0 (Z); CALL _tx;
	R0 = 0x00 (Z); CALL _tx;
	R0 = 0x00 (Z); CALL _tx;
	R0 = 0x0e (Z); CALL _tx;
	R0 = 0x2d (Z); CALL _tx;
	R0 = 0x08 (Z); CALL _tx;
	RETS = [SP++]; RTS;
_emit5:					/* R0 as 5 bytes, 7 bits each, LSB first */
	[--SP] = RETS; [--SP] = (R7:6);
	R6 = R0; R7 = 5;
.Lemit5_loop:
	R0 = R6 << 25; R0 = R0 >> 25; CALL _tx;
	R6 >>= 7; R7 += -1;
	CC = R7 == 0; IF !CC JUMP .Lemit5_loop;
	(R7:6) = [SP++]; RETS = [SP++]; RTS;
_emit2:					/* R0 as 2 bytes, 7 bits each, LSB first */
	[--SP] = RETS; [--SP] = (R7:6);
	R6 = R0;
	R0 = R6 << 25; R0 = R0 >> 25; CALL _tx;
	R6 >>= 7;
	R0 = R6 << 25; R0 = R0 >> 25; CALL _tx;
	(R7:6) = [SP++]; RETS = [SP++]; RTS;
_dec5:					/* 5 bytes at P0 (LSB first, 7 bits each) -> R0; P0 += 5 */
	R0 = B[P0++] (Z);
	R1 = B[P0++] (Z); R1 <<= 7;  R0 = R0 | R1;
	R1 = B[P0++] (Z); R1 <<= 14; R0 = R0 | R1;
	R1 = B[P0++] (Z); R1 <<= 21; R0 = R0 | R1;
	R1 = B[P0++] (Z); R1 <<= 28; R0 = R0 | R1;
	RTS;
_dec2:					/* 2 bytes at P0 -> R0; P0 += 2 */
	R0 = B[P0++] (Z);
	R1 = B[P0++] (Z); R1 <<= 7; R0 = R0 | R1;
	RTS;
	.end
```

### The flash writer (`flashwrite.S`)

Poked into SDRAM scratch and invoked by **call** during a reflash. Op, flash offset, source pointer and word count
come from a poked parameter block; interrupts are masked across each operation.

```asm
/*
 * flashwrite.S -- self-contained AMD/Spansion NOR writer for the F7 reflash, poked into SDRAM and run via `call`.
 * The firmware's own flash helpers are not resident in normal mode, so the command writes, delays and DQ6 poll
 * are inlined here. The NOR is memory-mapped at 0x20000000 (app region in bank 0, no bank switch). Unlock cycles
 * at word 0x555/0x2AA = byte 0x20000AAA/0x20000554. Replicated from the boot loader's erase/program; our RE.
 *
 * Params @ FW_PARAMS = 0x00426000 (LE u32): +0 op (0 erase, 1 program, 2 reboot) ; +4 flash_off (app 0x20000..) ;
 * +8 src RAM ptr (program) ; +12 nwords (program; page = 16 words = 32 bytes).
 */
	.text
	.global	_flashop
_flashop:
	LINK 0x0;
	[--SP] = (R7:4, P5:3);
	P5.L = 0x6000; P5.H = 0x0042;	/* FW_PARAMS @ 0x00426000 */
	R4 = [P5 + 0x0];		/* op */
	R5 = [P5 + 0x4];		/* flash_off */
	R0.L = 0x0000; R0.H = 0x2000;	/* FLASHBASE 0x20000000 */
	R0 = R0 + R5;
	P3 = R0;			/* target = base + flash_off */
	CC = R4 == 0; IF CC JUMP .Lerase;
	R0 = 1; CC = R4 == R0; IF CC JUMP .Lprog;
	R0 = 2; CC = R4 == R0; IF CC JUMP .Lreboot;
	JUMP .Lret;
.Lreboot:
	RAISE 1;			/* (RAISE 1 hangs this firmware; the watchdog path is used instead) */
	JUMP .Lret;
.Lerase:
	CLI R7;				/* mask interrupts; R7 = old IMASK */
	CALL .Lwp_on;
	R0 = 0xaa (X); CALL .Lcmd_aa;
	R0 = 0x55 (X); CALL .Lcmd_55;
	R0 = 0x80 (X); CALL .Lcmd_aa;
	R0 = 0xaa (X); CALL .Lcmd_aa;
	R0 = 0x55 (X); CALL .Lcmd_55;
	R0 = 0x30 (X); W[P3] = R0; CALL .Ldelay;	/* 30 -> sector (erase confirm) */
	CALL .Lpoll;
	CALL .Lwp_off; STI R7;
	JUMP .Lret;
.Lprog:
	CLI R7;
	CALL .Lwp_on;
	R0 = 0xaa (X); CALL .Lcmd_aa;
	R0 = 0x55 (X); CALL .Lcmd_55;
	R0 = 0x25 (X); W[P3] = R0; CALL .Ldelay;	/* 25 -> page (write to buffer) */
	R6 = [P5 + 0xc];		/* nwords */
	R0 = R6; R0 += -1;
	W[P3] = R0; CALL .Ldelay;	/* (nwords - 1) */
	P1 = [P5 + 0x8];		/* src RAM ptr */
	P2 = P3; R2 = R6;
.Lpw_loop:
	CC = R2 == 0; IF CC JUMP .Lpw_done;
	R0 = W[P1++] (Z); W[P2++] = R0;
	R2 += -1; JUMP .Lpw_loop;
.Lpw_done:
	R0 = 0x29 (X); W[P3] = R0; CALL .Ldelay;	/* 29 -> page (program confirm) */
	CALL .Lpoll;
	CALL .Lwp_off; STI R7;
	JUMP .Lret;
.Lret:
	(R7:4, P5:3) = [SP++]; UNLINK; RTS;
/* helpers */
.Lcmd_aa:
	[--SP] = RETS; P0.L = 0x0aaa; P0.H = 0x2000; W[P0] = R0; CALL .Ldelay; RETS = [SP++]; RTS;
.Lcmd_55:
	[--SP] = RETS; P0.L = 0x0554; P0.H = 0x2000; W[P0] = R0; CALL .Ldelay; RETS = [SP++]; RTS;
.Lwp_on:				/* FIO_FLAG_S (0xFFC00708) = 1; dummy read for bus sync */
	P0.L = 0x0708; P0.H = 0xffc0; R0 = 1 (X); W[P0] = R0;
	P0.L = 0x0014; P0.H = 0xffc0; R0 = [P0]; RTS;
.Lwp_off:				/* FIO_FLAG_C (0xFFC00704) = 1 */
	P0.L = 0x0704; P0.H = 0xffc0; R0 = 1 (X); W[P0] = R0;
	P0.L = 0x0014; P0.H = 0xffc0; R0 = [P0]; RTS;
.Ldelay:
	R3.L = 0x0400; R3.H = 0x0000;
.Ld0:	R3 += -1; CC = R3 == 0; IF !CC JUMP .Ld0; RTS;
.Lpoll:					/* DQ6 toggle poll, capped so a stuck chip can't hang */
	R1.L = 0xffff; R1.H = 0x0010;
.Lp0:	R0 = W[P3] (Z);
	P0.L = 0x0014; P0.H = 0xffc0; R3 = [P0];	/* bus-sync read between status reads */
	R2 = W[P3] (Z);
	R3 = 0x40 (X);			/* DQ6 */
	R0 = R0 & R3; R2 = R2 & R3;
	CC = R0 == R2; IF CC JUMP .Lp_done;	/* stable -> done */
	R1 += -1; CC = R1 == 0; IF CC JUMP .Lp_done;
	JUMP .Lp0;
.Lp_done: RTS;
	.end
```

### The watchdog reboot (`wdreset.S`)

```asm
/*
 * wdreset.S -- Blackfin watchdog reset, poked into SDRAM and run via `call`, for a hands-free reboot after an F7
 * reflash. RAISE 1 hangs this firmware, so the watchdog is used: WDOG_CTL WDEV = reset, enabled; the chip resets
 * a few ms later and re-runs the boot ROM. If misconfigured the unit just keeps running -- recover by power-cycle.
 * System register (0xFFC002xx), not a core register.
 */
	.text
	.global	_wdreset
_wdreset:
	P0.L = 0x0204; P0.H = 0xffc0;	/* WDOG_CNT (0xFFC00204) */
	R0.L = 0x0000; R0.H = 0x0010;	/* ~ a few ms */
	[P0] = R0;
	P0.L = 0x0200; P0.H = 0xffc0;	/* WDOG_CTL (0xFFC00200) */
	R0 = 0 (X);			/* WDEV = reset, enabled */
	W[P0] = R0;
	SSYNC;
	RTS;
	.end
```

## The patcher

Python 3, standard library only. It verifies your stock V1.02 `.syx` by its whole-file SHA-256, decodes it to the
flat image, places the monitor over the assert-string region, writes the two code edits and the version string,
re-encodes the image (rebuilding each message's XOR checksum), and checks the result's SHA-256 before writing.

```python
#!/usr/bin/env python3
"""Make an unofficial SR-18 / XR20 "V2.07" firmware .syx from your own stock Alesis V1.02 update.

    python3 sr18-v2.07-patch.py ld32-app-1.02.syx ld32-app-v2.07.syx

V2.07 is NOT an Alesis release. It is stock Alesis SR-18 firmware V1.02 with a small SysEx monitor
(ping / peek / poke / call) spliced in, and its on-screen version string bumped to "V2.07" so you can
see on the unit which build is running; see firmware-v2.07.md for what it does, the wire format, and
the source of the added code. This script holds only the added code (our own, assembled Blackfin), the
two 4-byte/2-byte edits, the addresses they go to, the version bytes, and SHA-256 hashes. It needs
YOUR OWN copy of Alesis' stock V1.02 `ld32-app-1.02.syx`; it refuses anything that is not byte-for-byte
that file, and checks its own output against a known SHA-256 before writing.

FLASHING ANY OF THIS CAN BRICK THE UNIT. Flash V2.07 the same way as a stock SR-18 OS update, on the
boot loader's download path (hold REC at power-on -> "Download Ready" -> send the .syx over a clean
USB-MIDI link). Use a shelved/spare unit, never one in service: owners report stock updates bricking
units mid-transfer. Keep your stock `ld32-app-1.02.syx`: resending it the same way is the way back.

Python 3, standard library only.
"""
import hashlib
import struct
import sys

HEADER = b"\x00\x00\x0e\x2d\x03"      # Alesis 00 00 0E, product 2D, message type 03
BLOCK_IMAGE = 192                     # image bytes per SysEx message (the last carries fewer)
STOCK_SHA256 = "01ab6ea6a5001d3afa3959c51eccc6de570aaa6baa3f1110c3422dc606197429"   # stock V1.02 .syx
RESULT_SHA256 = "34f7b0349015a55680b8173fa92b26cb1d0a11cc14e4abb371537890addddb0a"  # V2.07 .syx

# The 512-byte monitor blob: position-independent Blackfin code (ping/peek/poke/call + the reply builder
# and the dispatcher trampoline), assembled from firmware-v2.07.md's source. No Alesis code is in here.
# It is placed IN-PLACE over 512 bytes of expendable assert-string rodata at image offset 0x3E338
# (runtime 0x004255E4, a loaded SDRAM data block). Instruction CPLBs are off, so SDRAM is executable.
MONITOR = bytes.fromhex(
    "0108061009e1a2d349e1000051004260110809104d3000e30c0009e1a8d349e1"
    "0000510009e17ad349e10000510000e80400e30509320bac9fe40100070c1118"
    "0f0c1e18170c40181f0c651800e3880080e17f0000e37c00073000e379006f20"
    "00e37e0080e1400000e3720020e1010000e36e0080e14d0000e36a0060204332"
    "106c00e3ac00203000e3b700283000e3670080e1410000e35b00043000e37b00"
    "053000e389002432050c4918269882c6e68100e34d0082c6e68082c6208100e3"
    "4700fd67f22f4332106c00e38800203000e39300283024320660050c0c180098"
    "204f0198e14fe14e08564043209a8651fd67f42f00e3340080e1420000e32800"
    "043000e3480082c6ce8082c6388100e31f0015204332106c00e3610020300c32"
    "006001606100203000e31a0080e1430000e30e00043000e32e00012080e1f700"
    "00e30600a30501e800001000670109e19c5649e10100610027011000670180e1"
    "f000ffe3f5ff80e10000ffe3f1ff80e10000ffe3edff80e10e00ffe3e9ff80e1"
    "2d00ffe3e5ff80e10800ffe3e1ff270110006701700530302f6082c6ce8082c6"
    "3881ffe3d5ff3e4eff67070cf71330052701100067017005303082c6ce8082c6"
    "3881ffe3c5ff3e4e82c6ce8082c63881ffe3beff30052701100000980198394f"
    "08560198714f08560198a94f08560198e14f0856100000980198394f08561000"
)

MON_IMG = 0x3E338                                      # place MONITOR here (over assert strings)
EDITS = [
    (0x13A8A, b"\x30\x60", b"\x40\x60"),               # parser: accept command byte 0x08
    (0x0D3B2, b"\x08\x08\xed\x17", b"\x20\xe2\x23\xc1"),  # dispatcher (FUN_d368): JUMP.L to the monitor
    (0x42AF4, b"V1.02", b"V2.07"),                     # on-screen version string
]


def _messages(raw):
    i = 0
    while i < len(raw):
        if raw[i] != 0xF0:
            raise ValueError(f"expected F0 at offset {i}, found {raw[i]:#04x}")
        end = raw.index(b"\xf7", i)
        yield raw[i + 1:end]
        i = end + 1


def _unpack_bits(payload):               # 7 bits per byte, most significant first, one bitstream -> bytes
    out = bytearray()
    acc = nbits = 0
    for byte in payload:
        for shift in range(6, -1, -1):
            acc = (acc << 1) | ((byte >> shift) & 1)
            nbits += 1
            if nbits == 8:
                out.append(acc)
                acc = nbits = 0
    if nbits:
        raise ValueError("payload not a whole number of bytes")
    return bytes(out)


def _pack_bits(block):                   # inverse of _unpack_bits; len(block) must be a multiple of 7
    if len(block) % 7:
        raise ValueError("block length must be a multiple of 7")
    out = bytearray()
    acc = nbits = 0
    for byte in block:
        acc = (acc << 8) | byte
        nbits += 8
        while nbits >= 7:
            nbits -= 7
            out.append((acc >> nbits) & 0x7F)
    return bytes(out)


def load_image(raw):                     # decode the .syx into (base address, flat image)
    chunks = []
    for msg in _messages(raw):
        if msg[:5] != HEADER:
            raise ValueError(f"unexpected header {msg[:5].hex(' ')}")
        block = _unpack_bits(msg[5:])
        data, tail = block[:-11], block[-11:]
        addr = struct.unpack_from("<I", tail, 0)[0]
        if tail[4:10] != b"\x00\x00\x00\x00\x00\x05":
            raise ValueError(f"unexpected block tail at {addr:#x}")
        chunks.append((addr, data))
    base = min(a for a, _ in chunks)
    end = max(a + len(d) for a, d in chunks)
    image = bytearray(b"\xff" * (end - base))
    for addr, data in chunks:
        image[addr - base:addr - base + len(data)] = data
    return base, bytes(image)


def encode(base, image):                 # re-encode a flat image into the .syx
    out = bytearray()
    for off in range(0, len(image), BLOCK_IMAGE):
        block = bytearray(image[off:off + BLOCK_IMAGE])
        block += struct.pack("<I", base + off)       # little-endian load address
        block += b"\x00\x00\x00\x00\x00\x05"          # five zeros + the constant 0x05
        x = 0
        for b in block:
            x ^= b
        block.append(x)                               # checksum = XOR of all the above
        out += b"\xf0" + HEADER + _pack_bits(bytes(block)) + b"\xf7"
    return bytes(out)


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    src, out = argv
    raw = open(src, "rb").read()
    if hashlib.sha256(raw).hexdigest() != STOCK_SHA256:
        print(f"refused: {src} is not stock Alesis SR-18 V1.02 (its SHA-256 differs); nothing written")
        return 1
    base, image = load_image(raw)
    image = bytearray(image)
    region = image[MON_IMG:MON_IMG + len(MONITOR)]
    if not all(b == 0 or 0x20 <= b < 0x7F for b in region):
        print("refused: the monitor target region is not all string data; nothing written")
        return 1
    image[MON_IMG:MON_IMG + len(MONITOR)] = MONITOR
    for off, old, new in EDITS:
        if bytes(image[off:off + len(old)]) != old:
            print(f"refused: unexpected bytes at image {off:#07x}; nothing written")
            return 1
        image[off:off + len(new)] = new
    result = encode(base, bytes(image))
    if len(result) != len(raw) or hashlib.sha256(result).hexdigest() != RESULT_SHA256:
        print("internal error: the result is not the expected V2.07 image; nothing written")
        return 3
    open(out, "wb").write(result)
    print(f"{out}: unofficial SR-18/XR20 V2.07, {len(result)} bytes (== stock length)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```
