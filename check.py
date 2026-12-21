#!/usr/bin/env python3
"""Check that every device folder follows TEMPLATE/.

Run from the repo root: python3 check.py. Reads files only. Checks, per device folder:
- the seven template files are there;
- each file has the template's ## headings, in the template's order (extra headings are fine);
- README.md has a "Findings as of" row;
- the top-level README's device table links the folder;
- every row of sources.md's "Prior art" table links its project (a "none found" row is exempt);
- in the other files, a paragraph or table row that says "prior art", or names a project from that table as
  owner/repo, links outside the repo directly, and no "reported" tag cites prior art by its sources.md ID;
- every folder has a menu-map.md, which has the template's headings, passes menumap.py's checks (every move leads to a
  state, every written path works, every row has a tag) and is linked from the top-level README;
- no firmware-like files (binaries, SysEx dumps, disk images) anywhere in the repo;
- every device named in site/capabilities.toml (the wiki's lists) has a folder, and every folder has a CPU family there.
Prints one line per problem and ends with "check: ok" or "check: N problems".
"""

import re
import sys
from pathlib import Path

import menumap

ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / "TEMPLATE"
FILES = ["README.md", "midi-documented.md", "midi-undocumented.md", "hardware.md",
         "boot-and-firmware.md", "file-formats.md", "sources.md"]
MENU_MAP = "menu-map.md"
NOT_DEVICES = {"TEMPLATE", "site"}  # site/ holds the wiki generator; _site/ (its output) is skipped by the "_" rule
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


def prior_art(path: Path) -> list[list[str]]:
    """The rows of sources.md's "Prior art" table, as lists of cells."""
    section = path.read_text(encoding="utf-8").partition("\n## Prior art\n")[2].partition("\n## ")[0]
    rows = [[c.strip() for c in line.strip().strip("|").split("|")]
            for line in section.splitlines() if line.startswith("|")]
    return [r for r in rows[2:] if len(r) > 1]


def blocks(path: Path) -> list[tuple[int, str]]:
    """(line number, text) of each paragraph, list item and table row outside code fences."""
    found, in_code, fresh = [], False, True
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith("```"):
            in_code = not in_code
        if in_code or not line.strip() or line.startswith(("```", "#")):
            fresh = True
        elif fresh or re.match(r"\s*(\||[-*] |\d+\. )", line):
            found.append((n, line))
            fresh = False
        else:
            found[-1] = (found[-1][0], found[-1][1] + " " + line.strip())
    return found


def link_problems(dev: Path) -> list[str]:
    """Prior art that is mentioned without a direct link to it."""
    problems = []
    rows = prior_art(dev / "sources.md")
    for row in rows:
        if "](http" not in row[1] and row[1] != "none found":
            problems.append(f"{dev.name}/sources.md: prior art {row[0]} has no link on its name")
    ids = "|".join(re.escape(r[0]) for r in rows)
    repos = {m for r in rows for m in re.findall(r"\]\(https://github\.com/([\w.-]+/[\w.-]+)", r[1])}
    for f in sorted(dev.glob("*.md")):
        if f.name == "sources.md":
            continue
        for n, text in blocks(f):
            where = f"{dev.name}/{f.name}:{n}"
            if re.search(r"prior[- ]art", text, re.I) and "](http" not in text:
                problems.append(f"{where}: says \"prior art\" without a direct link to it")
            if ids and re.search(rf"reported[ ,:(]+(?:{ids})\b", text):
                problems.append(f"{where}: cites prior art by its sources.md ID; link it directly")
            unlinked = re.sub(r"\[[^\]]*\]\([^)]*\)", "", text)
            problems += [f"{where}: {r} is named without a link" for r in sorted(repos) if r in unlinked]
    return problems


def main() -> int:
    problems = []
    top = (ROOT / "README.md").read_text(encoding="utf-8")
    devices = sorted(p for p in ROOT.iterdir()
                     if p.is_dir() and not p.name.startswith((".", "__", "_")) and p.name not in NOT_DEVICES)
    for dev in devices:
        mm = dev / MENU_MAP
        if not mm.exists():
            problems.append(f"{dev.name}/{MENU_MAP}: missing")
        else:
            want = headings(TEMPLATE / MENU_MAP)
            if not in_order(want, headings(mm)):
                problems.append(f"{dev.name}/{MENU_MAP}: needs headings {want} in that order")
            problems += menumap.Map(mm).problems()
            if f"]({dev.name}/{MENU_MAP})" not in top:
                problems.append(f"README.md: the menu map table doesn't link {dev.name}/{MENU_MAP}")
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
        if (dev / "sources.md").exists():
            problems += link_problems(dev)
        if not re.search(rf"\]\({re.escape(dev.name)}/?\)", top):
            problems.append(f"README.md: the device table doesn't link {dev.name}/")
    for f in ROOT.rglob("*"):
        if ".git" not in f.parts and "_site" not in f.parts and f.is_file() and f.suffix.lower() in NOT_ALLOWED:
            problems.append(f"{f.relative_to(ROOT)}: firmware-like file (never commit images or dumps)")
    caps = ROOT / "site" / "capabilities.toml"
    if caps.exists():
        import tomllib
        names = {d.name for d in devices}
        data = tomllib.loads(caps.read_text(encoding="utf-8"))
        for key, cap in data.get("capabilities", {}).items():
            for slug in cap.get("devices", []):
                if slug not in names:
                    problems.append(f"site/capabilities.toml: {key}: no device folder {slug!r}")
        for slug in data.get("cpu-family", {}):
            if slug not in names:
                problems.append(f"site/capabilities.toml: cpu-family: no device folder {slug!r}")
        for slug in names - set(data.get("cpu-family", {})):
            problems.append(f"site/capabilities.toml: cpu-family: {slug} missing")
    for p in problems:
        print(p)
    print("check: ok" if not problems else f"check: {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
