# /// script
# requires-python = ">=3.11"
# dependencies = ["markdown>=3.5", "pagefind[extended]>=1.1", "pillow>=10.1"]
# ///
"""Build the jamtronix wiki (https://wiki.jamtronix.com) from this repo.

    uv run site/build.py              # build into _site/
    uv run site/build.py --serve      # build, then serve _site/ on http://localhost:8000
    uv run site/build.py --publish    # build, then push _site/ to the Pages repo (needs push access)

Every page is generated from the Markdown in this repo: one page per device (its nine files as sections), the
extra pages a device folder holds, the top-level essays, a page per maker and per capability (site/capabilities.toml),
plus llms.txt, sitemap.xml, JSON data and a Pagefind search index. Nothing here is edited by hand on the site.
"""

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
import tomllib
import urllib.parse
from datetime import date
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_site"
SITE = "https://wiki.jamtronix.com"
REPO = "https://github.com/jonnosan/jtx-undocumented-midi-details"
PAGES_REPO = "jonnosan/jamtronix-wiki"
TITLE = "jamtronix wiki"
TAGLINE = "Starting points for custom firmware on vintage synths, drum machines, samplers and effects"
# Cloudflare Web Analytics, for wiki.jamtronix.com only. The token is public by design (it is in every page). What it
# does is told to visitors in the footer and in site/about.md, "Privacy": change those with it.
ANALYTICS = ("<script type=\"module\" src=\"https://static.cloudflareinsights.com/beacon.min.js\" "
             "data-cf-beacon='{\"token\": \"187116da799c4072a3709d70a4f1ec6e\"}'></script>")
SECTIONS = [("README.md", "overview", "Overview"), ("midi-documented.md", "midi-documented", "Documented MIDI"),
            ("midi-undocumented.md", "midi-undocumented", "Undocumented MIDI"), ("hardware.md", "hardware", "Hardware"),
            ("boot-and-firmware.md", "boot-and-firmware", "Boot and firmware"),
            ("file-formats.md", "file-formats", "File formats"), ("menu-map.md", "menu-map", "Menu map"),
            ("sources.md", "sources", "Sources"), ("changelog.md", "changes", "Changes")]
SECTION_ABOUT = {"overview": "what the device is, the firmware studied, the state of each part",
                 "midi-documented": "the maker's MIDI documents restated, and where the unit differs",
                 "midi-undocumented": "what the firmware accepts or sends beyond the documents",
                 "hardware": "specifications, chips, memory map",
                 "boot-and-firmware": "flash layout, boot, power-on keys, update and recovery",
                 "file-formats": "files and data the device stores or exchanges",
                 "menu-map": "every panel state and the moves between them",
                 "sources": "documents, firmware builds read, prior art",
                 "changes": "what changed in these pages, by date"}
TITLES = {}   # site URL (with a section anchor for device files) -> readable name, filled by build()
TAGS = ["documented", "code", "measured", "reported", "inferred"]
TAG_COLUMNS = {"tag", "tags", "conf.", "provenance"}

sys.path.insert(0, str(ROOT))
import check  # noqa: E402  (the repo's own tag parser)
import menumap  # noqa: E402  (the repo's own menu-map reader)


# ---------- helpers ----------

def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout.strip()


def last_change(*paths):
    out = git("log", "-1", "--format=%ad|%h", "--date=short", "--", *[str(p.relative_to(ROOT)) for p in paths])
    return tuple(out.split("|")) if out else (date.today().isoformat(), "uncommitted")


def nice_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b %Y')}"


def slugify(text):
    """GitHub's heading anchors: lower case, punctuation dropped, each space a hyphen."""
    text = re.sub(r"<[^>]+>", "", text).lower()
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def section_url(slug, fname, sec):
    return f"/{slug}/" if fname == "README.md" else f"/{slug}/{sec}/"


def full_name(d):
    """'Alesis SR18', but 'Yamaha QY70' rather than 'Yamaha Yamaha QY70' when the name already carries the maker."""
    return d["name"] if d["name"].lower().startswith(d["maker"].lower()) else f"{d['maker']} {d['name']}"


def clip(text, n):
    """At most n characters, cut at a word boundary, with an ellipsis when cut."""
    if len(text) <= n:
        return text
    return text[:n].rsplit(" ", 1)[0].rstrip(",;:(") + "…"


def tab_name(d, heading, j):
    """A short tab label: the section name, or a page's title before its colon (after it, if that is the device)."""
    if j == 0:
        return "Overview"
    head, _, rest = heading.partition(":")
    if rest and head.strip().lower() == d["name"].lower():
        rest = rest.strip()
        return rest[0].upper() + rest[1:]
    return head.strip()


def page_title_of(title, name, i):
    return title if not i else f"{title}: {name}"


def cite(title, url, modified, commit):
    return f"{title}. {TITLE}, {SITE}{url} (last changed {nice_date(modified)}, {commit}). CC0."


def maker_slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


cells = check.split_row
PIPE = "\ue000"   # stands for a literal | in a table cell while Markdown is converted


def strip_md(text):
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return re.sub(r"[*`]", "", text).strip()


# ---------- what the tags say ----------

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
STUDY_KEYS = dict(zip(check.STUDY, ("unit", "firmware", "documents")))
STATUS = {"unit": ("●", "tried on a unit"), "firmware": ("◐", "firmware read"), "documents": ("○", "documents only")}
# the home page's "Find a device" groups: (label, [devices.toml values]). The /devices/ filter value of a group is its one
# value, or for several values the label's slug (rows carry both their own value and their group's)
HUB_KINDS = [("Samplers", ["sampler"]), ("Synths", ["synth"]), ("Drum machines", ["drum machine"]), ("Effects", ["fx"]),
             ("Sequencers", ["sequencer"]), ("Interfaces and other", ["interface", "other", "controller"])]
HUB_FORMS = [("Rack", ["rack"]), ("Desktop", ["desktop"]), ("Keyboard", ["keyboard", "keyboard-with-rack-family"]), ("Pedal", ["pedal"])]


def hub_value(label, values):
    return slugify(label if len(values) > 1 else values[0])


HUB_KIND_OF = {v: hub_value(g, ms) for g, ms in HUB_KINDS for v in ms}
HUB_FORM_OF = {v: hub_value(g, ms) for g, ms in HUB_FORMS for v in ms}
HUB_CAPS = ["remote-panel", "service-mode", "field-update", "alternative-firmware"]   # the capabilities named on the home page


def measured_days(spot):
    """The dates in a spot's 'measured …' tags, as ISO strings."""
    days = []
    for m in check.DATED.finditer(spot):
        body = m.group(0)[len("measured "):]
        year = int(body[-4:])
        pending = []
        for day, mon in re.findall(rf"(\d{{1,2}})(?! 20\d\d)(?: ({'|'.join(MONTHS)}))?", body[:-5]):
            pending.append(int(day))
            if mon:
                days += [date(year, MONTHS.index(mon) + 1, d).isoformat() for d in pending]
                pending = []
        mon = re.search(rf"({'|'.join(MONTHS)}) 20\d\d$", body).group(1)
        days += [date(year, MONTHS.index(mon) + 1, d).isoformat() for d in pending]
    return days


def study(folder):
    """How far a device was studied: the 'Study level' row of its README, and for one tried on a unit the first and
    last day of its dated 'measured' tags. Returns (key, first day, last day)."""
    key = STUDY_KEYS[check.study_level(folder / "README.md")]
    days = [d for f in folder.glob("*.md") for _, _, spot in check.tag_spots(f) for d in measured_days(spot)]
    return (key, min(days), max(days)) if key == "unit" and days else (key, None, None)


def span(first, last):
    a, b = date.fromisoformat(first), date.fromisoformat(last)
    if a == b:
        return nice_date(first)
    if (a.year, a.month) == (b.year, b.month):
        return f"{a.day}–{b.day} {b.strftime('%b %Y')}"
    return f"{a.day} {a.strftime('%b')} – {nice_date(last)}"


def row_tag(path, anchor):
    """The provenance tag of the row with this ID, as the page gives it (empty for a heading)."""
    return "; ".join(strip_md(t) for _, row, t in check.tag_spots(path) if row == anchor)


def readme_value(text, rid):
    """The value cell of row rid of a device README's first table, as Markdown ('' if it has none)."""
    m = re.search(rf"^\| {rid} \| [^|]+ \| (.*?) \|\s*$", text, re.M)
    return m.group(1).strip() if m else ""


def release_year(i7):
    """The year a device came out, from README row I7: its first year, skipping a model name such as 'Prophet 2000 1985';
    a range such as '1999-2000' gives its first year."""
    text = re.sub(r"\]\([^)]*\)", "]", i7)
    for m in re.finditer(r"(?<![\w/-])(19[5-9]\d|20[0-2]\d)(?![\w/]|-(?!(?:19[5-9]\d|20[0-2]\d)\b))", text):
        if not re.match(r" (?:19[5-9]\d|20[0-2]\d)\b", text[m.end():]):
            return int(m.group(1))
    return None


# ---------- the top-level README's device table ----------

