# /// script
# requires-python = ">=3.11"
# dependencies = ["markdown>=3.5", "pagefind[extended]>=1.1"]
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


def maker_slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def strip_md(text):
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return re.sub(r"[*`]", "", text).strip()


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
#toc a{margin-right:.7em}#filter button{font:inherit;margin-right:.3em}#filter button.on{font-weight:bold}
.hide{display:none}pre.mermaid{background:none;text-align:center}#search{margin:.4rem 0;--pagefind-ui-text:var(--fg);--pagefind-ui-primary:var(--fg);--pagefind-ui-background:var(--bg);--pagefind-ui-border:var(--line);--pagefind-ui-tag:var(--hi);--pagefind-ui-font:inherit;--pagefind-ui-scale:.8}
"""

JS = """
(()=>{const f=document.getElementById('filter');if(f){f.addEventListener('click',e=>{const t=e.target.dataset.tag;if(t===undefined)return;
f.querySelectorAll('button').forEach(b=>b.classList.toggle('on',b===e.target));
document.querySelectorAll('main table tbody tr').forEach(r=>{r.classList.toggle('hide',!!t&&!r.querySelector('.t-'+t))});});}
const rp=document.getElementById('report');if(rp){rp.addEventListener('click',()=>{const u=new URL(rp.href);
const row=location.hash?(' '+location.hash.slice(1)):'';u.searchParams.set('title',rp.dataset.title+row+': ');
u.searchParams.set('body','Page: '+location.href+'\\n\\nWhat is wrong, and how you know:\\n');rp.href=u.toString();});}})();
"""


def page(path, title, body, description="", modified=None, extra_head="", search=True):
    canon = SITE + path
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
<link rel="canonical" href="{canon}"><style>{CSS}</style>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>{extra_head}</head><body>
<header><b><a href="/">{TITLE}</a></b> — {TAGLINE}
<nav><a href="/devices/">Devices</a><a href="/makers/">Makers</a><a href="/capabilities/">Capabilities</a><a href="/topics/">Topics</a><a href="/contributing/">Contributing</a><a href="/about/">About</a></nav>
{search_box}</header>
<main data-pagefind-body>{body}</main>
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
            + "".join(f'<button data-tag="{t}">{pill(t)}</button>' for t in TAGS) + "</p>")

    # device pages: one per file, each ending in a table of the device's pages
    for d in devices:
        slug, folder = d["slug"], ROOT / d["slug"]
        title = f"{d['maker']} {d['name']}"
        intro = (folder / "README.md").read_text(encoding="utf-8")
        m = re.search(r"\| I2 \| [^|]+\| (.+?) \|", intro)
        desc = strip_md(m.group(1))[:250] if m else title
        pages = [(folder / fname, section_url(slug, fname, sec), name, SECTION_ABOUT[sec]) for fname, sec, name in SECTIONS]
        pages += [(p, f"/{slug}/{p.stem}/", first_heading(p) or p.stem, "a page of its own") for p in extras[slug]]
        dates = {url: last_change(f) for f, url, _, _ in pages}
        mod, commit = max(dates.values())
        for i, (f, url, name, about) in enumerate(pages):
            fmod, fcommit = dates[url]
            text = f.read_text(encoding="utf-8")
            here = name if i else "Overview"
            rows = "".join(
                f'<tr><td><a class="rid" id="page-P{j + 1}" href="#page-P{j + 1}">P{j + 1}</a></td><td>'
                + (f"<b>{html.escape(n if j else 'Overview')}</b>" if u == url else f'<a href="{u}">{html.escape(n if j else "Overview")}</a>')
                + f"</td><td>{html.escape(a)}</td><td>{nice_date(dates[u][0])}</td></tr>"
                for j, (_, u, n, a) in enumerate(pages))
            nav = (f'<h2 id="pages">{html.escape(d["name"])} pages</h2><table><thead><tr><th>ID</th><th>Page</th><th>What it covers</th>'
                   f"<th>Last changed</th></tr></thead><tbody>{rows}</tbody></table>")
            crumb = (f'<a href="/makers/{maker_slug(d["maker"])}/">{html.escape(d["maker"])}</a> › '
                     + (f'<a href="/{slug}/">{html.escape(d["name"])}</a> › {html.escape(here)}' if i else html.escape(d["name"])))
            head = (f'<p class="meta">{crumb} · last changed {nice_date(fmod)} ({fcommit}) · '
                    f'<a id="report" data-title="{html.escape(d["name"] + " " + here)}" href="{REPO}/issues/new">Report a problem</a>'
                    f' · <a href="{REPO}/blob/main/{slug}/{f.name}">GitHub</a> · <a href="{url}index.md">Markdown</a>'
                    + (f' · <a href="/data/{slug}/menu-map.json">menu map JSON</a>' if f.name == "menu-map.md" else "")
                    + f' · <a href="#pages">all {html.escape(d["name"])} pages</a></p>')
            body = render(text, "", 0, folder, page_map)
            page_title = title if not i else f"{title}: {name}"
            write(url.lstrip("/") + "index.html", page(url, page_title, head + (filt if 'class="t t-' in body else "") + body + nav,
                                                       desc if not i else f"{title}: {about}", fmod))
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
        llms_devices.append(f"- [{title}]({SITE}/{slug}/index.md): {desc[:160]}")
        d["mod"] = mod

    # home: what's new + device index
    new_rows = whats_new(by_slug)
    rows = "".join(f'<tr><td><a href="/{d["slug"]}/">{html.escape(d["name"])}</a></td><td>{html.escape(d["maker"])}</td>'
                   f'<td>{html.escape(d["cpu"])}</td><td>{html.escape(d["undocumented"][:180])}</td><td>{d["mod"]}</td></tr>'
                   for d in sorted(devices, key=lambda x: x["name"].lower()))
    home = (f"<h1>{TITLE}</h1><p>What music hardware does over MIDI beyond what its makers documented, and how it is put "
            f"together. Every fact carries a provenance tag: {' '.join(pill(t) for t in TAGS)} "
            f'(<a href="/about/#provenance">what they mean</a>).</p>'
            f"<h2>What's new</h2><table><tbody>{new_rows}</tbody></table>"
            f"<h2>Devices ({len(devices)})</h2><table><thead><tr><th>Device</th><th>Maker</th><th>CPU</th>"
            f"<th>Undocumented found</th><th>Updated</th></tr></thead><tbody>{rows}</tbody></table>")
    write("index.html", page("/", f"{TITLE}: {TAGLINE}", home, "Undocumented MIDI, hardware and firmware details of music "
                             "gear, with a provenance tag on every fact.", BUILD_DATE))
    sitemap.append(("/", BUILD_DATE))

    # devices: one list, full names
    lst = "".join(f'<li><a href="/{d["slug"]}/">{html.escape(d["maker"] + " " + d["name"])}</a></li>'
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

    # capabilities and CPU families
    idx = []
    for key, c in caps.get("capabilities", {}).items():
        lst = "".join(f'<li><a href="/{s}/">{html.escape(by_slug[s]["maker"] + " " + by_slug[s]["name"])}</a></li>'
                      for s in c["devices"])
        body = (f"<h1>{html.escape(c['title'])}</h1><p>{html.escape(c.get('about', ''))}</p><ul>{lst}</ul>"
                "<p class=\"meta\">A summary: the facts, with their provenance tags, are on each device's page.</p>")
        write(f"capabilities/{key}/index.html", page(f"/capabilities/{key}/", c["title"], body, c.get("about", "")))
        idx.append(f'<li><a href="/capabilities/{key}/">{html.escape(c["title"])}</a> ({len(c["devices"])})</li>')
        sitemap.append((f"/capabilities/{key}/", BUILD_DATE))
    fams = {}
    for s, f in cpu_family.items():
        fams.setdefault(f, []).append(s)
    cpu = "".join(f"<h3>{html.escape(f)}</h3><ul>" + "".join(
        f'<li><a href="/{s}/">{html.escape(by_slug[s]["maker"] + " " + by_slug[s]["name"])}</a> — {html.escape(by_slug[s]["cpu"])}</li>'
        for s in sorted(ss)) + "</ul>" for f, ss in sorted(fams.items()))
    write("capabilities/index.html", page("/capabilities/", "Capabilities",
                                          f"<h1>Capabilities</h1><ul>{''.join(idx)}</ul><h2 id=\"cpu\">By CPU family</h2>{cpu}",
                                          "Devices by capability and by CPU family"))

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
    """The latest changes, newest first: one row per commit that touched a device, a device shown once a day."""
    log = git("log", "-300", "--format=@@%ad|%h|%s", "--date=short", "--name-only")
    seen, rows = set(), []
    for chunk in log.split("@@")[1:]:
        head, *files = [x for x in chunk.splitlines() if x.strip()]
        day, commit, subject = head.split("|", 2)
        slugs = sorted({f.split("/")[0] for f in files if "/" in f and f.split("/")[0] in by_slug} - {s for s, d in seen if d == day})
        if not slugs:
            continue
        seen.update((s, day) for s in slugs)
        names = ", ".join(f'<a href="/{s}/">{html.escape(by_slug[s]["name"])}</a>' for s in slugs)
        text = subject
        if len(slugs) == 1 and ":" in subject[:40]:
            text = subject.split(":", 1)[1].strip()
        rows.append(f'<tr><td style="white-space:nowrap">{nice_date(day)}</td><td>{names}</td><td>{html.escape(text[:160])}</td></tr>')
        if len(rows) == n:
            break
    return "".join(rows)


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
