# /// script
# requires-python = ">=3.11"
# dependencies = ["markdown>=3.5", "pagefind[extended]>=1.1", "pillow>=10.1"]
# ///
"""Build the jamtronix wiki (https://wiki.jamtronix.com) from this repo.

    uv run site/build.py              # build into _site/
    uv run site/build.py --serve      # build, then serve _site/ on http://localhost:8000
    uv run site/build.py --publish    # build, then push _site/ to the Pages repo (needs push access)

Every page is generated from the Markdown in this repo: one page per device (its eight files as sections), the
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
TAGLINE = "undocumented MIDI and hardware details"
SECTIONS = [("README.md", "overview", "Overview"), ("midi-documented.md", "midi-documented", "Documented MIDI"),
            ("midi-undocumented.md", "midi-undocumented", "Undocumented MIDI"), ("hardware.md", "hardware", "Hardware"),
            ("boot-and-firmware.md", "boot-and-firmware", "Boot and firmware"),
            ("file-formats.md", "file-formats", "File formats"), ("menu-map.md", "menu-map", "Menu map"),
            ("sources.md", "sources", "Sources")]
SECTION_ABOUT = {"overview": "what the device is, the firmware studied, the state of each part",
                 "midi-documented": "the maker's MIDI documents restated, and where the unit differs",
                 "midi-undocumented": "what the firmware accepts or sends beyond the documents",
                 "hardware": "specifications, chips, memory map",
                 "boot-and-firmware": "flash layout, boot, power-on keys, update and recovery",
                 "file-formats": "files and data the device stores or exchanges",
                 "menu-map": "every panel state and the moves between them",
                 "sources": "documents, firmware builds read, prior art"}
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


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def strip_md(text):
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return re.sub(r"[*`]", "", text).strip()


# ---------- what the tags say ----------

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
STATUS = {"unit": ("●", "tried on a unit"), "firmware": ("◐", "firmware read"), "documents": ("○", "documents only")}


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
    """How far a device was studied, read from its tags: tried on a unit (any dated 'measured'), firmware read (any
    'code'), or documents only. Returns (key, first day, last day)."""
    days, code = [], False
    for f in folder.glob("*.md"):
        for _, _, spot in check.tag_spots(f):
            days += measured_days(spot)
            code = code or bool(re.search(r"\bcode\b", spot))
    if days:
        return "unit", min(days), max(days)
    return ("firmware" if code else "documents"), None, None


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


# ---------- the top-level README's device table ----------

def devices_from_readme():
    rows, head = [], None
    for line in (ROOT / "README.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("| ID | Device |"):
            head = cells(line)
        elif head and re.match(r"\| D\d+ ", line):
            c = dict(zip(head, cells(line)))
            m = re.search(r"\[([^\]]+)\]\(([^)/]+)/\)", c["Device"])
            rows.append({"slug": m.group(2), "name": m.group(1), "maker": strip_md(c["Maker"]),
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
    out, head = [], None
    for line in md_text.splitlines():
        if line.startswith("|") and head is None:
            head = [h.lower() for h in cells(line)]
            out.append(line)
            continue
        if line.startswith("|") and head is not None:
            if re.match(r"^\|[\s:|-]+\|?$", line):
                out.append(line)
                continue
            c = cells(line)
            if head and head[0] == "id" and c and re.fullmatch(r"[A-Za-z]{1,3}\d+[a-z]?", c[0]):
                aid = f"{anchor_prefix}-{c[0]}" if anchor_prefix else c[0]
                c[0] = f'<a class="rid" id="{aid}" href="#{aid}">{c[0]}</a>'
            c = [pills(x) if i < len(head) and head[i] in TAG_COLUMNS else x for i, x in enumerate(c)]
            out.append("| " + " | ".join(c) + " |")
            continue
        head = None
        out.append(re.sub(r"\((" + "|".join(TAGS) + r")([;,)][^)]*)?\)",
                          lambda m: "(" + pills(m.group(0)[1:-1]) + ")", line))
    return "\n".join(out)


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
           'm.initialize({startOnLoad:true,securityLevel:"strict",'
           'theme:matchMedia("(prefers-color-scheme: dark)").matches?"dark":"default"});</script>')


def mermaid(body):
    """Mermaid diagrams drawn in the browser: the fenced source becomes a <pre class="mermaid"> block."""
    return re.sub(r'<pre><code class="language-mermaid">(.*?)</code></pre>',
                  lambda m: f'<pre class="mermaid">{m.group(1)}</pre>', body, flags=re.S)


def render(md_text, anchor_prefix, demote, here_dir, page_map, heading_prefix=""):
    md = markdown.Markdown(extensions=["tables", "fenced_code", "toc", "sane_lists"],
                           extension_configs={"toc": {"slugify": lambda v, s: (heading_prefix + slugify(v))}})
    body = md.convert(prepare(md_text, anchor_prefix))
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
header b a{text-decoration:none}nav a{margin-right:.8em}footer{border-top:1px solid var(--line);margin-top:3rem;padding:.6rem 0}
table{border-collapse:collapse;margin:.6rem 0;font-size:.93em}td,th{border:1px solid var(--line);padding:.2rem .45rem;vertical-align:top;text-align:left}
th{background:var(--hi)}tr:target{background:#ff03}code{font-size:.92em}pre{background:var(--hi);padding:.5rem;overflow:auto}
.t{display:inline-block;padding:0 .4em;border-radius:.7em;font-size:.82em;color:#fff;white-space:nowrap}
.t-documented{background:#6b6b6b}.t-code{background:#2563eb}.t-measured{background:#15803d}.t-reported{background:#7c3aed}.t-inferred{background:#b45309}
.rid{text-decoration:none;font-family:ui-monospace,monospace}.meta{color:var(--mut);font-size:.9em}
#toc a{margin-right:.7em}#filter button{font:inherit;margin-right:.3em;padding:.1rem .4rem;border:1px solid var(--line);border-radius:.3rem;background:var(--bg);color:var(--fg);cursor:pointer}#filter button.on{outline:2px solid var(--fg)}#filter{position:sticky;top:0;background:var(--bg);padding:.3rem 0;z-index:1}
.hide{display:none}.tw{overflow-x:auto}
.tabs{display:flex;flex-wrap:wrap;gap:.2rem;margin:.5rem 0;border-bottom:1px solid var(--line)}
.tabs a{padding:.2rem .55rem;text-decoration:none;border:1px solid transparent;border-bottom:none;border-radius:.3rem .3rem 0 0}
.tabs a.on{border-color:var(--line);background:var(--hi);font-weight:600}.tabs a:hover{background:var(--hi)}
.box{border:1px solid var(--line);border-radius:.4rem;padding:.4rem .8rem;margin:.6rem 0;background:var(--hi)}
.hl{opacity:0;text-decoration:none;margin-left:.3em;font-weight:normal}h2:hover .hl,h3:hover .hl,h4:hover .hl{opacity:.6}
.grid{display:block}@media(min-width:1150px){body.wide{max-width:90rem}.grid{display:grid;grid-template-columns:minmax(0,1fr) 15rem;gap:2rem}
#toc{position:sticky;top:.5rem;max-height:96vh;overflow:auto;order:2}}#toc{font-size:.88em}#toc ul{padding-left:1em;margin:.2rem 0}
#toc summary{cursor:pointer;color:var(--mut)}select{font:inherit;max-width:13em}.filters{margin:.4rem 0}.filters label{margin-right:.8em}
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
const fl=document.querySelectorAll('.filters select');if(fl.length){const run=()=>{const want={};fl.forEach(x=>want[x.name]=x.value);let n=0;
document.querySelectorAll('#devtable tbody tr').forEach(r=>{const ok=Object.entries(want).every(([k,v])=>!v||(' '+r.dataset[k]+' ').includes(' '+v+' '));
r.classList.toggle('hide',!ok);n+=ok;});document.getElementById('devcount').textContent=n;};fl.forEach(x=>x.addEventListener('change',run));}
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


def page(path, title, body, description="", modified=None, extra_head="", search=True, image="/og/site.png"):
    canon = SITE + path
    body = body.replace("<table>", '<div class="tw"><table>').replace("</table>", "</table></div>")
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
                  '()=>new PagefindUI({element:"#search",showSubResults:true,showImages:false}))</script>') if search else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} · {TITLE}</title><meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{canon}"><link rel="icon" href="{FAVICON}"><style>{CSS}</style>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>{og}{extra_head}</head><body{' class="wide"' if toc else ''}>
<header><b><a href="/">{TITLE}</a></b> — {TAGLINE}
<nav><a href="/devices/">Devices</a><a href="/makers/">Makers</a><a href="/capabilities/">Capabilities</a><a href="/patched-firmware/">Patched firmware</a><a href="/topics/">Topics</a><a href="/contributing/">Contributing</a><a href="/about/">About</a></nav>
{search_box}</header>
<div class="grid">{toc}<main data-pagefind-body>{body}</main></div>
<footer>CC0 · source: <a href="{REPO}">{REPO.removeprefix('https://')}</a> · built {nice_date(BUILD_DATE)} from {BUILD_COMMIT}</footer>
<script>{JS}</script>{MERMAID if 'class="mermaid"' in body else ""}</body></html>"""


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
    cpu_family = caps.get("cpu-family", {})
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
        if p.name not in ("README.md", "CONTRIBUTING.md"):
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
        dates = {url: last_change(f) for f, url, _, _ in pages}
        mod, commit = max(dates.values())
        d["study"] = study(folder)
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
            if i == 0:
                key, first, last = d["study"]
                mark, label = STATUS[key]
                when = f" ({span(first, last)})" if first else ""
                fw = re.search(r"\| I3 \| [^|]+\| (.+?) \|", text)
                box = (f'<div class="box"><b>{mark} {label.capitalize()}</b>{when}'
                       + (f' · firmware studied: {html.escape(clip(strip_md(fw.group(1)), 120))}' if fw and key != "documents" else "")
                       + f'<br>Start here: {html.escape(clip(d["undocumented"], 220))} → <a href="/{slug}/midi-undocumented/">Undocumented MIDI</a>'
                       + (f'<br><span class="meta">Also known as: {html.escape(", ".join(d["aliases"]))}</span>' if d["aliases"] else "")
                       + "</div>")
                body = re.sub(r"(</h1>)", r"\1" + box.replace("\\", "\\\\"), body, count=1)
            page_title = page_title_of(title, name, i)
            write(url.lstrip("/") + "index.html", page(url, page_title, head + (filt if 'class="t t-' in body else "") + body + nav,
                                                       desc if not i else f"{title}: {about}", fmod, image=f"/og/{slug}.png"))
            write(url.lstrip("/") + "index.md", text)
            sitemap.append((url, fmod))
        mm = folder / "menu-map.md"
        if mm.exists():
            mp = menumap.Map(mm)
            write(f"data/{slug}/menu-map.json", json.dumps(
                {"device": slug, "home": mp.homes, "panel": mp.panel, "states": mp.states, "moves": mp.moves,
                 "take_care": mp.care, "traps": mp.trap_rows}, ensure_ascii=False, indent=1))
        mine = [k for k, c in caps.get("capabilities", {}).items() if slug in c.get("devices", [])]
        data_devices.append({**d, "cpu_family": cpu_family.get(slug, ""), "capabilities": mine,
                             "last_changed": mod, "commit": commit, "url": f"{SITE}/{slug}/",
                             "pages": [{"title": n, "url": SITE + u, "markdown": f"{SITE}{u}index.md"} for _, u, n, _ in pages],
                             "source": f"{REPO}/tree/main/{slug}"})
        key = d["study"][0]
        card(f"og/{slug}.png", title, clip(d["undocumented"], 100), f"{STATUS[key][1].capitalize()} · {clip(d['cpu'], 60)}")
        llms_devices.append(f"- [{title}]({SITE}/{slug}/index.md): {desc[:160]}")
        d["mod"] = mod

    # home: search, then the device table with filters, then what's new
    news = whats_new(by_slug, 20)
    capmap = {k: c for k, c in caps.get("capabilities", {}).items()}
    def opts(name, label, values):
        return (f'<label>{label} <select name="{name}"><option value="">all</option>'
                + "".join(f'<option value="{html.escape(v)}">{html.escape(t)}</option>' for v, t in values) + "</select></label>")
    filters = ('<p class="filters" data-pagefind-ignore>'
               + opts("maker", "Maker", [(maker_slug(m), m) for m in sorted({d["maker"] for d in devices}, key=str.lower)])
               + opts("cpu", "CPU family", [(slugify(f), f) for f in sorted(set(cpu_family.values()))])
               + opts("caps", "Capability", [(k, c["title"]) for k, c in capmap.items()])
               + opts("status", "Status", [(k, f"{m} {l}") for k, (m, l) in STATUS.items()]) + "</p>")
    rows = "".join(
        f'<tr data-maker="{maker_slug(d["maker"])}" data-cpu="{slugify(cpu_family.get(d["slug"], ""))}" '
        f'data-caps="{" ".join(k for k, c in capmap.items() if d["slug"] in c["devices"])}" data-status="{d["study"][0]}">'
        f'<td><a href="/{d["slug"]}/">{html.escape(d["name"])}</a></td><td>{html.escape(d["maker"])}</td>'
        f'<td style="white-space:nowrap" title="{STATUS[d["study"][0]][1]}">{STATUS[d["study"][0]][0]} {STATUS[d["study"][0]][1]}</td>'
        f'<td>{html.escape(clip(d["undocumented"], 160))}</td></tr>'
        for d in sorted(devices, key=lambda x: x["name"].lower()))
    home = (f"<h1>{TITLE}</h1><p>What music hardware does over MIDI beyond what its makers documented, and how it is put "
            f"together. Every fact carries a provenance tag: {' '.join(pill(t) for t in TAGS)} "
            f'(<a href="/about/#provenance">what they mean</a>).</p>'
            f'<h2 id="devices">Devices (<span id="devcount">{len(devices)}</span> of {len(devices)})</h2>{filters}'
            f'<table id="devtable"><thead><tr><th>Device</th><th>Maker</th><th>Status</th><th>What\'s interesting</th></tr></thead>'
            f"<tbody>{rows}</tbody></table>"
            f'<h2 id="new">What\'s new</h2><table><tbody>{"".join(r for r, _ in news[:5])}</tbody></table>'
            f'<p class="meta"><a href="/feed.xml">Feed (Atom)</a> of the latest {len(news)} changes</p>')
    write("index.html", page("/", f"{TITLE}: {TAGLINE}", home, "Undocumented MIDI, hardware and firmware details of music "
                             "gear, with a provenance tag on every fact.", BUILD_DATE))
    sitemap.append(("/", BUILD_DATE))
    feed(news)

    # devices: one list, full names
    lst = "".join(f'<li><a href="/{d["slug"]}/">{html.escape(full_name(d))}</a></li>'
                  for d in sorted(devices, key=lambda x: (x["maker"] + " " + x["name"]).lower()))
    write("devices/index.html", page("/devices/", "Devices", f"<h1>Devices ({len(devices)})</h1><ul>{lst}</ul>", "Every device, by full name"))
    sitemap.append(("/devices/", BUILD_DATE))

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
    fams = {}
    for s, f in cpu_family.items():
        fams.setdefault(f, []).append(s)
    cpu = "".join(f"<h3>{html.escape(f)}</h3><ul>" + "".join(
        f'<li><a href="/{s}/">{html.escape(full_name(by_slug[s]))}</a> — {html.escape(by_slug[s]["cpu"])}</li>'
        for s in sorted(ss)) + "</ul>" for f, ss in sorted(fams.items()))
    write("capabilities/index.html", page("/capabilities/", "Capabilities",
                                          f"<h1>Capabilities</h1><ul>{''.join(idx)}</ul><h2 id=\"table\">Every device</h2>{matrix}<h2 id=\"cpu\">By CPU family</h2>{cpu}",
                                          "Devices by capability and by CPU family"))

    # patched firmware
    items = []
    for rel in caps.get("patched-firmware", {}).get("pages", []):
        f = ROOT / rel
        sl = rel.split("/")[0]
        first = next(b for b in re.split(r"\n\s*\n", f.read_text(encoding="utf-8")) if b.strip() and not b.startswith("#"))
        fm, _ = last_change(f)
        items.append(f'<h2><a href="/{sl}/{f.stem}/">{html.escape(first_heading(f) or f.stem)}</a></h2>'
                     f'<p class="meta">{html.escape(full_name(by_slug[sl]))} · last changed {nice_date(fm)}</p>'
                     + render(first, "", 0, f.parent, page_map))
    write("patched-firmware/index.html", page("/patched-firmware/", "Patched firmware",
          "<h1>Patched firmware</h1><p>Firmware written or patched by this project. None of it is a maker's release; each page "
          "says what it adds, how it was built and what was tried on a unit. No images are published here.</p>" + "".join(items),
          "Firmware written or patched by this project"))
    sitemap.append(("/patched-firmware/", BUILD_DATE))

    # topics, about, contributing
    idx = []
    for p in topics:
        pm, _ = last_change(p)
        t = first_heading(p) or p.stem
        write(f"topics/{p.stem}/index.html", page(f"/topics/{p.stem}/", t, render(p.read_text(encoding="utf-8"), "", 0, ROOT, page_map), t, pm))
        write(f"topics/{p.stem}/index.md", p.read_text(encoding="utf-8"))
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
        write(url.strip("/") + "/index.md", text)
        sitemap.append((url, pm))

    # agents and crawlers
    write("data/devices.json", json.dumps(data_devices, ensure_ascii=False, indent=1))
    write("llms.txt", f"# {TITLE}\n\n> Undocumented MIDI, hardware and firmware details of music gear, with a provenance tag "
          "(documented, code, measured, reported, inferred) on every fact. CC0. Every page is also served as "
          "Markdown at <page>/index.md.\n\n## Devices\n\n" + "\n".join(llms_devices)
          + f"\n\n## Data\n\n- [Device index (JSON)]({SITE}/data/devices.json): maker, CPU, status, capabilities, dates\n"
          f"- Menu maps (JSON): {SITE}/data/<device>/menu-map.json\n\n## About\n\n- [How this is made, provenance tags]({SITE}/about/index.md)\n"
          f"- [Contributing]({SITE}/contributing/index.md)\n- [Source repository]({REPO})\n")
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"<url><loc>{SITE}{u}</loc><lastmod>{m}</lastmod></url>\n" for u, m in sitemap) + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    card("og/site.png", "Undocumented MIDI and hardware details", f"{len(devices)} devices, every fact tagged with its provenance",
         "wiki.jamtronix.com · CC0")
    write("CNAME", "wiki.jamtronix.com\n")
    write(".nojekyll", "")
    write("404.html", page("/404.html", "Not found", '<h1>Not found</h1><p><a href="/">Back to the device list</a></p>', search=False))

    subprocess.run([sys.executable, "-m", "pagefind", "--site", str(OUT), "--silent"], check=True)
    print(f"built {OUT.relative_to(ROOT)}/: {len(devices)} devices, {len(makers)} makers, "
          f"{len(caps.get('capabilities', {}))} capabilities, {len(topics)} topics, {len(sitemap)} sitemap entries")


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