def devices_from_readme():
    rows, head = [], None
    for line in (ROOT / "README.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("| ID | Device |"):
            head = cells(line)
        elif head and re.match(r"\| D\d+ ", line):
            c = dict(zip(head, cells(line)))
            m = re.search(r"\[([^\]]+)\]\(([^)/]+)/\)", c["Device"])
            rows.append({"id": c["ID"], "slug": m.group(2), "name": m.group(1), "maker": strip_md(c["Maker"]),
                         "cpu": strip_md(c["CPU"]), "firmware": strip_md(c["Firmware studied"]),
                         "documented": strip_md(c["Documented MIDI"]),
                         "undocumented": strip_md(c["Undocumented found"]),
                         "memory_map": strip_md(c["Memory map"]), "boot": strip_md(c["Boot / update"])})
        elif head and not line.startswith("|"):
            head = None if rows else head
    return rows


# ---------- Markdown → HTML, with row anchors, tag pills and link rewriting ----------

def pill(word):
    return f'<span class="t t-{word}">{word}</span>'


def pills(text):
    return re.sub(r"\b(" + "|".join(TAGS) + r")\b", lambda m: pill(m.group(1)), text)


def prepare(md_text, anchor_prefix):
    """Mark up tables before Markdown conversion: an anchor on each ID cell, pills in tag columns and in
    bracketed tags such as '(documented)'."""
    out, prose, head, in_code = [], [], None, False

    def flush():   # prose goes through in one piece, as a bracketed tag can run over a line end
        if prose:
            out.append(bracket_pills("\n".join(prose)))
            prose.clear()

    for line in md_text.splitlines():
        if line.startswith(("|", "```")):
            flush()
        if line.startswith("```"):
            in_code = not in_code
        if in_code or line.startswith("```"):
            head = None
            out.append(line)
            continue
        if line.startswith("|") and head is None:
            head = [h.lower() for h in cells(line)]
            out.append(line.replace("\\|", PIPE))
            continue
        if line.startswith("|") and head is not None:
            if re.match(r"^\|[\s:|-]+\|?$", line):
                out.append(line)
                continue
            c = cells(line)
            if head and head[0] == "id" and c and re.fullmatch(r"[A-Za-z]{1,3}\d+[a-z]?", c[0]):
                aid = f"{anchor_prefix}-{c[0]}" if anchor_prefix else c[0]
                c[0] = f'<a class="rid" id="{aid}" href="#{aid}">{c[0]}</a>'
            c = [(pills(x) if i < len(head) and head[i] in TAG_COLUMNS else bracket_pills(x)).replace("|", PIPE)
                 for i, x in enumerate(c)]
            out.append("| " + " | ".join(c) + " |")
            continue
        head = None
        prose.append(line)
    flush()
    return "\n".join(out)


def bracket_pills(text):
    """Pills in bracketed tags in prose: '(documented)', '[code; measured 15 Dec 2026]'. A Markdown link is left alone."""
    words = "|".join(TAGS)
    text = re.sub(rf"\((?:{words})(?:[;,:/ ](?:(?!\n\n)[^()]|\([^()]*\))*)?\)", lambda m: "(" + pills(m.group(0)[1:-1]) + ")", text)
    return re.sub(rf"\[(?:{words})(?:[;,:/ ](?:(?!\n\n)[^\[\]])*)?\](?!\()", lambda m: "[" + pills(m.group(0)[1:-1]) + "]", text)


def rewrite_links(html_text, here_dir, page_map, own_prefix=""):
    """Turn repo-relative links into site URLs. page_map: repo path (relative to ROOT) -> (site URL, section).
    """
    def fix(m):
        attr, url = m.group(1), m.group(2)
        if re.match(r"^[a-z]+:|^#|^/", url):
            return m.group(0)
        path, _, frag = url.partition("#")
        target = (here_dir / path).resolve() if path else None
        try:
            rel = target.relative_to(ROOT).as_posix() if target else None
        except ValueError:
            return m.group(0)
        if rel is None:
            return m.group(0)
        if rel.endswith("/") or (ROOT / rel).is_dir():
            rel = rel.rstrip("/") + "/README.md"
        if rel in page_map:
            site_url, section = page_map[rel]
            anchor = frag or section
            return f'{attr}="{site_url}' + (f"#{anchor}" if anchor else "") + '"'
        return f'{attr}="{REPO}/blob/main/{rel}' + (f"#{frag}" if frag else "") + '"'
    return re.sub(r'(href)="([^"]+)"', fix, html_text)


def site_markdown(text, here_dir, page_map):
    """A page's Markdown as served at <page>/index.md: links between pages lead to the served copies, others to GitHub."""
    def fix(m):
        url = m.group(1)
        if url.startswith("/"):
            return f"]({SITE}{url})"
        if re.match(r"^[a-z]+:|^#", url):
            return m.group(0)
        href = rewrite_links(f'href="{url}"', here_dir, page_map)[6:-1]
        if href.startswith("/"):
            path, _, frag = href.partition("#")
            href = f"{SITE}{path}index.md" + (f"#{frag}" if frag else "")
        return f"]({href})"
    parts = re.split(r"(^```.*?^```)", text, flags=re.M | re.S)
    return "".join(p if p.startswith("```") else re.sub(r"\]\(([^)\s]+)\)", fix, p) for p in parts)


def name_links(html_text, titles):
    """'<a href="/sr18/firmware-v2.07/">firmware-v2.07.md</a>' reads as the page's title instead of its file name."""
    def fix(m):
        url, text = m.group(1), m.group(2)
        key = url if url in titles else url.split("#")[0]
        if text.endswith(".md") and key in titles:
            return f'<a href="{url}">{html.escape(titles[key])}</a>'
        return m.group(0)
    return re.sub(r'<a href="([^"]+)">([^<]+)</a>', fix, html_text)


MERMAID = ('<script type="module">import m from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";'
           'm.initialize({startOnLoad:true,securityLevel:"strict",deterministicIds:true,'
           'theme:matchMedia("(prefers-color-scheme: dark)").matches?"dark":"default"});</script>')


def mermaid(body):
    """Mermaid diagrams drawn in the browser: the fenced source becomes a <pre class="mermaid"> block."""
    return re.sub(r'<pre><code class="language-mermaid">(.*?)</code></pre>',
                  lambda m: f'<pre class="mermaid">{m.group(1)}</pre>', body, flags=re.S)


def panel_svg(slug, p, links=True, fname="panel.json"):
    """A device's panel.json as an inline SVG: plain boxes and the printed labels, each control a link to its row in
    the menu map's Panel table (check.py holds the rows to the table), then a line with the positions' source."""
    def esc(x):
        return html.escape(str(x))
    x0, y0, w, h = p["view"]
    out = [f'<svg class="panel" viewBox="{x0} {y0} {w} {h}" role="img" aria-label="{esc(p["device"])} front panel">']
    for s in sorted(p.get("shapes", []), key=lambda s: s["look"] == "lamp"):  # lights on top of the keys they sit on
        out.append(f'<rect class="{esc(s["look"])}" x="{s["x"]}" y="{s["y"]}" width="{s["w"]}" height="{s["h"]}" rx="{s.get("r", 0)}"/>')
    for ln in p.get("lines", []):  # printed lines that join things (a key to the lights it sets)
        out.append(f'<line class="outline" x1="{ln["x1"]}" y1="{ln["y1"]}" x2="{ln["x2"]}" y2="{ln["y2"]}"/>')
    for t in p.get("texts", []):
        turn = f' transform="rotate({t["rotate"]} {t["x"]} {t["y"]})"' if t.get("rotate") else ""  # e.g. -90: reads bottom to top
        line = ' class="online"' if t.get("on_line") else ""  # printed in a frame's line: the line breaks round it
        out.append(f'<text x="{t["x"]}" y="{t["y"]}" font-size="{t.get("size", 14)}"{turn}{line}>{esc(t["text"])}</text>')
    lamps = [o for o in out if 'class="lamp"' in o]
    out = [o for o in out if o not in lamps]
    for c in p["controls"]:
        round_ = "r" in c
        cls = "c" if c.get("row") else "x"
        shape = (f'<circle class="{cls}" cx="{c["cx"]}" cy="{c["cy"]}" r="{c["r"]}"/>' if round_ else
                 f'<rect class="{cls}" x="{c["x"]}" y="{c["y"]}" width="{c["w"]}" height="{c["h"]}" rx="{min(c["w"], c["h"]) * .12:.1f}"/>')
        cx, cy = (c["cx"], c["cy"]) if round_ else (c["x"] + c["w"] / 2, c["y"] + c["h"] / 2)
        lines = [x for x in c.get("text", c["label"]).split("\n") if x] if c["kind"] not in ("screen", "led", "socket") else []
        across = c.get("w") or 2 * c["r"]
        size = c.get("size") or max(6.0, min(16.0, (c.get("h") or 2 * c["r"]) / 3.2,
                                         across * .9 / (.62 * max([len(x) for x in lines] or [1]))))
        top = cy + size * .35 - size * .55 * (len(lines) - 1)
        at = c.get("text_at", p.get("key_text")) if c["kind"] == "key" else None
        if at in ("below", "above"):  # printed beside the key (under it, or over the top row of a stack), not on it
            size = c.get("size") or p.get("key_text_size", 7)  # one size for the whole panel
            if len(lines) == 1 and " " in lines[0] and len(lines[0]) * .6 * size > across * 1.15:
                words = lines[0].split(" ")  # too wide for its key: two lines, split near the middle
                cut = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
                lines = [" ".join(words[:cut]), " ".join(words[cut:])]
            half = (c.get("h") or 2 * c["r"]) / 2
            top = cy + half + size * 1.05 if at == "below" else cy - half - size * .35 - size * 1.1 * (len(lines) - 1)
        label = (f'<text x="{cx:.1f}" y="{top:.1f}" font-size="{size:.1f}">'
                 + "".join(f'<tspan x="{cx:.1f}" dy="{0 if i == 0 else size * 1.1:.1f}">{esc(x)}</tspan>' for i, x in enumerate(lines))
                 + "</text>") if lines else ""
        name = c["label"].replace("\n", " ")
        tip = f'{name}: Panel {c["row"]}' if c.get("row") else f'{name} ({c.get("why", "")})'
        body = f"<title>{esc(tip)}</title>{shape}{label}"
        out.append(f'<a href="#{esc(c["row"])}">{body}</a>' if c.get("row") and links else f"<g>{body}</g>")
    out += lamps + ["</svg>"]
    tail = ("each control links to its row below." if links else
            f'the <a href="/{slug}/menu-map/#panel">menu map</a> links each control to what it does.')
    return ("".join(out) + f'<p class="meta">Drawn from <a href="{REPO}/blob/main/{slug}/{fname}">{fname}</a>, positions '
            + bracket_pills("(" + esc(p["source"]) + ")") + "; " + tail + "</p>")


def panel_files(folder):
    """A folder's panel drawings: panel.json, or one panel-PART.json per model when it covers more than one."""
    return sorted(folder.glob("panel.json")) + sorted(folder.glob("panel-*.json"))


def panels_html(slug, folder, links=True):
    """Every panel drawing of a folder; with more than one, each under a small heading naming its model."""
    files, out = panel_files(folder), []
    for f in files:
        p = json.loads(f.read_text(encoding="utf-8"))
        if len(files) > 1:
            out.append(f'<p class="meta"><b>{html.escape(p["device"])}</b></p>')
        out.append(panel_svg(slug, p, links=links, fname=f.name))
    return "".join(out)


def render(md_text, anchor_prefix, demote, here_dir, page_map, heading_prefix=""):
    md = markdown.Markdown(extensions=["tables", "fenced_code", "toc", "sane_lists"],
                           extension_configs={"toc": {"slugify": lambda v, s: (heading_prefix + slugify(v))}})
    body = md.convert(prepare(md_text, anchor_prefix)).replace(PIPE, "|")
    if demote:
        body = re.sub(r"<(/?)h([1-5])", lambda m: f"<{m.group(1)}h{int(m.group(2)) + demote}", body)
    return mermaid(name_links(rewrite_links(body, here_dir, page_map, heading_prefix), TITLES))


# ---------- page shell ----------

FAVICON = ("data:image/svg+xml," + urllib.parse.quote(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><circle cx="16" cy="16" r="15" fill="#222"/>'
    '<circle cx="16" cy="16" r="12" fill="none" stroke="#ddd" stroke-width="2"/>'
    + "".join(f'<circle cx="{16 + 7 * __import__("math").cos(a):.1f}" cy="{16 - 7 * __import__("math").sin(a):.1f}" r="1.8" fill="#ddd"/>'
              for a in [3.1416 * k / 4 for k in (0, 1, 2, 3, 4)]) + "</svg>"))  # a 5-pin DIN socket

CSS = """
:root{color-scheme:light dark;--fg:#111;--bg:#fff;--mut:#666;--line:#ccc;--hi:#f4f4f4}
@media(prefers-color-scheme:dark){:root{--fg:#ddd;--bg:#111;--mut:#999;--line:#444;--hi:#1c1c1c}}
body{font:15px/1.45 system-ui,sans-serif;color:var(--fg);background:var(--bg);max-width:72rem;margin:0 auto;padding:0 1rem}
a{color:inherit}header,footer{color:var(--mut);font-size:.9em}header{padding:.6rem 0;border-bottom:1px solid var(--line)}
footer{overflow-wrap:anywhere}header b a{text-decoration:none}nav a{margin-right:.8em;display:inline-block}footer{border-top:1px solid var(--line);margin-top:3rem;padding:.6rem 0}
table{border-collapse:collapse;margin:.6rem 0;font-size:.93em}td,th{border:1px solid var(--line);padding:.2rem .45rem;vertical-align:top;text-align:left}
th{background:var(--hi)}tr:has(:target){background:#ff03}[id]{scroll-margin-top:4.5rem}code{font-size:.92em}pre{background:var(--hi);padding:.5rem;overflow:auto}
.t{display:inline-block;padding:0 .4em;border-radius:.7em;font-size:.82em;color:#fff;white-space:nowrap}
.t-documented{background:#6b6b6b}.t-code{background:#2563eb}.t-measured{background:#15803d}.t-reported{background:#7c3aed}.t-inferred{background:#b45309}
.rid{white-space:nowrap;text-decoration:none;font-family:ui-monospace,monospace}.meta{color:var(--mut);font-size:.9em}
#toc a{margin-right:.7em}#filter button{font:inherit;margin-right:.3em;padding:.1rem .4rem;border:1px solid var(--line);border-radius:.3rem;background:var(--bg);color:var(--fg);cursor:pointer}#filter button.on{outline:2px solid var(--fg)}#filter{position:sticky;top:0;background:var(--bg);padding:.3rem 0;z-index:1}
.hide{display:none}.tw{overflow-x:auto}
.tabs{display:flex;flex-wrap:wrap;gap:.2rem;margin:.5rem 0;border-bottom:1px solid var(--line)}
.tabs a{padding:.2rem .55rem;text-decoration:none;border:1px solid transparent;border-bottom:none;border-radius:.3rem .3rem 0 0}
.tabs a.on{border-color:var(--line);background:var(--hi);font-weight:600}.tabs a:hover{background:var(--hi)}
.box{border:1px solid var(--line);border-radius:.4rem;padding:.4rem .8rem;margin:.6rem 0;background:var(--hi)}
.fs{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:.1rem .9rem;margin:.3rem 0}.fs dt{color:var(--mut)}.fs dd{margin:0}
.hl{opacity:0;text-decoration:none;margin-left:.3em;font-weight:normal}h2:hover .hl,h3:hover .hl,h4:hover .hl{opacity:.6}
.grid{display:block}@media(min-width:1150px){body.wide{max-width:90rem}.grid{display:grid;grid-template-columns:minmax(0,1fr) 15rem;gap:2rem}
#toc{position:sticky;top:.5rem;max-height:96vh;overflow:auto;order:2}}#toc{font-size:.88em}#toc ul{padding-left:1em;margin:.2rem 0}
#toc summary{cursor:pointer;color:var(--mut)}select{font:inherit;max-width:13em}.filters{margin:.4rem 0}.filters label{margin-right:.8em;display:inline-block}
@media(max-width:640px){.stack thead{display:none}.stack tr{display:block;border:1px solid var(--line);margin:.4rem 0;padding:.2rem .4rem}.stack td{display:block;border:0;padding:.05rem 0}.stack td[data-h]:before{content:attr(data-h) ": ";color:var(--mut)}.stack td:empty{display:none}}
th button{font:inherit;color:inherit;background:none;border:0;padding:0;cursor:pointer;text-decoration:underline}th[aria-sort=ascending] button:after{content:" ▲"}th[aria-sort=descending] button:after{content:" ▼"}
.grid>main:only-child{grid-column:1/-1}
.hub dd a{white-space:nowrap}@media(max-width:480px){.hub{grid-template-columns:minmax(0,1fr)}.hub dd{margin-bottom:.4rem}}
.panel{width:100%;height:auto;max-height:70vh;margin:.4rem 0}.panel .body{fill:var(--hi);stroke:var(--line);stroke-width:2}.panel .well{fill:var(--bg);stroke:var(--line)}.panel .outline{fill:none;stroke:var(--mut);stroke-width:1.5}.panel .lamp{fill:var(--mut)}.panel .c{fill:var(--bg);stroke:var(--fg);stroke-width:1.5}.panel a:hover .c,.panel a:focus .c{fill:var(--line)}.panel .x{fill:var(--hi);stroke:var(--mut);stroke-dasharray:4 3}.panel text{fill:var(--fg);font-family:inherit;text-anchor:middle;pointer-events:none}.panel text.online{stroke:var(--hi);stroke-width:5;paint-order:stroke}
.copied{position:fixed;bottom:1rem;right:1rem;background:var(--fg);color:var(--bg);padding:.3rem .7rem;border-radius:.3rem}pre.mermaid{background:none;text-align:center}#search{margin:.4rem 0;--pagefind-ui-text:var(--fg);--pagefind-ui-primary:var(--fg);--pagefind-ui-background:var(--bg);--pagefind-ui-border:var(--line);--pagefind-ui-tag:var(--hi);--pagefind-ui-font:inherit;--pagefind-ui-scale:.8}
"""

JS = """
(()=>{const f=document.getElementById('filter');if(f){f.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;
const t=b.dataset.tag;f.querySelectorAll('button').forEach(x=>x.classList.toggle('on',x===b));
let shown=0,tagged=0,other=0;document.querySelectorAll('main table').forEach(tb=>{const rs=tb.querySelectorAll('tbody tr');
if(!tb.querySelector('tbody .t')){other+=rs.length;return;}rs.forEach(r=>{const ok=!t||!!r.querySelector('.t-'+t);
r.classList.toggle('hide',!ok);tagged++;shown+=ok;});});const n=document.getElementById('fcount');
n.textContent=t?`showing ${shown} of ${tagged} tagged rows`+(other?` (${other} rows in tables without tags are left as they are)`:''):'';
if(t){const first=[...document.querySelectorAll('main tbody tr')].find(r=>!r.classList.contains('hide')&&r.querySelector('.t-'+t));
if(first)first.scrollIntoView({block:'center'});}});}
document.querySelectorAll('main h2[id],main h3[id],main h4[id]').forEach(h=>{const a=document.createElement('a');
a.className='hl';a.href='#'+h.id;a.textContent='¶';a.title='Copy a link to this section';h.appendChild(a);});
document.addEventListener('click',e=>{const a=e.target.closest('a.hl,a.rid,#cite');if(!a)return;e.preventDefault();
const txt=a.id==='cite'?a.dataset.cite:location.origin+location.pathname+a.getAttribute('href');
if(a.id!=='cite')history.replaceState(null,'',a.getAttribute('href'));navigator.clipboard.writeText(txt).then(()=>{
const t=document.createElement('div');t.className='copied';t.textContent=a.id==='cite'?'Citation copied':'Link copied';
document.body.appendChild(t);setTimeout(()=>t.remove(),1500);});});
const toc=document.getElementById('toc');if(toc&&matchMedia('(max-width:1149px)').matches)toc.open=false;
const fl=[...document.querySelectorAll('.filters select,.filters input')];if(fl.length){const run=()=>{let n=0;
document.querySelectorAll('#devtable tbody tr').forEach(r=>{const ok=fl.every(x=>x.type==='checkbox'?(!x.checked||(!!r.dataset.year&&+r.dataset.year<+x.value))
:(!x.value||(' '+r.dataset[x.name]+' ').includes(' '+x.value+' ')));r.classList.toggle('hide',!ok);n+=ok;});
document.getElementById('devcount').textContent=n;};const q=new URLSearchParams(location.search);
fl.forEach(x=>{if(q.has(x.name)){if(x.type==='checkbox')x.checked=true;else x.value=q.get(x.name);}x.addEventListener('change',run);});
if(fl.some(x=>q.has(x.name)))run();}
const rp=document.getElementById('report');if(rp){rp.addEventListener('click',()=>{const u=new URL(rp.href);
const row=location.hash?(' '+location.hash.slice(1)):'';u.searchParams.set('title',rp.dataset.title+row+': ');
u.searchParams.set('body','Page: '+location.href+'\\n\\nWhat is wrong, and how you know:\\n');rp.href=u.toString();});}})();
"""


def contents(body):
    """An 'On this page' list from the body's h2/h3 headings, when there are enough to need one."""
    hs = re.findall(r'<h([23]) id="([^"]+)">(.*?)</h[23]>', body)
    if len(hs) < 5:
        return ""
    items, open3 = [], False
    for lvl, hid, text in hs:
        text = re.sub(r"<[^>]+>", "", text)
        if lvl == "3" and not open3:
            items.append("<ul>")
            open3 = True
        if lvl == "2" and open3:
            items.append("</ul>")
            open3 = False
        items.append(f'<li><a href="#{hid}">{text}</a></li>')
    if open3:
        items.append("</ul>")
    return f'<details id="toc" open data-pagefind-ignore><summary>On this page</summary><ul>{"".join(items)}</ul></details>'


def page(path, title, body, description="", modified=None, extra_head="", search=True, image="/og/site.png", placeholder=None):
    canon = SITE + path
    body = re.sub(r"<table(?=[ >])", '<div class="tw"><table', body).replace("</table>", "</table></div>")
    toc = contents(body)
    og = (f'<meta property="og:type" content="article"><meta property="og:site_name" content="{TITLE}">'
          f'<meta property="og:title" content="{html.escape(title)}"><meta property="og:url" content="{canon}">'
          f'<meta property="og:description" content="{html.escape(description)}">'
          f'<meta property="og:image" content="{SITE}{image}"><meta name="twitter:card" content="summary_large_image">'
          f'<link rel="alternate" type="application/atom+xml" title="{TITLE}: what\'s new" href="/feed.xml">')
    ld = {"@context": "https://schema.org", "@type": "TechArticle", "headline": title, "url": canon,
          "license": "https://creativecommons.org/publicdomain/zero/1.0/", "isPartOf": {"@type": "WebSite", "name": TITLE, "url": SITE + "/"}}
    if modified:
        ld["dateModified"] = modified
    if description:
        ld["description"] = description
    search_box = ('<div id="search"></div><link href="/pagefind/pagefind-ui.css" rel="stylesheet">'
                  '<script src="/pagefind/pagefind-ui.js"></script><script>addEventListener("DOMContentLoaded",'
                  '()=>new PagefindUI({element:"#search",showSubResults:true,showImages:false'
                  + (f',translations:{{placeholder:{json.dumps(placeholder)}}}' if placeholder else "") + '}))</script>') if search else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} · {TITLE}</title><meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{canon}"><link rel="icon" href="{FAVICON}"><style>{CSS}</style>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>{og}{extra_head}</head><body{' class="wide"' if toc else ''}>
