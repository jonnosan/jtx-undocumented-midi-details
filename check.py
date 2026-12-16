#!/usr/bin/env python3
"""Check that every device folder follows TEMPLATE/.

Run from the repo root: python3 check.py. Reads files only. Checks, per device folder:
- the seven template files are there;
- each file has the template's ## headings, in the template's order (extra headings are fine);
- README.md has a "Findings as of" row;
- the top-level README's device table links the folder;
- no firmware-like files (binaries, SysEx dumps, disk images) anywhere in the repo.
Prints one line per problem and ends with "check: ok" or "check: N problems".
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / "TEMPLATE"
FILES = ["README.md", "midi-documented.md", "midi-undocumented.md", "hardware.md",
         "boot-and-firmware.md", "file-formats.md", "sources.md"]
NOT_ALLOWED = {".bin", ".rom", ".img", ".syx", ".mid", ".exe", ".zip", ".iso", ".hex", ".e4b", ".wav", ".aif", ".aiff"}


def headings(path: Path) -> list[str]:
    in_code = False
    found = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            in_code = not in_code
        elif not in_code and line.startswith("## "):
            found.append(line[3:].strip())
    return found


def in_order(wanted: list[str], have: list[str]) -> bool:
    it = iter(have)
    return all(any(h == w for h in it) for w in wanted)


def main() -> int:
    problems = []
    top = (ROOT / "README.md").read_text(encoding="utf-8")
    devices = sorted(p for p in ROOT.iterdir()
                     if p.is_dir() and not p.name.startswith(".") and p.name != "TEMPLATE")
    for dev in devices:
        for name in FILES:
            f = dev / name
            if not f.exists():
                problems.append(f"{dev.name}/{name}: missing")
                continue
            want = headings(TEMPLATE / name)
            if not in_order(want, headings(f)):
                problems.append(f"{dev.name}/{name}: needs headings {want} in that order")
        readme = dev / "README.md"
        if readme.exists() and "Findings as of" not in readme.read_text(encoding="utf-8"):
            problems.append(f"{dev.name}/README.md: no 'Findings as of' row")
        if not re.search(rf"\]\({re.escape(dev.name)}/?\)", top):
            problems.append(f"README.md: the device table doesn't link {dev.name}/")
    for f in ROOT.rglob("*"):
        if ".git" not in f.parts and f.is_file() and f.suffix.lower() in NOT_ALLOWED:
            problems.append(f"{f.relative_to(ROOT)}: firmware-like file (never commit images or dumps)")
    for p in problems:
        print(p)
    print("check: ok" if not problems else f"check: {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
