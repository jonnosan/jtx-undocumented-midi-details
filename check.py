#!/usr/bin/env python3
"""Check that every device folder follows TEMPLATE/.

Run from the repo root: python3 check.py, or python3 check.py SLUG... for some folders only (the repo-wide checks then
report only what names them). Reads files only. Checks, per device folder:
- no TODO is left in it (new_device.py marks what is to be filled in), nor on its lines of README.md and site/*.toml;
- the seven template files are there;
- each file has the template's ## headings, in the template's order (extra headings are fine);
- README.md has a "Findings as of" row and a "Study level" row (tried on a unit, firmware read or documents only);
- every table row has as many cells as its header, and no row ID is used twice in a file;
- the top-level README's device table links the folder;
- every row of sources.md's "Prior art" table links its project (a "none found" row is exempt);
- in the other files, a paragraph or table row that says "prior art", or names a project from that table as
  owner/repo, links outside the repo directly, and no "reported" tag cites prior art by its sources.md ID;
- every folder has a menu-map.md, which has the template's headings, passes menumap.py's checks (every move leads to a
  state, every written path works, every row has a tag) and is linked from the top-level README;
- README.md has the five firmware-starter rows I9 to I13 (FIRMWARE_ROWS), each with a provenance tag or "not known",
  and a first clause (up to the first ";") of at most FIRST_CLAUSE characters, which the wiki's lead box shows. A
  folder in NOT_YET is excused until it is filled, and is reported once its five rows are all there;
- every folder has an entry in site/devices.toml (kind and form, for the wiki's filters), with a known kind and form;
- site/processors.toml has a [toolchains] entry for every CPU family it names, with an ID, a Ghidra value and links;
- every "measured" tag (in a Tag column, or bracketed in prose) carries its date right after it, as in
  "measured 15 Dec 2026", "measured 11–17 Dec 2026" or "measured 11 and 17 Dec 2026";
- no firmware-like files (binaries, SysEx dumps, disk images) anywhere in the repo;
- every device named in site/capabilities.toml (the wiki's lists) has a folder, and every capability note names a
  row or heading that exists on its page;
- site/processors.toml (the wiki's Processors page) has every device once, with rows that exist in its hardware.md;
- an optional panel.json, or one panel-PART.json per model when a folder covers more than one (the front panel drawn
  on the wiki's overview and menu-map pages), is JSON with device, source, view and controls; its source carries a
  provenance tag (dated if measured); control ids are unique; every control names a row of menu-map.md's Panel table
  or says why not, and every Panel row is drawn (in any of the folder's panels) or listed under not_drawn;
- every folder has a changelog.md: one table (ID, Date, File / section, Change), dates as "25 Dec 2026", newest
  first, each change at most 12 words, every file it names there; and each commit from CHANGELOG_FROM on that changed
  the folder's other files has a row dated that day or later.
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
CHANGELOG = "changelog.md"
CHANGELOG_HEAD = ["ID", "Date", "File / section", "Change"]
CHANGELOG_FROM = "2026-12-25"  # changes from this day on need a row; the folders' earlier history is in git
CHANGELOG_WORDS = 12
NOT_DEVICES = {"TEMPLATE", "site", "ghidra"}  # site/ holds the wiki generator; _site/ (its output) is skipped by the "_" rule
NOT_ALLOWED = {".bin", ".rom", ".img", ".syx", ".mid", ".exe", ".zip", ".iso", ".hex", ".e4b", ".wav", ".aif", ".aiff"}

# The firmware-starter rows of every device README (the wiki's lead box shows the first clause of each)
FIRMWARE_ROWS = [("I9", "Program storage"), ("I10", "Update path"), ("I11", "Tools to start with"), ("I12", "Hazards"),
                 ("I13", "How a custom build gets in")]
FIRST_CLAUSE = 100
# Folders excused from rows I9 to I13 while a roll-out is under way (empty since 28 Dec 2026, when every folder had
# them). A folder put here is reported once its five rows are in.
NOT_YET: set[str] = set()
KINDS = ("synth", "drum machine", "sampler", "sequencer", "fx", "controller", "interface", "other")
FORMS = ("rack", "desktop", "pedal", "keyboard", "keyboard-with-rack-family", "other")
GHIDRA = ("built in", "Ghidra-Rare module", "none")


# Template sections a folder may leave out: Interesting strings is only for a folder whose firmware was read.
OPTIONAL_HEADINGS = {"Interesting strings"}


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


def has_anchor(path: Path, anchor: str) -> bool:
    """Whether a page has a row with this ID, or a heading with exactly this text."""
    text = path.read_text(encoding="utf-8")
    return bool(re.search(rf"^\| {re.escape(anchor)} \|", text, re.M) or re.search(rf"^#+ {re.escape(anchor)}\s*$", text, re.M))


def list_problems(name: str, data: dict, names: set[str]) -> list[str]:
    """What is wrong in one of site/lists/*.toml (the wiki's cross-device tables)."""
    found, keys = [], [c["key"] for c in data["columns"]]
    for i, r in enumerate(data["rows"], 1):
        where = f"site/lists/{name}: row {i} ({r.get('device')})"
        if r.get("device") not in names:
            found.append(f"{where}: no such device folder")
        elif not (ROOT / r["device"] / r["file"]).exists() or not has_anchor(ROOT / r["device"] / r["file"], r["anchor"]):
            found.append(f"{where}: no row or heading {r['anchor']!r} in {r['device']}/{r['file']}")
        found += [f"{where}: no {k!r}" for k in keys if k not in r]
    return found


def processor_problems(data: dict, names: set[str]) -> list[str]:
    """What is wrong in site/processors.toml, the data of the wiki's Processors page."""
    where, found, used = "site/processors.toml", [], set()
    listed, emulators = data.get("devices", {}), data.get("emulators", {})
    found += [f"{where}: no device folder {s!r}" for s in sorted(set(listed) - names)]
    found += [f"{where}: {s} missing" for s in sorted(names - set(listed))]
    for slug in sorted(set(listed) & names):
        text = (ROOT / slug / "hardware.md").read_text(encoding="utf-8")
        for col in ("cpu", "dsp"):
            c = listed[slug].get(col)
            if not c or not c.get("family"):
                found.append(f"{where}: {slug}: no {col} family")
                continue
            used |= set(c["chips"])
            found += [f"{where}: {slug}.{col}: no row {r!r} in {slug}/hardware.md" for r in c["rows"]
                      if not re.search(rf"^\| {re.escape(r)} \|", text, re.M)]
            found += [f"{where}: {slug}.{col}: no [emulators] entry {k!r}" for k in c["chips"] if k not in emulators]
    found += [f"{where}: emulators: {k} is on no device" for k in emulators if k not in used]
    for k, em in emulators.items():
        found += [f"{where}: emulators: {k}: name, match, status, scope or https url missing" for e in em["found"]
                  if not (all(e.get(x) for x in ("name", "match", "status", "scope")) and e.get("url", "").startswith("https://"))]
    return found


TAGGED = re.compile(r"[\[(][^\])]*?\b(?:documented|code|measured|reported|inferred)\b")


def first_clause(value: str) -> str:
    """The part of a row's value the wiki's lead box shows: up to the first ';', without links' targets or tags."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", value)
    text = re.split(r"(?<!\\);", text, maxsplit=1)[0]
    text = re.sub(r"\s*[\[(][^\])]*?\b(?:documented|code|measured|reported|inferred)\b[^\])]*[\])]", "", text)
    return re.sub(r"[*`]", "", text).strip(" ,.")


def firmware_row_problems(readme: Path) -> list[str]:
    """Rows I9 to I13: there, under their names, not empty, tagged (or "not known"), with a short first clause."""
    text, found = readme.read_text(encoding="utf-8"), []
    rel = readme.relative_to(ROOT)
    for rid, name in FIRMWARE_ROWS:
        m = re.search(rf"^\| {rid} \| ([^|]+?) \|(.*)\|\s*$", text, re.M)
        if not m:
            found.append(f"{rel}: no row {rid} '{name}'")
            continue
        if m.group(1) != name:
            found.append(f"{rel}: row {rid} must be named '{name}', not '{m.group(1)}'")
        value = m.group(2).strip()
        if not value:
            found.append(f"{rel}: row {rid} '{name}' is empty (write \"not known\" if nothing is)")
        elif not (TAGGED.search(value) or value.lower().startswith("not known")):
            found.append(f"{rel}: row {rid} '{name}' has no provenance tag (or \"not known\")")
        elif len(first_clause(value)) > FIRST_CLAUSE:
            found.append(f"{rel}: row {rid}: first clause over {FIRST_CLAUSE} characters (the lead box shows it; end it with ';')")
    return found


def device_data_problems(data: dict, names: set[str]) -> list[str]:
    """What is wrong in site/devices.toml, the kind and form of each device."""
    where = "site/devices.toml"
    found = [f"{where}: no device folder {s!r}" for s in sorted(set(data) - names)]
    found += [f"{where}: {s} missing" for s in sorted(names - set(data))]
    for slug, d in sorted(data.items()):
        if d.get("kind") not in KINDS:
            found.append(f"{where}: {slug}: kind must be one of {', '.join(KINDS)}")
        if d.get("form") not in FORMS:
            found.append(f"{where}: {slug}: form must be one of {', '.join(FORMS)}")
    return found


def toolchain_problems(data: dict) -> list[str]:
    """site/processors.toml's [toolchains]: one per CPU family, each with an ID, a Ghidra value and a link on every entry."""
    where, tc = "site/processors.toml", data.get("toolchains", {})
    families = {d["cpu"]["family"] for d in data.get("devices", {}).values()} - {"Not identified"}
    found = [f"{where}: toolchains: no entry for CPU family {f!r}" for f in sorted(families - set(tc))]
    found += [f"{where}: toolchains: {f!r} is the CPU family of no device" for f in sorted(set(tc) - families)]
    ids = [t.get("id") for t in tc.values()]
    found += [f"{where}: toolchains: ID {i} used twice" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for f, t in tc.items():
        if not re.fullmatch(r"P\d+", t.get("id", "")):
            found.append(f"{where}: toolchains.{f}: no id (P1, P2…)")
        if t.get("ghidra") not in GHIDRA:
            found.append(f"{where}: toolchains.{f}: ghidra must be one of {', '.join(GHIDRA)}")
        if not t.get("ghidra_how") or not t.get("ghidra_url", "").startswith("http"):
            found.append(f"{where}: toolchains.{f}: ghidra_how or ghidra_url missing")
        for col in ("disassemblers", "compilers", "emulators"):
            if col not in t:
                found.append(f"{where}: toolchains.{f}: no {col} list (empty if none was found)")
            found += [f"{where}: toolchains.{f}.{col}: an entry without a name or a link" for e in t.get(col, [])
                      if not (e.get("name") and e.get("url", "").startswith("http"))]
    return found


MONTH = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
DATED = re.compile(rf"measured \d{{1,2}}(?: (?:{MONTH}))?(?:(?:–| and |, )\d{{1,2}}(?: (?:{MONTH}))?)* (?:{MONTH}) 20\d\d")
TAG_COLUMNS = {"tag", "tags", "conf.", "provenance", "confidence"}


def tag_spots(path: Path) -> list[tuple[int, str | None, str]]:
    """(line, row ID or None, text) of every provenance-tag spot: a cell of a tag column, or a bracket in prose that
    holds a tag. The wiki reads study status and row tags from these, so this is the one parser."""
    found, head, in_code = [], None, False
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith("```"):
            in_code = not in_code
        if in_code or line.startswith("```"):
            continue
        if line.startswith("|"):
            cells = split_row(line)
            if head is None:
                head = [h.lower().strip("* ") for h in cells]
                continue
            if re.match(r"^\|[\s:|-]+\|?$", line):
                continue
            row = cells[0] if head and head[0] == "id" else None
            found += [(n, row, c) for i, c in enumerate(cells) if i < len(head) and head[i] in TAG_COLUMNS]
        else:
            head = None
            found += [(n, None, t) for t in
                      re.findall(r"[\[(]((?:[a-z]+[;,] )*(?:documented|code|measured|reported|inferred)\b[^\])]*)", line)]
    return found


def split_row(line: str) -> list[str]:
    """A table row's cells. A pipe written \\| is text, not a cell border (as on GitHub)."""
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().removeprefix("|").removesuffix("|"))]


def table_problems(path: Path) -> list[str]:
    """Rows with more or fewer cells than their header, and row IDs used twice in one file."""
    found, head, ids, in_code = [], None, {}, False
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith("```"):
            in_code = not in_code
        if in_code or not line.startswith("|"):
            head = None
            continue
        row = split_row(line)
        if head is None:
            head = row
            continue
        if re.match(r"^\|[\s:|-]+\|?$", line):
            continue
        if len(row) != len(head):
            found.append(f"line {n}: {len(row)} cells under a header of {len(head)}")
        if head[0] == "ID" and re.fullmatch(r"[A-Za-z]{1,3}\d+[a-z]?", row[0]):
            if row[0] in ids:
                found.append(f"line {n}: row ID {row[0]} already used on line {ids[row[0]]}")
            ids[row[0]] = n
    return found



TAG_WORD = re.compile(r"\b(documented|code|measured|reported|inferred)\b")
TAG_LINE = re.compile(r"^All rows: (documented|code|measured|reported|inferred)\b")
UNTAGGED_EXEMPT_FILES = {"README.md", "sources.md", "changelog.md"}
UNTAGGED_EXEMPT_COL2 = {"question", "document", "link", "project", "file", "source"}


def untagged_tables(path: Path) -> list[str]:
    """Every fact table carries its provenance (CONTRIBUTING N2): a tag column, a tag in every row, or one line
    `All rows: TAG (source), unless a row says otherwise.` in the two lines above it. A README's index tables,
    sources, changelogs, and tables of questions, documents or links are not fact tables."""
    if path.name in UNTAGGED_EXEMPT_FILES:
        return []
    out, lines, i, in_code = [], path.read_text(encoding="utf-8").splitlines(), 0, False
    while i < len(lines):
        if lines[i].startswith("```"):
            in_code = not in_code
        if not in_code and lines[i].startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|?$", lines[i + 1]):
            head = [h.lower().strip("* ") for h in split_row(lines[i])]
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            rows = lines[i + 2:j]
            above = [l for l in lines[max(0, i - 4):i] if l.strip()][-2:]
            if not (TAG_COLUMNS & set(head) or (len(head) > 1 and head[1] in UNTAGGED_EXEMPT_COL2)
                    or any(TAG_LINE.match(l) for l in above) or all(TAG_WORD.search(r) for r in rows)):
                bare = sum(1 for r in rows if not TAG_WORD.search(r))
                out.append(f"line {i + 1}: table has no provenance ({bare} rows untagged): add a Tag column, "
                           "a tag in each row, or an 'All rows: TAG (source)' line above it")
            i = j
            continue
        i += 1
    return out


def changelog_problems(dev: Path) -> list[str]:
    """changelog.md: the table's shape, its dates newest first, short entries, real files, and a row for each change."""
    import subprocess
    from datetime import date, datetime
    f = dev / CHANGELOG
    rel = f.relative_to(ROOT)
    if not f.exists():
        return [f"{rel}: missing (one table: {', '.join(CHANGELOG_HEAD)})"]
    lines = [ln for ln in f.read_text(encoding="utf-8").splitlines() if ln.startswith("|")]
    if not lines or split_row(lines[0]) != CHANGELOG_HEAD:
        return [f"{rel}: the table's header must be {' | '.join(CHANGELOG_HEAD)}"]
    found, days = [], []
    for line in lines[2:]:
        row = split_row(line)
        if len(row) != 4:
            continue  # table_problems reports it
        rid, day, where, what = row
        try:
            d = datetime.strptime(day, "%d %b %Y").date()
        except ValueError:
            found.append(f"{rel}: {rid}: date {day!r} is not like 25 Dec 2026")
            continue
        if days and d > days[-1]:
            found.append(f"{rel}: {rid}: newest first, please ({day} is under an older row)")
        days.append(d)
        if len(what.split()) > CHANGELOG_WORDS:
            found.append(f"{rel}: {rid}: change over {CHANGELOG_WORDS} words")
        for name in re.findall(r"\(([\w.-]+\.md)(?:#[^)]*)?\)", where):
            if not (dev / name).exists():
                found.append(f"{rel}: {rid}: no file {name}")
    if not days:
        return found + [f"{rel}: no rows"]
    try:
        log = subprocess.run(["git", "log", f"--since={CHANGELOG_FROM}T00:00", "--format=%ad", "--date=short", "--",
                              str(dev), f":(exclude){f}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return found
    changed = [date.fromisoformat(x) for x in log.split()]
    try:  # files changed but not yet committed count as changed today
        dirty = subprocess.run(["git", "status", "--porcelain", "--", str(dev), f":(exclude){f}"], cwd=ROOT,
                               capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        dirty = ""
    if dirty:
        changed.append(date.today())
    changed = [x for x in changed if x >= date.fromisoformat(CHANGELOG_FROM)]
    if changed and max(changed) > days[0]:
        found.append(f"{rel}: the folder changed on {max(changed):%d %b %Y}, after its newest row ({days[0]:%d %b %Y})")
    return found


STUDY = ("tried on a unit", "firmware read", "documents only")
PANEL_KINDS = {"key": "box", "slider": "box", "switch": "box", "screen": "box", "knob": "round", "wheel": "round",
               "led": "round", "socket": "round"}


def panel_problems(dev: Path) -> list[str]:
    """The optional panel drawings the wiki draws on the overview and menu-map pages: panel.json, or one
    panel-PART.json per model when a folder covers more than one. Each: its shape, a source with a provenance tag
    (dated if measured), unique control ids, each control tied to a row of the menu map's Panel table (or saying why
    not). Across the folder's panels, each Panel row drawn or listed under not_drawn with its reason."""
    import json
    files = sorted(dev.glob("panel.json")) + sorted(dev.glob("panel-*.json"))
    if not files:
        return []
    mm = dev / MENU_MAP
    panel = mm.read_text(encoding="utf-8").partition("\n## Panel\n")[2].partition("\n## ")[0] if mm.exists() else ""
    rows = set(re.findall(r"^\| ([A-Z]{1,3}\d+[a-z]?) \|", panel, re.M))
    out, drawn, not_drawn = [], set(), {}
    if (dev / "panel.json").exists() and len(files) > 1:
        out.append(f"{dev.name}: panel.json and panel-PART.json together; use one or the other")
    for f in files:
        rel = f.relative_to(ROOT)
        if f.name != "panel.json" and not re.fullmatch(r"panel-[a-z0-9]+\.json", f.name):
            out.append(f"{rel}: name it panel.json or panel-PART.json (lower case)")
        try:
            p = json.loads(f.read_text(encoding="utf-8"))
        except ValueError as e:
            out.append(f"{rel}: not JSON ({e})")
            continue
        missing = [f"{rel}: no {k!r}" for k in ("device", "source", "view", "controls") if k not in p]
        if missing:
            out += missing
            continue
        if not TAG_WORD.search(p["source"]):
            out.append(f"{rel}: source has no provenance tag (documented, code, measured, reported, inferred)")
        elif "measured" in p["source"] and not DATED.search(p["source"]):
            out.append(f"{rel}: source says measured without its date")
        if not (isinstance(p["view"], list) and len(p["view"]) == 4):
            out.append(f"{rel}: view must be [x, y, width, height]")
        ids = set()
        for n, c in enumerate(p["controls"], 1):
            cid = c.get("id") or f"#{n}"
            if c.get("id") in ids:
                out.append(f"{rel}: control id {cid} used twice")
            ids.add(c.get("id"))
            shape = PANEL_KINDS.get(c.get("kind"))
            if not shape:
                out.append(f"{rel}: {cid}: kind must be one of {', '.join(PANEL_KINDS)}")
            elif any(k not in c for k in (("x", "y", "w", "h") if shape == "box" else ("cx", "cy", "r"))):
                out.append(f"{rel}: {cid}: a {c['kind']} needs " + ("x, y, w, h" if shape == "box" else "cx, cy, r"))
            if not c.get("label"):
                out.append(f"{rel}: {cid}: no label")
            if c.get("row"):
                drawn.add(c["row"])
                if c["row"] not in rows:
                    out.append(f"{rel}: {cid}: row {c['row']} is not in {MENU_MAP}'s Panel table")
            elif not c.get("why"):
                out.append(f"{rel}: {cid}: no row of the Panel table, and no 'why'")
        not_drawn.update(p.get("not_drawn", {}))
    where = files[0].relative_to(ROOT) if len(files) == 1 else f"{dev.name}/panel-*.json"
    out += [f"{where}: Panel row {r} is not drawn: give a control its row, or list it under not_drawn with the reason"
            for r in sorted(rows - drawn - set(not_drawn))]
    out += [f"{where}: not_drawn {r}: no such Panel row" for r in sorted(set(not_drawn) - rows)]
    return out
TODO = re.compile(r"\bTODO\b")
TODO_FILES = ("README.md", "site/devices.toml", "site/processors.toml")


def todo_problems(dev: Path) -> list[str]:
    """Every TODO left in a device folder (new_device.py puts one wherever something is to be filled in)."""
    return [f"{f.relative_to(ROOT)}:{n}: {line.strip()[:110]}" for f in sorted(dev.glob("*.md"))
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1) if TODO.search(line)]


def todo_lines_for(slug: str | None = None) -> list[str]:
    """TODOs in the top-level README and the site data: all of them, or those on lines that name SLUG
    (a [devices.SLUG] block in processors.toml counts as naming it)."""
    out = []
    for rel in TODO_FILES:
        f, block = ROOT / rel, None
        if not f.exists():
            continue
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            m = re.match(r"^\[devices\.([a-z0-9-]+)\]", line)
            if m or line.startswith("["):
                block = m.group(1) if m else None
            if TODO.search(line) and (slug is None or re.search(rf"\b{re.escape(slug)}\b", line) or block == slug):
                out.append(f"{rel}:{n}: {line.strip()[:110]}")
    return out


def study_level(readme: Path) -> str | None:
    """README.md's 'Study level' row: how far the device was studied."""
    m = re.search(r"^\| I6 \| Study level \| ([^|]+?) \|", readme.read_text(encoding="utf-8"), re.M)
    return m.group(1) if m else None


def undated_measured(path: Path) -> list[str]:
    """Every 'measured' tag without its date right after it."""
    problems = []
    for n, _, spot in tag_spots(path):
        for m in re.finditer(r"(?<!not )\bmeasured\b", spot):
            if not DATED.match(spot, m.start()):
                problems.append(f"{path.parent.name}/{path.name}:{n}: 'measured' without its date "
                                f"(write 'measured 15 Dec 2026'): {spot[m.start():m.start() + 40]!r}")
    return problems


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


LABEL_KINDS = ("function", "table", "data", "ram", "io")
J_ROWS = ("J1", "J2", "J3", "J4", "J5", "J6")


def ghidra_kit_problems(dev: Path) -> list[str]:
    """The optional Ghidra kit (ghidra/README.md): rows J1-J6 under "## Ghidra quick start" in boot-and-firmware.md,
    and one labels file per program: ghidra-labels.csv, or ghidra-labels-PART.csv when the firmware is more than one
    image (each loads into its own Ghidra program). Each needs the other; the CSVs hold addresses and our names only."""
    import csv
    out = []
    bf = dev / "boot-and-firmware.md"
    text = bf.read_text(encoding="utf-8") if bf.exists() else ""
    sec = text.partition("\n## Ghidra quick start\n")[2].partition("\n## ")[0]
    files = sorted(dev.glob("ghidra-labels*.csv"))
    if not sec and not files:
        return out
    if sec:
        for rid in J_ROWS:
            if not re.search(rf"^\| {rid} \|", sec, re.M):
                out.append(f"{bf.relative_to(ROOT)}: Ghidra quick start has no row {rid}")
        if not files:
            out.append(f"{dev.name}: a Ghidra quick start but no ghidra-labels*.csv")
        for f in files:
            if f.name not in sec:
                out.append(f"{bf.relative_to(ROOT)}: Ghidra quick start doesn't link {f.name}")
    elif files:
        out.append(f"{dev.name}: ghidra-labels*.csv but no '## Ghidra quick start' in boot-and-firmware.md")
    for labels in files:
        if not re.fullmatch(r"ghidra-labels(-[a-z0-9]+)?\.csv", labels.name):
            out.append(f"{labels.relative_to(ROOT)}: name it ghidra-labels.csv or ghidra-labels-PART.csv (lower case)")
        rows = list(csv.reader(labels.read_text(encoding="utf-8").splitlines()))
        if not rows or [c.strip() for c in rows[0]] != ["address", "name", "kind", "note"]:
            out.append(f"{labels.relative_to(ROOT)}: first line must be address,name,kind,note")
        seen = set()
        for n, r in enumerate(rows[1:], 2):
            if not r or r[0].startswith("#"):
                continue
            if len(r) != 4:
                out.append(f"{labels.relative_to(ROOT)}:{n}: needs 4 columns")
                continue
            a, name, kind, note = (c.strip() for c in r)
            if not re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*::)?(0x)?[0-9A-Fa-f]+", a):
                out.append(f"{labels.relative_to(ROOT)}:{n}: address {a!r} is not hex (or space::hex)")
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
                out.append(f"{labels.relative_to(ROOT)}:{n}: name {name!r}: letters, digits, underscores")
            if kind not in LABEL_KINDS:
                out.append(f"{labels.relative_to(ROOT)}:{n}: kind {kind!r} not one of {', '.join(LABEL_KINDS)}")
            if len(note) > 80:
                out.append(f"{labels.relative_to(ROOT)}:{n}: note over 80 characters")
            key = a.lower().replace("0x", "")
            if key in seen:
                out.append(f"{labels.relative_to(ROOT)}:{n}: address {a} listed twice")
            seen.add(key)
    return out

def main(argv: list[str]) -> int:
    problems = []
    top = (ROOT / "README.md").read_text(encoding="utf-8")
    devices = sorted(p for p in ROOT.iterdir()
                     if p.is_dir() and not p.name.startswith((".", "__", "_")) and p.name not in NOT_DEVICES)
    only = set(argv)
    unknown = only - {d.name for d in devices}
    if unknown:
        print(f"check: no device folder {', '.join(sorted(unknown))}")
        return 2
    for dev in devices:
        if only and dev.name not in only:
            continue
        problems += todo_problems(dev)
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
            want = [h for h in headings(TEMPLATE / name) if h not in OPTIONAL_HEADINGS]
            if name == "hardware.md" and "```mermaid" not in f.read_text(encoding="utf-8").partition("\n## Block diagrams\n")[2].partition("\n## ")[0]:
                problems.append(f"{f.relative_to(ROOT)}: no Mermaid diagram under Block diagrams")
            if not in_order(want, headings(f)):
                problems.append(f"{dev.name}/{name}: needs headings {want} in that order")
        readme = dev / "README.md"
        if readme.exists() and "Findings as of" not in readme.read_text(encoding="utf-8"):
            problems.append(f"{dev.name}/README.md: no 'Findings as of' row")
        if readme.exists() and study_level(readme) not in STUDY:
            problems.append(f"{dev.name}/README.md: row I6 'Study level' must be one of {', '.join(STUDY)}")
        if readme.exists():
            rows = firmware_row_problems(readme)
            if dev.name not in NOT_YET:
                problems += rows
            elif not rows:
                problems.append(f"check.py: {dev.name} has rows I9 to I13 now; take it out of NOT_YET")
        if (dev / "sources.md").exists():
            problems += link_problems(dev)
        for f in sorted(dev.glob("*.md")):
            problems += undated_measured(f)
            problems += [f"{f.relative_to(ROOT)}: {p}" for p in table_problems(f)]
            problems += [f"{f.relative_to(ROOT)}: {p}" for p in untagged_tables(f)]
        problems += changelog_problems(dev)
        problems += ghidra_kit_problems(dev)
        problems += panel_problems(dev)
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
        for key, cap in data.get("capabilities", {}).items():
            notes = cap.get("notes", {})
            for slug in cap.get("devices", []):
                n = notes.get(slug)
                if n is None:
                    problems.append(f"site/capabilities.toml: {key}: {slug} has no note")
                    continue
                f = ROOT / slug / n["file"]
                if not f.exists():
                    problems.append(f"site/capabilities.toml: {key}.notes.{slug}: no file {slug}/{n['file']}")
                    continue
                a = n["anchor"]
                if not has_anchor(f, a):
                    problems.append(f"site/capabilities.toml: {key}.notes.{slug}: no row or heading {a!r} in {slug}/{n['file']}")
                if len(n["note"].split()) > 12:
                    problems.append(f"site/capabilities.toml: {key}.notes.{slug}: note over 12 words")
            for slug in set(notes) - set(cap.get("devices", [])):
                problems.append(f"site/capabilities.toml: {key}.notes.{slug}: not in the devices list")
        for pr in data.get("patched-firmware", {}).get("projects", []):
            label = pr.get("name", "?")
            for key in ("name", "device", "version"):
                if not pr.get(key):
                    problems.append(f"site/capabilities.toml: patched-firmware {label}: no {key}")
            if pr.get("device") and pr["device"] not in names:
                problems.append(f"site/capabilities.toml: patched-firmware {label}: no device folder {pr['device']!r}")
            if pr.get("page") and not (ROOT / pr["page"]).exists():
                problems.append(f"site/capabilities.toml: patched-firmware {label}: no file {pr['page']}")
            if not pr.get("page") and not pr.get("summary"):
                problems.append(f"site/capabilities.toml: patched-firmware {label}: needs a page or a summary")
        for slug in data.get("aliases", {}):
            if slug not in names:
                problems.append(f"site/capabilities.toml: aliases: no device folder {slug!r}")
    procs = ROOT / "site" / "processors.toml"
    if procs.exists():
        import tomllib
        problems += processor_problems(tomllib.loads(procs.read_text(encoding="utf-8")), {d.name for d in devices})
        problems += toolchain_problems(tomllib.loads(procs.read_text(encoding="utf-8")))
    import tomllib
    dd = ROOT / "site" / "devices.toml"
    if dd.exists():
        problems += device_data_problems(tomllib.loads(dd.read_text(encoding="utf-8")), {d.name for d in devices})
    else:
        problems.append("site/devices.toml: missing (kind and form of every device)")
    problems += [f"check.py: NOT_YET names {s!r}, which is no device folder" for s in sorted(NOT_YET - {d.name for d in devices})]
    for f in sorted((ROOT / "site" / "lists").glob("*.toml")):
        import tomllib
        problems += list_problems(f.name, tomllib.loads(f.read_text(encoding="utf-8")), {d.name for d in devices})
    if only:  # the repo-wide checks' findings, only where they name a folder being checked
        mine = re.compile(r"\b(?:" + "|".join(re.escape(s) for s in sorted(only)) + r")\b")
        problems = [p for p in problems if mine.search(p)]
        problems += [p for s in sorted(only) for p in todo_lines_for(s)]
    else:
        problems += todo_lines_for()
    for p in problems:
        print(p)
    todo = sum(1 for p in problems if TODO.search(p))
    print("check: ok" if not problems else f"check: {len(problems)} problems" + (f" ({todo} TODO)" if todo else ""))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