<header><b><a href="/">{TITLE}</a></b> — {TAGLINE}
<nav><a href="/devices/">Devices</a><a href="/makers/">Makers</a><a href="/processors/">Processors</a><a href="/tables/">Tables</a><a href="/capabilities/">Capabilities</a><a href="/patched-firmware/">Patched firmware</a><a href="/topics/">Topics</a><a href="/contributing/">Contributing</a><a href="/about/">About</a></nav>
{search_box}</header>
<div class="grid">{toc}<main data-pagefind-body>{body}</main></div>
<footer>CC0 · source: <a href="{REPO}">{REPO.removeprefix('https://')}</a> · built {nice_date(BUILD_DATE)} from {BUILD_COMMIT} · visits are counted without cookies (<a href="/about/#privacy">privacy</a>)</footer>
<script>{JS}</script>{MERMAID if 'class="mermaid"' in body else ""}{ANALYTICS}</body></html>"""


def write(rel, text):
    f = OUT / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")


# ---------- build ----------

def build():
    global BUILD_DATE, BUILD_COMMIT
    BUILD_DATE, BUILD_COMMIT = date.today().isoformat(), git("rev-parse", "--short", "HEAD")
    if git("status", "--porcelain", "--", "*.md"):
        BUILD_COMMIT += " + uncommitted changes"
    if OUT.exists():
        shutil.rmtree(OUT)
    devices = devices_from_readme()
    caps = tomllib.loads((ROOT / "site" / "capabilities.toml").read_text(encoding="utf-8"))
    procs = tomllib.loads((ROOT / "site" / "processors.toml").read_text(encoding="utf-8"))
    global DIRECTORIES
    DIRECTORIES = tomllib.loads((ROOT / "site" / "directories.toml").read_text(encoding="utf-8"))
    cpu_family = {s: p["cpu"]["family"] for s, p in procs["devices"].items()}
    by_slug = {d["slug"]: d for d in devices}

    # map every repo page to its site URL: one page per Markdown file
    page_map, extras, topics = {}, {}, []
    for d in devices:
        for fname, sec, _ in SECTIONS:
            page_map[f"{d['slug']}/{fname}"] = (section_url(d["slug"], fname, sec), "")
        extras[d["slug"]] = sorted(p for p in (ROOT / d["slug"]).glob("*.md") if p.name not in dict((s[0], 1) for s in SECTIONS))
        for p in extras[d["slug"]]:
            page_map[f"{d['slug']}/{p.name}"] = (f"/{d['slug']}/{p.stem}/", "")
    for p in sorted(ROOT.glob("*.md")):
        if p.name not in ("README.md", "CONTRIBUTING.md", "AGENTS.md"):
            topics.append(p)
            page_map[p.name] = (f"/topics/{p.stem}/", "")
    for d in devices:
        for fname, sec, name in SECTIONS:
            TITLES[section_url(d["slug"], fname, sec)] = name if fname != "README.md" else d["name"]
        for p in extras[d["slug"]]:
            TITLES[f"/{d['slug']}/{p.stem}/"] = first_heading(p) or p.stem
    for p in topics:
        TITLES[f"/topics/{p.stem}/"] = first_heading(p) or p.stem
    page_map["README.md"] = ("/about/", "")
    page_map["CONTRIBUTING.md"] = ("/contributing/", "")

    lists = {f.stem: tomllib.loads(f.read_text(encoding="utf-8")) for f in (ROOT / "site" / "lists").glob("*.toml")}
    kinds = tomllib.loads((ROOT / "site" / "devices.toml").read_text(encoding="utf-8"))
    by_device = {}   # list key -> device -> [(row ID, row, source URL, tag)]
    for key in ("software", "dont-send"):
        for row in list_rows(lists[key], by_slug, page_map):
            by_device.setdefault(key, {}).setdefault(row[1]["device"], []).append(row)

    data_devices, sitemap, llms_devices = [], [], []
    filt = ('<p id="filter" class="meta">Show rows: <button data-tag="" class="on">all</button>'
            + "".join(f'<button data-tag="{t}">{pill(t)}</button>' for t in TAGS) + ' <span id="fcount"></span></p>')

    # device pages: one per file, each ending in a table of the device's pages
    for d in devices:
        slug, folder = d["slug"], ROOT / d["slug"]
        title = full_name(d)
        intro = (folder / "README.md").read_text(encoding="utf-8")
        m = re.search(r"\| I2 \| [^|]+\| (.+?) \|", intro)
        desc = strip_md(m.group(1))[:250] if m else title
        pages = [(folder / fname, section_url(slug, fname, sec), name, SECTION_ABOUT[sec]) for fname, sec, name in SECTIONS]
        pages += [(p, f"/{slug}/{p.stem}/", first_heading(p) or p.stem, "a page of its own") for p in extras[slug]]
        pages.sort(key=lambda pg: pg[0].name == "changelog.md")  # the device's own pages first, its changes last
        dates = {url: last_change(f) for f, url, _, _ in pages}
        mod, commit = max(dates.values())
        d["study"] = study(folder)
        readme = (folder / "README.md").read_text(encoding="utf-8")
        d["kind"], d["form"] = kinds[slug]["kind"], kinds[slug]["form"]
        d["year"] = release_year(readme_value(readme, "I7"))
        d["storage"] = strip_md(readme_value(readme, "I9")) or None
        d["update"] = strip_md(readme_value(readme, "I10")) or None
        d["emulator"] = [r["name"] for _, r, _, _ in by_device["software"].get(slug, []) if r["kind"] == "emulator" and r.get("for_unit", True)]
        d["custom_fw"] = [r["name"] for _, r, _, _ in by_device["software"].get(slug, [])
                       if r["kind"] == "alternative firmware" and r.get("for_unit", True)]
        d["aliases"] = caps.get("aliases", {}).get(slug, [])
        tabs = "".join(f'<a href="{u}" class="{{on{u}}}">{html.escape(tab_name(d, n, j))}</a>' for j, (_, u, n, _) in enumerate(pages))
        for i, (f, url, name, about) in enumerate(pages):
            fmod, fcommit = dates[url]
            text = f.read_text(encoding="utf-8")
            here = name if i else "Overview"
            rows = "".join(
                f'<tr><td><a class="rid" id="page-P{j + 1}" href="#page-P{j + 1}">P{j + 1}</a></td><td>'
                + (f"<b>{html.escape(n if j else 'Overview')}</b>" if u == url else f'<a href="{u}">{html.escape(n if j else "Overview")}</a>')
                + f"</td><td>{html.escape(a)}</td><td>{nice_date(dates[u][0])}</td></tr>"
                for j, (_, u, n, a) in enumerate(pages))
            nav = (f'<div data-pagefind-ignore><h2 id="pages">{html.escape(d["name"])} pages</h2><table><thead><tr><th>ID</th><th>Page</th><th>What it covers</th>'
                   f"<th>Last changed</th></tr></thead><tbody>{rows}</tbody></table></div>")
            crumb = (f'<a href="/makers/{maker_slug(d["maker"])}/">{html.escape(d["maker"])}</a> › '
                     + (f'<a href="/{slug}/">{html.escape(d["name"])}</a> › {html.escape(here)}' if i else html.escape(d["name"])))
            head = (f'<p class="meta">{crumb} · last changed {nice_date(fmod)} ({fcommit}) · '
                    f'<a id="report" data-title="{html.escape(d["name"] + " " + here)}" href="{REPO}/issues/new">Report a problem</a>'
                    f' · <a href="{REPO}/blob/main/{slug}/{f.name}">GitHub</a> · <a href="{url}index.md">Markdown</a>'
                    + (f' · <a href="/data/{slug}/menu-map.json">menu map JSON</a>' if f.name == "menu-map.md" else "")
                    + f' · <a id="cite" href="#" data-cite="{html.escape(cite(page_title_of(title, name, i), url, fmod, fcommit))}">Cite</a></p>'
                    + '<nav class="tabs" data-pagefind-ignore>' + re.sub(r'class="\{on([^}]*)\}"', lambda m: 'class="on"' if m.group(1) == url else "", tabs) + "</nav>")
            body = render(text, "", 0, folder, page_map)
            if f.name == "menu-map.md" and panel_files(folder):
                svg = panels_html(slug, folder)
                body = re.sub(r'(<h2 id="panel">.*?</h2>)', lambda m: m.group(1) + svg, body, count=1)
            if i == 0:
                mk = f'/makers/{maker_slug(d["maker"])}/'  # the Maker row links to all of that maker's devices
                body = re.sub(r'(id="I1" href="#I1">I1</a></td>\s*<td>Maker</td>\s*<td>)([^<,(.]+?)(?=\s*[<,(.]|</td>)',
                              lambda m: f'{m.group(1)}<a href="{mk}">{m.group(2)}</a>', body, count=1, flags=re.S)
                key, first, last = d["study"]
                mark, label = STATUS[key]
                when = f" ({span(first, last)})" if first else ""
                fw = re.search(r"\| I3 \| [^|]+\| (.+?) \|", text)
                facts = " · ".join(html.escape(str(x)) for x in (d["year"], d["form"], d["kind"]) if x)
                rel = ", ".join(f'<a href="/{o}/">{html.escape(by_slug[o]["name"])}</a> ({html.escape(why)})'
                                for o, why in related(slug, caps.get("related", {}).get("groups", [])))
                box = (f'<div class="box" id="firmware-starter"><b>{mark} {label.capitalize()}</b>{when}' + (f" · {facts}" if facts else "")
                       + (f' · firmware studied: {html.escape(clip(strip_md(fw.group(1)), 120))}' if fw and key != "documents" else "")
                       + starter(d, text, procs, by_device)
                       + (f'Related: {rel}' if rel else "")
                       + (f'{"<br>" if rel else ""}<span class="meta">Also known as: {html.escape(", ".join(d["aliases"]))}</span>' if d["aliases"] else "")
                       + "</div>")
                if panel_files(folder):  # the front panel, as a plain drawing (the menu map's copy links)
                    box += panels_html(slug, folder, links=False)
                body = re.sub(r"(</h1>)", r"\1" + box.replace("\\", "\\\\"), body, count=1)
            page_title = page_title_of(title, name, i)
            write(url.lstrip("/") + "index.html", page(url, page_title, head + (filt if 'class="t t-' in body else "") + body + nav,
                                                       desc if not i else f"{title}: {about}", fmod, image=f"/og/{slug}.png"))
            write(url.lstrip("/") + "index.md", site_markdown(text, folder, page_map))
            sitemap.append((url, fmod))
        mm = folder / "menu-map.md"
        if mm.exists():
            mp = menumap.Map(mm)
            for pf in panel_files(ROOT / slug):
                write(f"data/{slug}/{pf.name}", pf.read_text(encoding="utf-8"))
            for f in sorted((ROOT / slug).glob("ghidra-labels*.csv")):
                write(f"data/{slug}/{f.name}", f.read_text(encoding="utf-8"))
            write(f"data/{slug}/menu-map.json", json.dumps(
                {"device": slug, "home": mp.homes, "panel": mp.panel, "states": mp.states, "moves": mp.moves,
                 "take_care": mp.care, "traps": mp.trap_rows}, ensure_ascii=False, indent=1))
        mine = [k for k, c in caps.get("capabilities", {}).items() if slug in c.get("devices", [])]
        data_devices.append({**d, "cpu_family": cpu_family.get(slug, ""), "processors": procs["devices"].get(slug, {}), "capabilities": mine,
                             "last_changed": mod, "commit": commit, "url": f"{SITE}/{slug}/",
                             "pages": [{"title": n, "url": SITE + u, "markdown": f"{SITE}{u}index.md"} for _, u, n, _ in pages],
                             "source": f"{REPO}/tree/main/{slug}"})
        key = d["study"][0]
        card(f"og/{slug}.png", title, clip(d["undocumented"], 100), f"{STATUS[key][1].capitalize()} · {clip(d['cpu'], 60)}")
        llms_devices.append(f"- [{title}]({SITE}/{slug}/index.md) ({STATUS[key][1]}): " + llms_summary(d, readme, procs))
        d["mod"] = mod

    # devices: the filterable table; the hub's links open it filtered by kind, form or study level (?kind=, ?form=, ?study=)
    news = whats_new(by_slug, 20)
    capmap = {k: c for k, c in caps.get("capabilities", {}).items()}
    def opts(name, label, values):
        return (f'<label>{label} <select name="{name}"><option value="">all</option>'
                + "".join(f'<option value="{html.escape(v)}">{html.escape(t)}</option>' for v, t in values) + "</select></label>")
    def tokens(d):   # a device's kind and form tokens: its own, plus its hub group's when that differs
        return (" ".join(dict.fromkeys((slugify(d["kind"]), HUB_KIND_OF.get(d["kind"], slugify(d["kind"]))))),
                " ".join(dict.fromkeys((slugify(d["form"]), HUB_FORM_OF.get(d["form"], slugify(d["form"]))))))
    kinds_there = [k for k in check.KINDS if any(d["kind"] == k for d in devices)]
    forms_there = [f for f in check.FORMS if any(d["form"] == f for d in devices)]
    kind_groups = [(hub_value(g, ms), ", ".join(ms[:-1]) + " or " + ms[-1]) for g, ms in HUB_KINDS if len(ms) > 1]
    form_groups = {hub_value(g, ms) for g, ms in HUB_FORMS if len(ms) > 1}
    filters = ('<p class="filters" data-pagefind-ignore>'
               + opts("maker", "Maker", [(maker_slug(m), m) for m in sorted({d["maker"] for d in devices}, key=str.lower)])
               + opts("cpu", "CPU family", [(slugify(f), f) for f in sorted(set(cpu_family.values()))])
               + opts("caps", "Capability", [(k, c["title"]) for k, c in capmap.items()])
               + opts("kind", "Kind", [(slugify(k), k) for k in kinds_there] + kind_groups)
               + opts("form", "Form", [(slugify(f), f + (" (any)" if slugify(f) in form_groups else "")) for f in forms_there])
               + '<label><input type="checkbox" name="before" value="2010"> Before 2010</label>'
               + opts("study", "Study level", [(k, f"{m} {l}") for k, (m, l) in STATUS.items()])
               + f' <span id="devcount">{len(devices)}</span> of {len(devices)} devices</p>')
    rows = "".join(
        f'<tr data-maker="{maker_slug(d["maker"])}" data-cpu="{slugify(cpu_family.get(d["slug"], ""))}" '
        f'data-caps="{" ".join(k for k, c in capmap.items() if d["slug"] in c["devices"])}" data-study="{d["study"][0]}" '
        f'data-kind="{tokens(d)[0]}" data-form="{tokens(d)[1]}" data-year="{d["year"] or ""}">'
        f'<td><a href="/{d["slug"]}/">{html.escape(d["name"])}</a></td><td><a href="/makers/{maker_slug(d["maker"])}/">{html.escape(d["maker"])}</a></td><td>{d["year"] or ""}</td>'
        f'<td style="white-space:nowrap" title="{STATUS[d["study"][0]][1]}">{STATUS[d["study"][0]][0]} {STATUS[d["study"][0]][1]}</td>'
        f'<td>{html.escape(clip(d["undocumented"], 160))}</td></tr>'
        for d in sorted(devices, key=lambda x: x["name"].lower()))
    write("devices/index.html", page("/devices/", "Devices",
          f'<h1>Devices ({len(devices)})</h1>{filters}'
          f'<table id="devtable" class="stack"><thead><tr><th>Device</th><th>Maker</th><th>Year</th><th>Status</th><th>What\'s interesting</th></tr></thead>'
          f"<tbody>{rows}</tbody></table>",
          "Every device with its maker, year, study level and what is interesting, filterable by maker, CPU, capability, kind, form and study level"))
    sitemap.append(("/devices/", BUILD_DATE))

    # home: a short hub; search is in the header; every count comes from the data above
    def link_list(name, items):
        return " · ".join(f'<a href="/devices/?{name}={v}">{html.escape(t)} {n}</a>' for v, t, n in items if n)
    n_makers = len({d["maker"] for d in devices})
    n_topics = len(topics) + sum(p.stem.startswith("compare-") for d in devices for p in extras[d["slug"]])
    by_kind = [(hub_value(g, ms), g, sum(d["kind"] in ms for d in devices)) for g, ms in HUB_KINDS]
    by_form = [(hub_value(g, ms), g, sum(d["form"] in ms for d in devices)) for g, ms in HUB_FORMS]
    by_study = [(k, l.capitalize(), sum(d["study"][0] == k for d in devices)) for k, (_, l) in STATUS.items()]
    hub_caps = " · ".join(f'<a href="/capabilities/{k}/">{html.escape(capmap[k]["title"])}</a> {len(capmap[k]["devices"])}'
                          for k in HUB_CAPS if k in capmap)
    home = (f"<h1>{TITLE}</h1><p>{TAGLINE}.</p>"
            '<h2 id="find">Find a device</h2><dl class="fs hub">'
            f'<dt>By kind</dt><dd>{link_list("kind", by_kind)}</dd>'
            f'<dt>By form</dt><dd>{link_list("form", by_form)}</dd>'
            f'<dt>By study</dt><dd>{link_list("study", by_study)}</dd></dl>'
            f'<p><a href="/devices/">All devices</a> (the full table, {len(devices)}) → · <a href="/makers/">Makers</a> ({n_makers}) →</p>'
            '<h2 id="start">Start here</h2><dl class="fs hub">'
            f'<dt><a href="{page_map["starting-a-firmware-project.md"][0]}">Starting a firmware project</a></dt><dd>what to find first, the tools per CPU</dd>'
            '<dt><a href="/processors/">Processors</a></dt><dd>devices by CPU and DSP, with emulators of each chip</dd>'
            f'<dt><a href="/capabilities/">Capabilities</a></dt><dd>{hub_caps}</dd>'
            f'<dt><a href="/topics/">Topics</a></dt><dd>{n_topics} comparisons and cross-device pages</dd></dl>'
            f'<h2 id="new">What\'s new</h2><table><tbody>{"".join(r for r, _ in news[:5])}</tbody></table>'
            f'<p class="meta"><a href="/feed.xml">More changes</a> → (Atom feed of the latest {len(news)})</p>')
    write("index.html", page("/", f"{TITLE}: {TAGLINE}", home, "Starting points for custom firmware on vintage music gear: "
                             "CPUs and toolchains, program storage, update paths, emulators, hazards and undocumented MIDI, "
                             "with a provenance tag on every fact.", BUILD_DATE,
                             placeholder=f"Search {len(devices)} devices, {n_makers} makers"))
    sitemap.append(("/", BUILD_DATE))
    feed(news)

    # makers
    makers = {}
    for d in devices:
        makers.setdefault(d["maker"], []).append(d)
    idx = []
    for mk, ds in sorted(makers.items(), key=lambda x: x[0].lower()):
        ms = maker_slug(mk)
        lst = "".join(f'<li><a href="/{d["slug"]}/">{html.escape(d["name"])}</a> — {html.escape(d["cpu"])}</li>' for d in ds)
        write(f"makers/{ms}/index.html", page(f"/makers/{ms}/", mk, f"<h1>{html.escape(mk)}</h1><ul>{lst}</ul>", f"{mk} devices"))
        idx.append(f'<li><a href="/makers/{ms}/">{html.escape(mk)}</a> ({len(ds)})</li>')
        sitemap.append((f"/makers/{ms}/", BUILD_DATE))
    write("makers/index.html", page("/makers/", "Makers", f"<h1>Makers</h1><ul>{''.join(idx)}</ul>", "Devices by maker"))

    # capabilities: each device with what it has, linked to the row or heading, and that row's tag
    idx = []
    for key, c in caps.get("capabilities", {}).items():
        lst = ""
        for sl in c["devices"]:
            n = c.get("notes", {}).get(sl, {})
            f = ROOT / sl / n.get("file", "README.md")
            url = page_map.get(f"{sl}/{f.name}", (f"/{sl}/", ""))[0]
            anchor = n.get("anchor", "")
            frag = anchor if re.fullmatch(r"[A-Za-z]{1,3}\d+[a-z]?", anchor) else slugify(anchor)
            tag = row_tag(f, anchor) if anchor else ""
            lst += (f'<li><a href="/{sl}/">{html.escape(full_name(by_slug[sl]))}</a> — {html.escape(n.get("note", ""))} '
                    f'(<a href="{url}#{frag}">{html.escape(anchor)}</a>' + (f", {pills(html.escape(tag))}" if tag else "") + ")</li>")
        body = f"<h1>{html.escape(c['title'])}</h1><p>{html.escape(c.get('about', ''))}</p><ul>{lst}</ul>"
        write(f"capabilities/{key}/index.html", page(f"/capabilities/{key}/", c["title"], body, c.get("about", "")))
        idx.append(f'<li><a href="/capabilities/{key}/">{html.escape(c["title"])}</a> ({len(c["devices"])})</li>')
        sitemap.append((f"/capabilities/{key}/", BUILD_DATE))
    keys = list(caps.get("capabilities", {}))
    short = {k: re.sub(r" \(.*", "", caps["capabilities"][k]["title"]) for k in keys}
    matrix = ('<table><thead><tr><th>Device</th>' + "".join(f'<th><a href="/capabilities/{k}/">{html.escape(short[k])}</a></th>' for k in keys)
              + "</tr></thead><tbody>" + "".join(
                  f'<tr><td><a href="/{d["slug"]}/">{html.escape(d["name"])}</a></td>'
                  + "".join(f'<td style="text-align:center">{"✓" if d["slug"] in caps["capabilities"][k]["devices"] else ""}</td>' for k in keys)
                  + "</tr>" for d in sorted(devices, key=lambda x: x["name"].lower())) + "</tbody></table>")
    sitemap += [(u, BUILD_DATE) for u in ("/makers/", "/capabilities/", "/topics/")]
    write("capabilities/index.html", page("/capabilities/", "Capabilities",
                                          f"<h1>Capabilities</h1><ul>{''.join(idx)}</ul><h2 id=\"table\">Every device</h2>{matrix}<p id=\"cpu\">By CPU or DSP: see <a href=\"/processors/\">Processors</a>.</p>",
                                          "Devices by capability"))

    # processors: one row per device, sorted by CPU or by DSP
    write("processors/index.html", page("/processors/", "Processors", processors_page(devices, procs),
                                        "Devices by CPU and by DSP or sound chip, with software emulations of each chip"))
    sitemap.append(("/processors/", BUILD_DATE))
    write("data/processors.json", json.dumps(procs, ensure_ascii=False, indent=1))
    write("data/ghidra/import_labels.py", (ROOT / "ghidra" / "import_labels.py").read_text(encoding="utf-8"))

    # tables: one page per site/lists/*.toml, and the versions table from the READMEs
    tables = [("processors", "Processors", "Every device by its CPU and by its DSP or sound chip, with software emulations of each chip")]
    for key, t in sorted(lists.items(), key=lambda x: x[1]["order"]):
        write(f"tables/{key}/index.html", page(f"/tables/{key}/", t["title"], list_page(t, by_slug, page_map), t["about"]))
        write(f"data/{key}.json", json.dumps(list_json(t, by_slug, page_map), ensure_ascii=False, indent=1))
        sitemap.append((f"/tables/{key}/", BUILD_DATE))
        tables.append((f"tables/{key}", t["title"], t["about"]))
    vers = versions_page(devices)
    write("tables/versions/index.html", page("/tables/versions/", "Release years and latest firmware", vers,
                                             "When each device came out and its maker's last official firmware"))
    sitemap += [("/tables/versions/", BUILD_DATE), ("/tables/", BUILD_DATE)]
    tables.append(("tables/versions", "Release years and latest firmware", "When each device came out and its maker's last official firmware"))
    write("tables/index.html", page("/tables/", "Tables", "<h1>Tables</h1><p>One subject across every device, each row linked to the page it comes from.</p><ul>"
          + "".join(f'<li><a href="/{u}/">{html.escape(t)}</a> — {html.escape(a)}</li>' for u, t, a in tables)
          + '<li><a href="/capabilities/">Capabilities</a> — which devices have a remote panel, a test mode, an update route and more</li></ul>',
          "One subject across every device"))

    # patched firmware: one entry per project, from capabilities.toml
    items = []
    for pr in caps.get("patched-firmware", {}).get("projects", []):
        sl, rel = pr["device"], pr.get("page")
        links = [f'<a href="{html.escape(pr[k])}">{t}</a>' for k, t in (("site", "site"), ("repo", "source")) if pr.get(k)]
        if rel:
            f = ROOT / rel
            first = next(b for b in re.split(r"\n\s*\n", f.read_text(encoding="utf-8")) if b.strip() and not b.startswith("#"))
            fm, _ = last_change(f)
            links.append(f'<a href="/{sl}/{f.stem}/">write-up</a> (last changed {nice_date(fm)})')
            body = render(first, "", 0, f.parent, page_map)
        else:
            body = f"<p>{html.escape(pr['summary'])}</p>"
        items.append(f'<h2>{html.escape(pr["name"])} {html.escape(pr["version"])}</h2>'
                     f'<p class="meta"><a href="/{sl}/">{html.escape(full_name(by_slug[sl]))}</a> · ' + " · ".join(links) + "</p>" + body)
    write("patched-firmware/index.html", page("/patched-firmware/", "Patched firmware",
          "<h1>Patched firmware</h1><p>Firmware written or patched for devices here, each at its newest version, with its own site "
          "and source. For other people's projects, see each device page's Directories line (altstrument and the awesome list). None of it is a maker's release; each says what it adds and what was tried on a unit. No maker's images "
          "are published here.</p>" + "".join(items),
          "Firmware written or patched for devices here"))
    sitemap.append(("/patched-firmware/", BUILD_DATE))

    # topics, about, contributing
    idx = []
    for p in topics:
        pm, _ = last_change(p)
        t = first_heading(p) or p.stem
        write(f"topics/{p.stem}/index.html", page(f"/topics/{p.stem}/", t, render(p.read_text(encoding="utf-8"), "", 0, ROOT, page_map), t, pm))
        write(f"topics/{p.stem}/index.md", site_markdown(p.read_text(encoding="utf-8"), ROOT, page_map))
        idx.append(f'<li><a href="/topics/{p.stem}/">{html.escape(t)}</a></li>')
        sitemap.append((f"/topics/{p.stem}/", pm))
    for d in devices:   # per-device comparison pages are topics too
        for p in extras[d["slug"]]:
            if p.stem.startswith("compare-"):
                idx.append(f'<li><a href="/{d["slug"]}/{p.stem}/">{html.escape(first_heading(p) or p.stem)}</a></li>')
    write("topics/index.html", page("/topics/", "Topics", f"<h1>Topics</h1><ul>{''.join(idx)}</ul>", "Cross-device comparisons"))
    for text, srcs, url, t in ((about_text(), ("site/about.md", "README.md"), "/about/", "About"),
                               ((ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8"), ("CONTRIBUTING.md",), "/contributing/", "Contributing")):
        pm, _ = last_change(*[ROOT / s for s in srcs])
        write(url.strip("/") + "/index.html", page(url, t, render(text, "", 0, ROOT, page_map), t, pm))
        write(url.strip("/") + "/index.md", site_markdown(text, ROOT, page_map))
        sitemap.append((url, pm))

    # agents and crawlers
    write("data/capabilities.json", json.dumps(
        [{"key": k, "title": c["title"], "about": c.get("about", ""), "url": f"{SITE}/capabilities/{k}/", "devices": [
            {"device": sl, "note": n["note"], "source": SITE + u, "tag": tag}
            for sl in c["devices"] for n in [c["notes"][sl]] for u, tag in [source_of({"device": sl, **n}, by_slug, page_map)]]}
         for k, c in caps["capabilities"].items()], ensure_ascii=False, indent=1))
    write("data/devices.json", json.dumps(data_devices, ensure_ascii=False, indent=1))
    write("llms.txt", f"# {TITLE}\n\n> {TAGLINE}: each device's CPU and toolchain, program storage, update path, emulators, "
          "custom firmware and hazards, then its undocumented MIDI, with a provenance tag "
          "(documented, code, measured, reported, inferred) on every fact. Start with "
          f"[Starting a firmware project]({SITE}/topics/starting-a-firmware-project/index.md). CC0. Every page is also served as "
          "Markdown at <page>/index.md.\n\n## Devices\n\n" + "\n".join(llms_devices)
          + "\n\n## Before sending anything to a device\n\n"
          f"Read [Messages not to send]({SITE}/data/dont-send.json): messages that erase, reboot, recalibrate or write flash. "
          "It lists what the pages know of; other messages may do harm too.\n"
          + f"\n## Data\n\n- [Device index (JSON)]({SITE}/data/devices.json): maker, kind, form, year, CPU, DSP, program storage, update path, emulators, custom firmware, status, capabilities, dates\n"
          f"- [Capabilities (JSON)]({SITE}/data/capabilities.json): every list with its notes, source rows and tags\n"
          + "".join(f"- [{t['title']} (JSON)]({SITE}/data/{k}.json): {t['about']}\n" for k, t in sorted(lists.items(), key=lambda x: x[1]["order"]))
          + f"- [Processors (JSON)]({SITE}/data/processors.json): every device by CPU and DSP, software emulations of each chip, and the toolchain for each CPU family (Ghidra, disassemblers, compilers, emulator cores)\n"
          f"- Menu maps (JSON): {SITE}/data/<device>/menu-map.json\n\n## About\n\n- [How this is made, provenance tags]({SITE}/about/index.md)\n"
          f"- [Contributing]({SITE}/contributing/index.md); for an agent submitting a project: [AGENTS.md]({REPO}/blob/main/AGENTS.md)\n- [Source repository]({REPO})\n")
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"<url><loc>{SITE}{u}</loc><lastmod>{m}</lastmod></url>\n" for u, m in sitemap) + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    card("og/site.png", "Starting points for custom firmware", f"{len(devices)} vintage synths, drum machines, samplers and effects, every fact tagged",
         "wiki.jamtronix.com · CC0")
    write("CNAME", "wiki.jamtronix.com\n")
    write(".nojekyll", "")
    write("404.html", page("/404.html", "Not found", '<h1>Not found</h1><p><a href="/">Back to the home page</a> · <a href="/devices/">All devices</a></p>', search=False))

    subprocess.run([sys.executable, "-m", "pagefind", "--site", str(OUT), "--silent"], check=True)
    print(f"built {OUT.relative_to(ROOT)}/: {len(devices)} devices, {len(makers)} makers, "
          f"{len(caps.get('capabilities', {}))} capabilities, {len(topics)} topics, {len(sitemap)} sitemap entries")


STARTER_CLIP = 110   # characters of each field the lead box shows
STARTER_ROWS = [("Program", "I9"), ("Update", "I10"), ("Build in", "I13")]


def cpu_line(slug, procs):
    """(text, link) of the device's CPU: 'NEC V30, 8 MHz (x86)', linked to its row on the hardware page."""
    c = procs["devices"][slug]["cpu"]
    hw = section_url(slug, "hardware.md", "hardware")
    if c["family"] == "Not identified":
        return "not identified" + (f": {c['part']}" if c["part"] else ""), hw + (f"#{c['rows'][0]}" if c["rows"] else "")
    # The family goes after the first ';'-part (the main model's chip), so a later model's chip isn't read as it
    first, sep, rest = c["part"].partition("; ")
    text = f"{first} ({c['family']}){sep}{rest}" if c["part"] else c["family"]
    return text, hw + (f"#{c['rows'][0]}" if c["rows"] else "")


