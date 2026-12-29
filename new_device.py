#!/usr/bin/env python3
"""Start a device folder from TEMPLATE/, with a TODO wherever something is to be filled in.

Run from the repo root:

    python3 new_device.py SLUG --maker MAKER --model "MODEL" --kind KIND --form FORM

It makes SLUG/ (the template's files, with today's date in changelog.md), adds the folder's rows to the top-level
README's device table and menu-map table, and its entries to site/devices.toml and site/processors.toml. Every value
it can't know is a TODO, and check.py reports each TODO left, so `python3 check.py SLUG` lists the work still to do.
A section's TODO line sits under its heading, above the template's guidance: replace both with the device's facts.
Nothing outside the repo is touched, and nothing is overwritten: an existing folder stops it.
"""

import argparse
import datetime
import re
import sys
from pathlib import Path

import check

ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / "TEMPLATE"
SECTION_TODO = "TODO: write this section from the guidance below, then delete this line and the guidance."
GUIDANCE_TODO = {  # template text that must go, and isn't under a heading of its own
    "Rows I9 to I13 are the device's firmware starter": "TODO: delete this paragraph once rows I9 to I13 are filled in.",
    "How to write it (`python3 menumap.py check DEVICE`": "TODO: delete this list once the page is written.",
}


def fill_rows(text: str, values: dict[str, str]) -> str:
    """Table rows of the template (| ID | Item | Value |): the value given, or TODO with the template's hint."""
    def row(m: re.Match) -> str:
        rid, item, hint = m.group(1), m.group(2), m.group(3).strip()
        if rid in values:
            return f"| {rid} | {item} | {values[rid]} |"
        return f"| {rid} | {item} | TODO{': ' + hint if hint else ''} |"
    return re.sub(r"^\| ([A-Z]\d+) \| ([^|]+?) \|([^|]*)\|$", row, text, flags=re.M)


def fill_status(text: str) -> str:
    """The README's Status table (| ID | Part | Status | File |): TODO in the Status cell."""
    def row(m: re.Match) -> str:
        hint = m.group(3).strip()
        return f"| {m.group(1)} | {m.group(2)} | TODO{': ' + hint if hint else ''} |{m.group(4)}|"
    return re.sub(r"^\| (S\d+) \| ([^|]+?) \|([^|]*)\|([^|]*)\|$", row, text, flags=re.M)


def scaffold(name: str, text: str, title: str, model: str, maker: str, today: str) -> str:
    text = re.sub(r"^# DEVICE", f"# {title}", text, count=1, flags=re.M)
    if name == "changelog.md":
        return text.replace("| C1 | 1 Jan 2027 |", f"| C1 | {today} |")
    if name == "README.md":
        text = fill_rows(text, {"I1": maker, "I2": model, "I5": today})
        text = fill_status(text)
    out = []
    for line in text.splitlines():
        for start, todo in GUIDANCE_TODO.items():
            if line.startswith(start):
                out += [todo, ""]
        if "CHIP" in line and line.startswith("#"):
            out.append(line)
            out += ["", "TODO: put the chip's name for CHIP in the heading above (one such section per chip)."]
            continue
        out.append(line)
        if line.startswith(("## ", "### ")) and not (name == "README.md" and line in ("## Status", "## Sources")):
            out += ["", SECTION_TODO]
    return "\n".join(out) + "\n"


def insert_table_row(text: str, prefix: str, make) -> tuple[str, str]:
    """Add a row after the last `| PREFIXn |` row, numbered one past it."""
    rows = list(re.finditer(rf"^\| {prefix}(\d+) \|.*$", text, re.M))
    if not rows:
        sys.exit(f"new_device: README.md has no {prefix} rows")
    rid = f"{prefix}{max(int(m.group(1)) for m in rows) + 1}"
    last = rows[-1]
    return text[:last.end()] + "\n" + make(rid) + text[last.end():], rid


def insert_sorted(text: str, pattern: str, slug: str, block: str) -> str:
    """Put BLOCK before the first entry (matched by PATTERN, group 1 the slug) that sorts after SLUG, else at the end."""
    for m in re.finditer(pattern, text, re.M):
        if m.group(1) > slug:
            return text[:m.start()] + block + text[m.start():]
    return text.rstrip("\n") + "\n" + ("\n" if block.startswith("[") else "") + block.rstrip("\n") + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("slug", help="folder name: lower case, digits and hyphens, e.g. mks-50")
    ap.add_argument("--maker", required=True)
    ap.add_argument("--model", required=True, help="the model name as the maker prints it")
    ap.add_argument("--name", help="the name in the title and the README tables, if not the model (e.g. \"Linn LM-1\")")
    ap.add_argument("--kind", required=True, choices=check.KINDS)
    ap.add_argument("--form", required=True, choices=check.FORMS)
    a = ap.parse_args()
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a.slug):
        sys.exit("new_device: the slug is lower case letters, digits and hyphens")
    dev = ROOT / a.slug
    if dev.exists() or a.slug in check.NOT_DEVICES:
        sys.exit(f"new_device: {a.slug}/ exists already; add to it instead (CONTRIBUTING W2)")
    d0 = datetime.date.today()
    today = f"{d0.day} {d0:%b %Y}"

    title = a.name or a.model
    dev.mkdir()
    for f in sorted(TEMPLATE.glob("*.md")):
        (dev / f.name).write_text(scaffold(f.name, f.read_text(encoding="utf-8"), title, a.model, a.maker, today), encoding="utf-8")
    print(f"new_device: {a.slug}/ made from TEMPLATE/ ({len(list(dev.glob('*.md')))} files), changelog C1 {today}")

    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    text, d = insert_table_row(text, "D", lambda rid: f"| {rid} | [{title}]({a.slug}/) | {a.maker} | TODO | TODO | TODO | TODO | TODO | TODO | {today} |")
    text, mm = insert_table_row(text, "MM", lambda rid: f"| {rid} | [{title}]({a.slug}/menu-map.md) | TODO | TODO |")
    readme.write_text(text, encoding="utf-8")
    print(f"new_device: README.md: rows {d} (device table) and {mm} (menu-map table)")

    dd = ROOT / "site" / "devices.toml"
    line = f'{a.slug} = {{ kind = "{a.kind}", form = "{a.form}" }}\n'
    dd.write_text(insert_sorted(dd.read_text(encoding="utf-8"), r"^([a-z0-9-]+) = \{", a.slug, line), encoding="utf-8")
    print(f"new_device: site/devices.toml: {line.strip()}")

    pt = ROOT / "site" / "processors.toml"
    block = (f"[devices.{a.slug}]\n"
             f'cpu = {{ family = "Not identified", part = "TODO: the CPU, as in hardware.md", rows = [], chips = [] }}\n'
             f'dsp = {{ family = "Not identified", part = "TODO: the DSP or sound chip, as in hardware.md", rows = [], chips = [] }}\n\n')
    pt.write_text(insert_sorted(pt.read_text(encoding="utf-8"), r"^\[devices\.([a-z0-9-]+)\]", a.slug, block), encoding="utf-8")
    print(f"new_device: site/processors.toml: [devices.{a.slug}] (family, part, rows and chips to fill from hardware.md)")

    todo = len(check.todo_problems(dev)) + len(check.todo_lines_for(a.slug))
    print(f"new_device: {todo} TODO marks; `python3 check.py {a.slug}` lists them and everything else still missing")
    return 0


if __name__ == "__main__":
    sys.exit(main())
