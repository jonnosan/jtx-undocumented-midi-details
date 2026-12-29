# DEVICE: menu map

How to get around the front panel: every state a user can see, and what moves between them. One paragraph: the
firmware version it is for, how complete it is, and whether the rows come from the manual, the code or a unit.

How to write it (`python3 menumap.py check DEVICE` holds the page to this, `menumap.py route DEVICE STATE` uses it;
delete this list from a device's page):

- **States** are what the user can tell apart: a screen page, or the mode an LED panel shows. Name them `name` or
  `group.name`. Changing a value is not a move; list what a page sets in its own row.
- **Controls** are written as printed on the unit. `A+B` = hold A and press (or turn) B. `A x3` = three times.
  `A to page` = repeat A until the state shows. `KNOB=POSITION` = set a switch. `power-on: A+B` = held at switch-on,
  from the state `off`.
- **Path** is the way from home, steps separated by commas; `(home)` for the state the unit starts in; `unknown`
  if it exists but nobody knows how to reach it.
- **From**: a state, several, a group (`master.*`) or `any`. **To**: a state; `master.*` (some page of the group,
  such as the last one used); `running.=` (the state of that group with the same last name); `next` / `prev` (the
  neighbouring row of the same group, stopping at the ends; `next, wraps` if it goes round); `same` (it acts, you stay);
  `back` (wherever you came from).
- **Remote** is the message that does the same thing, or `none`.
- Screen text is quoted as it appears; everything else is in our own words.

## Panel

Table columns: ID, Control, What it does, Remote, Tag. A `panel.json` beside this page (optional; CONTRIBUTING N14) is drawn here, each control
linked to its row.

## Overview

A Mermaid `stateDiagram-v2` of the top level only, 25 boxes at most. Box names are the state or group names with `.`
and `-` written as `_`.

## States

Table columns: ID, State, You see, Path, Set here, Tag. Page lists in the order the unit steps through them.

## Moves

Table columns: ID, From, Do, To, When, Remote, Tag.

## Tasks

Table columns: ID, To do this, Go to, Then, Tag. The jobs people look up, not every parameter.

## Take care

Table columns: ID, Where, What happens, Tag. States (in backticks) and moves (by ID) that erase, format, reboot or lock
up. `menumap.py` won't route through them unless told to. "None known" is an answer.

## Remote navigation

Can a script press the controls, and can it read back where it is? How to know where you are, and how to recover when
lost. "No" is an answer.

### Traps for a script

Only for a device that a script can drive. Table columns: ID, Trap, Why, Can a script get in, Way out, Tag. A trap is a state
(in backticks) or condition that a script can't leave by itself: it takes a hand, a power cycle or a wait. A script
should never enter one unattended, and `menumap.py route` warns when a route passes through one. A state that is only
slow to answer is not a trap; say so in the rules for a script.

## Open questions

What isn't mapped, and what comes only from a manual and hasn't been seen on a unit.