DIRECTORIES = {}


def starter(d, readme, procs, by_device):
    """The 'Firmware starter' box at the top of a device's overview: where to begin on its firmware. Each field is
    clipped and links to the row or table it comes from; a README without rows I9 to I13 yet just has fewer fields."""
    slug = d["slug"]
    fields = []

    def add(label, text, url):
        fields.append(f'<dt>{label}</dt><dd><a href="{url}">{html.escape(clip(text, STARTER_CLIP))}</a></dd>')

    def rows_of(kind):
        rs = [x for x in by_device["software"].get(slug, []) if x[1]["kind"] == kind and x[1].get("for_unit", True)]
        if not rs:
            return '<span class="meta">none known</span>'
        out = ", ".join(f'<a href="{url}">{html.escape(r["name"])}</a>' for _, r, url, _ in rs[:3])
        return out + (f' and <a href="/tables/software/?device={slug}">{len(rs) - 3} more</a>' if len(rs) > 3 else "")

    text, url = cpu_line(slug, procs)
    add("CPU", text, url)
    tc = procs.get("toolchains", {}).get(procs["devices"][slug]["cpu"]["family"])
    if tc:
        add("Ghidra", f"{tc['ghidra']} ({tc['ghidra_how'].split('; ')[0]})", f"/processors/#{tc['id']}")
    for label, rid in STARTER_ROWS[:2]:
        if readme_value(readme, rid):
            add(label, check.first_clause(readme_value(readme, rid)), f"#{rid}")
    fields.append(f'<dt>Emulator</dt><dd>{rows_of("emulator")}</dd>')
    fields.append(f'<dt>Custom FW</dt><dd>{rows_of("alternative firmware")}</dd>')
    if readme_value(readme, "I13"):
        add("Build in", check.first_clause(readme_value(readme, "I13")), "#I13")
    n = len(by_device["dont-send"].get(slug, []))
    msgs = (f'<a href="/tables/dont-send/?device={slug}">{n} message{"s" if n != 1 else ""} not to send</a>' if n
            else '<span class="meta">no messages listed not to send</span>')
    hz = readme_value(readme, "I12")
    hz = f'<a href="#I12">{html.escape(clip(check.first_clause(hz), STARTER_CLIP))}</a>; ' if hz else ""
    fields.append(f"<dt>Hazards</dt><dd>{hz}{msgs}</dd>")
    dirs = DIRECTORIES
    alt = [f'<a href="https://altstrument.org/devices/{i}">{html.escape(n)}</a>' for n, i in dirs.get("altstrument", {}).get(slug, [])]
    aw = [f'<a href="https://github.com/Lapin/awesome-music-gear-firmware#{a}">{html.escape(lab)}</a>' for lab, a in dirs.get("awesome", {}).get(slug, [])]
    fields.append('<dt>Directories</dt><dd>'
                  + ('altstrument: ' + ", ".join(alt) if alt else '<span class="meta">not on <a href="https://altstrument.org/">altstrument</a></span>')
                  + ' · '
                  + ('awesome list: ' + ", ".join(aw) if aw else '<span class="meta">not on the <a href="https://github.com/Lapin/awesome-music-gear-firmware">awesome list</a></span>')
                  + '</dd>')
    ref = ([f'<a href="https://www.vintagesynth.com/{p}">{html.escape(lab)}</a>' for lab, p in dirs.get("vintagesynth", {}).get(slug, [])],
           [f'<a href="https://en.wikipedia.org/wiki/{urllib.parse.quote(t.replace(" ", "_"))}">{html.escape(t)}</a>' for t in dirs.get("wikipedia", {}).get(slug, [])])
    if ref[0] or ref[1]:
        fields.append('<dt>Reference</dt><dd>' + " · ".join(x for x in (("Vintage Synth Explorer: " + ", ".join(ref[0])) if ref[0] else "",
                                                                     ("Wikipedia: " + ", ".join(ref[1])) if ref[1] else "") if x) + '</dd>')
    kit = sorted((ROOT / slug).glob("ghidra-labels*.csv"))
    if kit:
        def count(f):
            return sum(1 for r in f.read_text(encoding="utf-8").splitlines()[1:] if r.strip() and not r.startswith("#"))
        files = " · ".join(f'<a href="/data/{slug}/{f.name}">{count(f)} labels{(" (" + f.stem[len("ghidra-labels-"):] + ")") if f.stem != "ghidra-labels" else ""}</a>' for f in kit)
        fields.append(f'<dt>Ghidra kit</dt><dd><a href="/{slug}/boot-and-firmware/#ghidra-quick-start">quick start</a> · '
                      f'{files} · <a href="/data/ghidra/import_labels.py">import script</a></dd>')
    fields.append(f'<dt>Start here</dt><dd><a href="/{slug}/boot-and-firmware/">Boot and firmware</a> · '
                  f'<a href="/{slug}/hardware/">Hardware</a> · <a href="/{slug}/midi-undocumented/">Undocumented MIDI</a></dd>')
    return f'<div data-pagefind-ignore><b>Firmware starter</b><dl class="fs">{"".join(fields)}</dl></div>'


def llms_summary(d, readme, procs):
    """A device's line in llms.txt: the firmware facts first, then what it does over MIDI."""
    c = procs["devices"][d["slug"]]["cpu"]
    tc = procs.get("toolchains", {}).get(c["family"])
    parts = [f"CPU {cpu_line(d['slug'], procs)[0]}"]
    if tc:
        parts.append(f"Ghidra {tc['ghidra']}")
    for label, rid in (("program", "I9"), ("update", "I10"), ("custom build", "I13")):
        if readme_value(readme, rid):
            parts.append(f"{label}: {clip(check.first_clause(readme_value(readme, rid)), 90)}")
    parts.append("emulator: " + (", ".join(d["emulator"][:3]) or "none known"))
    if d["custom_fw"]:
        parts.append("custom firmware: " + ", ".join(d["custom_fw"][:3]))
    return "; ".join(parts) + f". MIDI: {clip(d['undocumented'], 140)}"


def related(slug, groups):
    """(other device, why) for every group of [related] in site/capabilities.toml that this device is in."""
    out = {}
    for g in groups:
        if slug in g["devices"]:
            for o in g["devices"]:
                if o != slug:
                    out.setdefault(o, g["why"])
    return list(out.items())


def source_of(r, by_slug, page_map):
    """(URL, provenance tag) of the row or heading a list row points at."""
    f = ROOT / r["device"] / r["file"]
    a = r["anchor"]
    frag = a if re.fullmatch(r"[A-Za-z]{1,3}\d+[a-z]?", a) else slugify(a)
    return page_map[f"{r['device']}/{f.name}"][0] + "#" + frag, row_tag(f, a)


def list_rows(t, by_slug, page_map):
    """The rows of a site/lists file by device name, each with a lasting ID: the device's number and the source row's."""
    seen, out = {}, []
    for r in sorted(t["rows"], key=lambda r: full_name(by_slug[r["device"]]).lower()):
        a = r["anchor"] if re.fullmatch(r"[A-Za-z]{1,3}\d+[a-z]?", r["anchor"]) else "H"
        rid = f"{by_slug[r['device']]['id']}-{a}"
        seen[rid] = seen.get(rid, 0) + 1
        out.append((rid + (f"-{seen[rid]}" if seen[rid] > 1 else ""), r, *source_of(r, by_slug, page_map)))
    return out


def list_json(t, by_slug, page_map):
    keys = [c["key"] for c in t["columns"]]
    return {"title": t["title"], "about": t["about"], "rows": [
        {"id": rid, "device": r["device"], **{k: r[k] for k in keys}, **({"url": r["url"]} if "url" in r else {}), "tag": tag, "source": SITE + url}
        for rid, r, url, tag in list_rows(t, by_slug, page_map)]}


def list_page(t, by_slug, page_map):
    """One site/lists file as a table, with a filter by device and by its 'filter' column."""
    def show(c, v):
        if c.get("code") and "`" not in v and re.match(r"[0-9A-F]{2}( |$)", v):
            v = f"`{v}`"
        return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(v))

    rows, flt = [], t.get("filter")
    for rid, r, url, tag in list_rows(t, by_slug, page_map):
        tds = ""
        for c in t["columns"]:
            v = show(c, r[c["key"]])
            if c.get("link") == "identity_url":   # the identity fact has a row of its own
                if r["identity_anchor"]:
                    iu, itag = source_of({"device": r["device"], "file": r["identity_file"], "anchor": r["identity_anchor"]}, by_slug, page_map)
                    v = f'{v} <a href="{iu}">{html.escape(r["identity_anchor"])}</a> {pills(html.escape(itag))}'
            elif c.get("link"):
                v = f'<a href="{html.escape(r[c["link"]])}">{v}</a>'
            tds += f'<td data-h="{html.escape(c["title"])}">{v}</td>' if r[c["key"]] else "<td></td>"
        rows.append(f'<tr data-device="{r["device"]}" data-kind="{slugify(r[flt]) if flt else ""}">'
                    f'<td><a class="rid" id="{rid}" href="#{rid}">{rid}</a></td>'
                    f'<td><a href="/{r["device"]}/">{html.escape(full_name(by_slug[r["device"]]))}</a></td>{tds}'
                    f'<td><a href="{url}">{html.escape(url.split("#")[1] if len(r["anchor"]) > 5 else r["anchor"])}</a> {pills(html.escape(tag))}</td></tr>')
    devs = sorted({r["device"] for r in t["rows"]}, key=lambda s: full_name(by_slug[s]).lower())
    sel = ('<label>Device <select name="device"><option value="">all</option>'
           + "".join(f'<option value="{s}">{html.escape(full_name(by_slug[s]))}</option>' for s in devs) + "</select></label>")
    if flt:
        title = next(c["title"] for c in t["columns"] if c["key"] == flt)
        sel += (f'<label>{title} <select name="kind"><option value="">all</option>'
                + "".join(f'<option value="{slugify(k)}">{html.escape(k)}</option>' for k in sorted({r[flt] for r in t["rows"]})) + "</select></label>")
    return (f"<h1>{html.escape(t['title'])}</h1><p>{html.escape(t['intro'])}</p>"
            f'<p class="filters" data-pagefind-ignore>{sel} <span id="devcount">{len(rows)}</span> of {len(rows)} rows, {len(devs)} devices</p>'
            '<table id="devtable" class="stack"><thead><tr><th>ID</th><th>Device</th>'
            + "".join(f"<th>{html.escape(c['title'])}</th>" for c in t["columns"]) + "<th>Source</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>")


def readme_row(slug, rid):
    """The value cell of an I row of a device's README, as Markdown ('' if it has none)."""
    m = re.search(rf"^\| {rid} \| [^|]+ \| (.*?) \|", (ROOT / slug / "README.md").read_text(encoding="utf-8"), re.M)
    return m.group(1) if m else ""


def versions_page(devices):
    rows = ""
    for d in sorted(devices, key=lambda d: full_name(d).lower()):
        cols = "".join(f'<td data-h="{h}">' + re.sub(r"</?p>", "", render(readme_row(d["slug"], rid), "", 0, ROOT / d["slug"], {}))
                       + "</td>" for h, rid in (("Released", "I7"), ("Latest official firmware", "I8")))
        rows += f'<tr><td>{d["id"]}</td><td><a href="/{d["slug"]}/">{html.escape(full_name(d))}</a></td>{cols}</tr>'
    return ("<h1>Release years and latest firmware</h1><p>From rows I7 and I8 of each device's overview. \"Not found\" means no source "
            'was found, not that there is none. Some years are announcements or a shop\'s first listing, and for older units the version is the newest one known.</p><table class="stack"><thead><tr><th>ID</th><th>Device</th><th>Released</th>'
            f"<th>Latest official firmware</th></tr></thead><tbody>{rows}</tbody></table>")


def processors_page(devices, procs):
    """The sortable table of site/processors.toml. The order works without scripts (by CPU, then DSP)."""
    def key(col):
        """Named families first, then custom chips, then 'none', then 'not identified'."""
        f = col["family"]
        rank = next((i for i, w in enumerate(("Maker's custom", "Software on", "None", "Not identified"), 1) if f.startswith(w)), 0)
        return f"{rank} {f} {col['part']}".lower()

    def cell(d, col):
        hw = section_url(d["slug"], "hardware.md", "hardware")
        out = f"<b>{html.escape(col['family'])}</b>" + (f"<br>{html.escape(col['part'])}" if col["part"] else "")
        for r in col["rows"]:
            tag = row_tag(ROOT / d["slug"] / "hardware.md", r)
            out += f'<br><span class="meta"><a href="{hw}#{r}">{r}</a> {pills(html.escape(tag))}</span>'
        ems = [f'<a href="{html.escape(e["url"])}">{html.escape(e["name"])}</a> <span class="meta" style="white-space:nowrap">{html.escape(e["match"])}</span>'
               for k in col["chips"] for e in procs["emulators"][k]["found"]]
        none = [k for k in col["chips"] if not procs["emulators"][k]["found"]]
        ems += [f'none found<span class="meta"> for the {html.escape(procs["emulators"][k]["chip"])}</span>' for k in none]
        return out, "<br>".join(dict.fromkeys(ems))

    rows = []
    for d in devices:
        p = procs["devices"][d["slug"]]
        cpu, dsp = key(p["cpu"]), key(p["dsp"])
        cols = "".join(f"<td>{c}</td>" for col in (p["cpu"], p["dsp"]) for c in cell(d, col))
        rows.append((cpu, dsp, full_name(d).lower(),
                     f'<tr data-cpu="{html.escape(cpu)}" data-dsp="{html.escape(dsp)}" data-device="{html.escape(full_name(d).lower())}">'
                     f'<td><a class="rid" id="{d["id"]}" href="#{d["id"]}">{d["id"]}</a></td>'
                     f'<td><a href="/{d["slug"]}/">{html.escape(full_name(d))}</a></td>{cols}</tr>'))
    def head(k, label, on=False):
        return f'<th aria-sort="{"ascending" if on else "none"}"><button data-sort="{k}">{label}</button></th>'
    return ('<h1>Processors</h1><p>Every device by its CPU and by its DSP or sound chip. Press a heading to sort by it, and again '
            "to reverse. Row IDs lead to the fact on the device's hardware page. The emulation columns link to other people's software "
            "that runs code for the chip, or models it, and say how close the match is; <a href=\"#emulations\">what each one covers</a> "
            "and how far along it is, by its own account, is below. A core alone won't run a device's firmware without its peripherals. "
            "\"None found\" means a search turned up nothing. A chip named without a row ID isn't stated on the hardware page: "
            "it follows from what the device is. <a href=\"#toolchains\">The toolchains</a> below give, per CPU family, what reads, "
            "builds and runs its code.</p>"
            '<table id="proctable"><thead><tr><th>ID</th>' + head("device", "Device") + head("cpu", "CPU", True)
            + "<th>CPU emulations</th>" + head("dsp", "DSP or sound chip") + "<th>DSP emulations</th></tr></thead><tbody>"
            + "".join(r[3] for r in sorted(rows)) + "</tbody></table>" + toolchains_table(devices, procs)
            + '<h2 id="emulations">The emulations</h2><table class="stack"><thead><tr><th>ID</th><th>Chip</th><th>Emulation</th><th>Match</th><th>State</th>'
            "<th>What it covers</th></tr></thead><tbody>" + "".join(
                f'<tr><td><a class="rid" id="{k}-{i}" href="#{k}-{i}">{k}-{i}</a></td><td>{html.escape(em["chip"])}</td>'
                f'<td><a href="{html.escape(e["url"])}">{html.escape(e["name"])}</a></td><td>{html.escape(e["match"])}</td>'
                f'<td>{html.escape(e["status"])}</td><td>{html.escape(e["scope"])}</td></tr>'
                for k, em in sorted(procs["emulators"].items(), key=lambda x: x[1]["chip"].lower()) for i, e in enumerate(em["found"], 1))
            + "</tbody></table>" + SORT_JS)


def toolchains_table(devices, procs):
    """Per CPU family: Ghidra's support, other disassemblers, compilers and assemblers, emulator cores, and its devices."""
    def links(es):
        return "<br>".join(f'<a href="{html.escape(e["url"])}">{html.escape(e["name"])}</a>' for e in es) or '<span class="meta">none found</span>'

    count = {}
    for d in devices:
        count[procs["devices"][d["slug"]]["cpu"]["family"]] = count.get(procs["devices"][d["slug"]]["cpu"]["family"], 0) + 1
    rows = "".join(
        f'<tr><td><a class="rid" id="{t["id"]}" href="#{t["id"]}">{t["id"]}</a></td><td>{html.escape(f)}</td>'
        f'<td data-h="Ghidra"><a href="{html.escape(t["ghidra_url"])}">{html.escape(t["ghidra"])}</a><br><span class="meta">{html.escape(t["ghidra_how"])}</span></td>'
        f'<td data-h="Other disassemblers">{links(t["disassemblers"])}</td><td data-h="Compilers and assemblers">{links(t["compilers"])}</td>'
        f'<td data-h="Emulator cores">{links(t["emulators"])}</td><td data-h="Devices">{count.get(f, 0)}</td></tr>'
        for f, t in sorted(procs.get("toolchains", {}).items(), key=lambda x: int(x[1]["id"][1:])))
    return ('<h2 id="toolchains">Toolchains</h2><p>What to read, build and run code with, for each CPU family above. '
            '"Built in" means Ghidra\'s own <a href="https://github.com/NationalSecurityAgency/ghidra/tree/master/Ghidra/Processors">'
            'processor list</a> has it; "Ghidra-Rare module" means a separate install from '
            '<a href="https://github.com/aleph-void/Ghidra-Rare/releases">aleph-void/Ghidra-Rare\'s releases</a>. '
            '<a href="https://github.com/mamedev/mame/blob/master/src/tools/unidasm.cpp">MAME\'s unidasm</a> disassembles every '
            'CPU MAME has a core for, and AS is <a href="http://john.ccac.rwth-aachen.de:8000/as/cpulist.html">Alfred Arnold\'s '
            'macro assembler</a>. Each entry links to where its support is shown. "None found" means we found none, not that there '
            'is none. The CPU emulation column above, and the table below, list the emulations of each exact part.</p>'
            '<table class="stack"><thead><tr><th>ID</th><th>CPU family</th><th>Ghidra</th><th>Other disassemblers</th>'
            f"<th>Compilers and assemblers</th><th>Emulator cores</th><th>Devices</th></tr></thead><tbody>{rows}</tbody></table>")


SORT_JS = """<script>(()=>{const t=document.getElementById('proctable'),b=t.tBodies[0],hs=[...t.querySelectorAll('[data-sort]')];
const sort=(k,down)=>{const then={cpu:'dsp',dsp:'cpu',device:'cpu'}[k],cmp=(x,y,f)=>x.dataset[f].localeCompare(y.dataset[f]);
b.append(...[...b.rows].sort((x,y)=>(down?-1:1)*cmp(x,y,k)||cmp(x,y,then)||cmp(x,y,'device')));
hs.forEach(h=>h.parentNode.setAttribute('aria-sort',h.dataset.sort!==k?'none':down?'descending':'ascending'));};
hs.forEach(h=>h.addEventListener('click',()=>{const k=h.dataset.sort,down=h.parentNode.getAttribute('aria-sort')==='ascending';
sort(k,down);history.replaceState(null,'','?sort='+k+(down?'&down=1':''));}));
const q=new URLSearchParams(location.search),k=q.get('sort');if(hs.some(h=>h.dataset.sort===k))sort(k,q.has('down'));})();</script>"""


def readme_section(name):
    """One '## name' section of the top-level README, heading included."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    m = re.search(rf"^## {re.escape(name)}\n.*?(?=^## |\Z)", text, re.M | re.S)
    if not m:
        raise SystemExit(f"site/about.md wants README section '{name}', which isn't there")
    return m.group(0).strip()


def about_text():
    """site/about.md, with each '<!-- README: Section -->' line replaced by that README section."""
    text = (ROOT / "site" / "about.md").read_text(encoding="utf-8")
    return re.sub(r"^<!-- README: (.+?) -->$", lambda m: readme_section(m.group(1)), text, flags=re.M)


def first_heading(p):
    m = re.search(r"^# (.+)$", p.read_text(encoding="utf-8"), re.M)
    return strip_md(m.group(1)) if m else None


def whats_new(by_slug, n=10):
    """The latest changes, newest first: one per commit that touched a device, a device shown once a day.
    Returns (table row, feed item) pairs."""
    log = git("log", "-400", "--format=@@%ad|%aI|%h|%s", "--date=short", "--name-only")
    seen, out = set(), []
    for chunk in log.split("@@")[1:]:
        head, *files = [x for x in chunk.splitlines() if x.strip()]
        day, when, commit, subject = head.split("|", 3)
        slugs = sorted({f.split("/")[0] for f in files if "/" in f and f.split("/")[0] in by_slug} - {s for s, d in seen if d == day})
        if not slugs:
            continue
        seen.update((s, day) for s in slugs)
        names = ", ".join(f'<a href="/{s}/">{html.escape(by_slug[s]["name"])}</a>' for s in slugs)
        text = subject.split(":", 1)[1].strip() if len(slugs) == 1 and ":" in subject[:40] else subject
        row = f'<tr><td style="white-space:nowrap">{nice_date(day)}</td><td>{names}</td><td>{html.escape(clip(text, 160))}</td></tr>'
        out.append((row, {"when": when, "commit": commit, "slugs": slugs, "text": text,
                          "title": ", ".join(by_slug[s]["name"] for s in slugs) + ": " + clip(text, 90)}))
        if len(out) == n:
            break
    return out


def feed(news):
    """An Atom feed of what's new."""
    entries = "".join(
        f"<entry><title>{html.escape(i['title'])}</title><id>{SITE}/#{i['commit']}-{i['slugs'][0]}</id>"
        f"<updated>{i['when']}</updated><link href=\"{SITE}/{i['slugs'][0]}/\"/>"
        f"<summary>{html.escape(i['text'])}</summary></entry>\n" for _, i in news)
    write("feed.xml", f'<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom">'
          f"<title>{TITLE}: what's new</title><id>{SITE}/</id><link href=\"{SITE}/\"/>"
          f'<link rel="self" href="{SITE}/feed.xml"/><updated>{news[0][1]["when"] if news else BUILD_DATE}</updated>'
          f"<author><name>{TITLE}</name></author>\n{entries}</feed>\n")


def card(rel, title, subtitle, line):
    """A 1200×630 link-preview image."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (1200, 630), "#151515")
    d = ImageDraw.Draw(im)
    f = lambda size: ImageFont.load_default(size=size)
    d.ellipse((60, 60, 140, 140), outline="#dddddd", width=5)
    import math
    for k in range(5):
        a = math.pi * k / 4
        x, y = 100 + 24 * math.cos(a), 100 - 24 * math.sin(a)
        d.ellipse((x - 5, y - 5, x + 5, y + 5), fill="#dddddd")
    d.text((170, 75), TITLE, font=f(44), fill="#dddddd")
    y = 230
    for chunk in wrap(title, 26)[:2]:
        d.text((60, y), chunk, font=f(78), fill="#ffffff")
        y += 92
    for chunk in wrap(subtitle, 52)[:2]:
        d.text((60, y + 10), chunk, font=f(38), fill="#bbbbbb")
        y += 48
    d.text((60, 560), line, font=f(30), fill="#999999")
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    im.save(p, optimize=True)


def wrap(text, width):
    lines, cur = [], ""
    for w in text.split():
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + ([cur] if cur else [])


def publish():
    """Copy _site/ into a clone of the Pages repo beside this one and push it. With GH_TOKEN set, git authenticates
    with that token (e.g. GH_TOKEN=$(gh auth token) uv run site/build.py --publish)."""
    import os
    dest = ROOT.parent / PAGES_REPO.split("/")[1]
    auth = []
    if os.environ.get("GH_TOKEN"):
        auth = ["-c", "credential.helper=",
                "-c", "credential.helper=!f() { echo username=x-access-token; echo password=$GH_TOKEN; }; f"]
    if not dest.exists():
        subprocess.run(["git", *auth, "clone", "-q", f"https://github.com/{PAGES_REPO}.git", str(dest)], check=True)
    elif subprocess.run(["git", "-C", str(dest), "rev-parse", "-q", "--verify", "HEAD"], capture_output=True).returncode == 0:
        subprocess.run(["git", "-C", str(dest), *auth, "pull", "-q", "--ff-only"], check=True)
    for p in dest.iterdir():
        if p.name != ".git":
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    shutil.copytree(OUT, dest, dirs_exist_ok=True)
    (dest / "README.md").write_text(f"# {TITLE}\n\nThe built site for <{SITE}>, generated by `site/build.py` in "
                                    f"[{REPO.split('/', 3)[3]}]({REPO}) from commit {BUILD_COMMIT}. "
                                    "Don't edit here: change the source repo and rebuild.\n", encoding="utf-8")
    g = ["git", "-C", str(dest)]
    subprocess.run([*g, "add", "-A"], check=True)
    if subprocess.run([*g, "diff", "--cached", "--quiet"]).returncode == 0:
        print("publish: nothing changed")
        return
    msg = f"Build from {REPO.split('/', 3)[3]}@{BUILD_COMMIT}"
    subprocess.run([*g, "-c", "user.name=Jonno", "-c", "user.email=jonnosan@gmail.com", "commit", "-q", "-m", msg], check=True)
    subprocess.run([*g, *auth, "push", "-q", "origin", "HEAD:main"], check=True)
    print(f"publish: pushed to {PAGES_REPO}")


def serve():
    import functools
    import http.server
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
    print("serving http://localhost:8000 (Ctrl-C to stop)")
    http.server.ThreadingHTTPServer(("127.0.0.1", 8000), handler).serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--serve", action="store_true")
    ap.add_argument("--publish", action="store_true")
    a = ap.parse_args()
    build()
    if a.publish:
        publish()
    if a.serve:
        serve()
