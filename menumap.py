#!/usr/bin/env python3
"""Read, check and route over the devices' menu-map.md files. Standard library only; reads files, sends nothing.

    python3 menumap.py list DEVICE            every state: name, what you see
    python3 menumap.py route DEVICE STATE     what to press to get there from home, with the bytes to send where
                                              every press has a remote command (--from STATE: start elsewhere;
                                              --unsafe: allow states and moves listed under "Take care"). Warns
                                              about traps: states a script can't leave by itself
    python3 menumap.py json DEVICE            the whole map as JSON
    python3 menumap.py check [DEVICE...]      the checks check.py runs

The format is described in TEMPLATE/menu-map.md. In short: a state is `name` or `group.name`; "From" is a state, a
group (`group.*`) or `any`; "To" is a state, `group.*` (some page of that group, e.g. the last one used), `group.=`
(the state of that group with the same last name), `next` / `prev` (the neighbouring row of the same group; it stops
at the ends, or say `next, wraps`), `same` (it acts, you stay) or `back` (wherever you came from).
"""

import argparse
import heapq
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TAGS = ("documented", "code", "measured", "inferred", "reported")
MAX_OVERVIEW = 25
MERMAID_WORDS = {"click", "state", "note", "class", "classDef", "style", "direction", "href", "end"}
OFF = "off"                       # the reserved state before power-on


def cells(line):
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def sections(text):
    """{heading: [lines]} for the ## sections, code fences kept with their section."""
    found, name, code = {}, None, False
    for line in text.splitlines():
        if line.startswith("```"):
            code = not code
        if not code and line.startswith("## "):
            name = line[3:].strip()
            found[name] = []
        elif name:
            found[name].append(line)
    return found


def tables(lines):
    """Every markdown table in the lines, as a list of dicts keyed by column heading."""
    rows, head, out = [], None, []
    for line in [*lines, ""]:
        if line.startswith("|"):
            c = cells(line)
            if head is None:
                head = c
            elif not all(re.fullmatch(r":?-+:?", x) for x in c):
                rows.append(dict(zip(head, c)))
        elif head is not None:
            out.append((head, rows))
            rows, head = [], None
    return out


def ticked(cell):
    return re.findall(r"`([^`]+)`", cell)


class Map:
    def __init__(self, path):
        self.path, self.device = Path(path), Path(path).parent.name
        sec = sections(self.path.read_text(encoding="utf-8"))
        self.panel = [r for h, t in tables(sec.get("Panel", [])) if "Control" in h for r in t]
        self.rows = [r for h, t in tables(sec.get("States", [])) if "State" in h for r in t]
        self.move_rows = [r for h, t in tables(sec.get("Moves", [])) if "From" in h for r in t]
        self.care = [r for h, t in tables(sec.get("Take care", [])) if "Where" in h for r in t]
        self.overview = sec.get("Overview", [])
        self.names = [(ticked(r["State"]) or ["?"])[0] for r in self.rows]
        self.states = dict(zip(self.names, self.rows))
        self.homes = [n for n, r in self.states.items() if r.get("Path") == "(home)"]
        self.groups = {n.rsplit(".", k)[0] for n in self.names for k in range(1, n.count(".") + 1)}
        self.moves = [{"id": r["ID"], "from": self.sources(r["From"]), "do": r["Do"], "to": r["To"].replace("`", ""),
                       "when": r.get("When", ""), "remote": r.get("Remote", "none"), "tag": r.get("Tag", "")}
                      for r in self.move_rows]
        marked = [x for r in self.care for x in ticked(r["Where"])]
        ids = {w for r in self.care for w in re.findall(r"\bM\d+\w*\b", re.sub(r"`[^`]*`", "", r["Where"]))}
        self.unsafe_moves = ids
        self.unsafe_states = {n for n in self.names for m in marked if self.matches(m, n)}
        self.trap_rows = [r for h, t in tables(sec.get("Remote navigation", [])) if "Trap" in h for r in t]
        self.traps = {n: r for r in self.trap_rows for x in ticked(r["Trap"]) for n in self.names if self.matches(x, n)}

    @staticmethod
    def sources(cell):
        return ticked(cell) or [x.strip() for x in cell.split(",")]

    def members(self, group):
        return [n for n in self.names if n.startswith(group + ".")]

    @staticmethod
    def matches(pattern, node):
        """Does a From pattern cover this node (a state, or `group.*` meaning some unknown page of the group)?"""
        if pattern == "any":
            return node != OFF
        if pattern.endswith(".*"):
            return node == pattern or node.startswith(pattern[:-1])
        return node == pattern

    def targets(self, move, node):
        """Where a move leads from a node; [] where it can't be followed (`back`, next from an unknown page)."""
        to, _, how = move["to"].partition(",")
        if to == "same":
            return [node]
        if to in ("next", "prev"):
            if node.endswith(".*") or "." not in node:
                return []
            page = self.members(node.rsplit(".", 1)[0])
            k = page.index(node) + (1 if to == "next" else -1)
            if "wraps" in how:
                return [page[k % len(page)]]
            return [page[k]] if 0 <= k < len(page) else [node]
        if to.endswith(".="):
            same = to[:-1] + node.rsplit(".", 1)[-1]
            return [same] if same in self.states or same.endswith(".*") else []
        return [] if to == "back" else [to]

    def steps(self, node, unsafe=False):
        for m in self.moves:
            if not unsafe and m["id"] in self.unsafe_moves:
                continue
            if any(self.matches(p, node) for p in m["from"]):
                for t in self.targets(m, node):
                    if t != node and (unsafe or t not in self.unsafe_states):
                        yield m, t

    def route(self, start, goal, unsafe=False):
        """The cheapest list of (move, node reached) from start to goal, counting presses; None if there is none."""
        queue, seen, n = [(0, 0, start, [])], set(), 0
        while queue:
            cost, _, node, path = heapq.heappop(queue)
            if node == goal:
                return path
            if node in seen:
                continue
            seen.add(node)
            for m, t in self.steps(node, unsafe):
                n += 1
                heapq.heappush(queue, (cost + repeat(m["do"])[1], n, t, [*path, (m, t)]))
        return None

    def walk(self, path):
        """The nodes a written Path can end on, or a string saying which step has no move."""
        at = set(self.homes)
        for k, step in enumerate(p.strip() for p in path.replace("`", "").split(",")):
            if k == 0 and step.startswith("power-on:"):
                at = {OFF}
            turn = re.fullmatch(r"(.+) to (?:page|it)", step)
            if turn:
                groups = {n.rsplit(".", 1)[0] for n in at if "." in n}
                ok = {g for g in groups for m in self.moves if repeat(m["do"])[0].split()[0] == turn[1].split()[0]
                      and m["to"].split(",")[0] in ("next", "prev") and any(self.matches(p, g + ".*") for p in m["from"])}
                nxt = {n for g in ok for n in self.members(g)}
            else:
                do, times = repeat(step)
                nxt = {t for n in at for m in self.moves if m["do"] == step
                       and any(self.matches(p, n) for p in m["from"]) for t in self.targets(m, n)}
                if not nxt and times > 1:
                    nxt = at
                    for _ in range(times):
                        nxt = {t for n in nxt for m in self.moves if m["do"] == do
                               and any(self.matches(p, n) for p in m["from"]) for t in self.targets(m, n)}
            if not nxt:
                return f"no move for step {step!r} from {', '.join(sorted(at))}"
            at = nxt
        return at

    def problems(self):
        bad, where = [], f"{self.device}/{self.path.name}"
        add = lambda s: bad.append(f"{where}: {s}")
        for h, need in (("State", self.rows), ("From", self.move_rows), ("Control", self.panel)):
            if not need:
                add(f"no table with a {h!r} column")
        for n in {n for n in self.names if self.names.count(n) > 1}:
            add(f"state {n} is listed twice")
        if not self.homes:
            add("no state has the path (home)")
        known = {*self.names, *(g + ".*" for g in self.groups), OFF, "any"}
        for r in self.rows + self.move_rows + self.care + self.panel + self.trap_rows:
            if not any(t in r.get("Tag", "") for t in TAGS):
                add(f"{r.get('ID')}: no provenance tag")
        ids = [r.get("ID") for r in self.rows + self.move_rows + self.care + self.panel + self.trap_rows]
        for i in sorted({i for i in ids if ids.count(i) > 1}):
            add(f"ID {i} is used twice")
        for m in self.moves:
            for s in m["from"]:
                if s not in known:
                    add(f"{m['id']}: From {s} is not a state")
            to = m["to"].partition(",")[0]
            if to not in {"next", "prev", "same", "back"} | known and not (to.endswith(".=") and to[:-2] in self.groups):
                add(f"{m['id']}: To {to} is not a state")
        for r in self.care:
            for x in ticked(r["Where"]):
                if x not in known:
                    add(f"{r['ID']}: {x} is not a state (backticks in Where mark state names; write a message or a move ID without them)")
        for r in self.trap_rows:
            for x in ticked(r["Trap"]):
                if x not in known:
                    add(f"{r['ID']}: {x} is not a state (backticks in Trap mark state names; write anything else without them)")
            if not r.get("Way out"):
                add(f"{r['ID']}: a trap needs a way out, or \"unknown\"")
        for x in self.unsafe_moves - {m["id"] for m in self.moves}:
            add(f"Take care names move {x}, which isn't in Moves")
        for n, r in self.states.items():
            p = r.get("Path", "")
            if p in ("(home)", "unknown"):
                continue
            end = self.walk(p)
            if isinstance(end, str):
                add(f"{r['ID']} {n}: path: {end}")
            elif not any(n == e or (e.endswith(".*") and n.startswith(e[:-1])) for e in end):
                add(f"{r['ID']} {n}: its path leads to {', '.join(sorted(end))}")
            if not any(self.route(s, n, unsafe=True) is not None for s in [*self.homes, OFF]):
                add(f"{r['ID']} {n}: no chain of moves reaches it (write \"unknown\" as its path if that is the fact)")
        return bad + [f"{where}: {p}" for p in self.overview_problems()]

    def overview_problems(self):
        nodes = set()
        for line in self.overview:
            m = re.match(r"\s*(\S+)\s*-->\s*([^\s:]+)", line)
            if m:
                nodes |= {m[1], m[2]}
        nodes.discard("[*]")
        ok = {re.sub(r"[.-]", "_", n) for n in [*self.names, *self.groups, OFF]}
        if not nodes:
            return ["the overview has no diagram"]
        return [f"overview: {n} is a reserved word in Mermaid" for n in sorted(nodes & MERMAID_WORDS)] + [
            f"overview: {n} is not a state or group" for n in sorted(nodes - ok)] + (
            [f"overview: {len(nodes)} boxes, {MAX_OVERVIEW} at most"] if len(nodes) > MAX_OVERVIEW else [])


def repeat(do):
    m = re.fullmatch(r"(.+) x(\d+)", do)
    return (m[1], int(m[2])) if m else (do, 1)


def squeeze(path):
    """Join runs of the same single press: WHEEL up, WHEEL up, ... -> WHEEL up x5."""
    out = []
    for m, t in path:
        if out and out[-1][0] is m:
            out[-1] = (m, t, out[-1][2] + 1)
        else:
            out.append((m, t, 1))
    return out


def trap_warnings(mp, nodes):
    rows = {r["ID"]: (n, r) for n in nodes for r in [mp.traps.get(n)] if r}
    return [f"TRAP: a script can't leave {n} by itself: {r.get('Why', '')}. Way out: {r['Way out']}" for n, r in rows.values()]


def cmd_route(mp, goal, start, unsafe):
    if goal not in mp.states:
        near = [n for n in mp.names if goal in n]
        return f"no state {goal!r} in {mp.device}" + (f"; did you mean {', '.join(near)}?" if near else ""), 2
    if goal in mp.unsafe_states and not unsafe:
        return f"{goal} is listed under \"Take care\" in {mp.path.name}; read that first, then use --unsafe", 1
    path, frm = None, None
    for frm in [start] if start else [*mp.homes, OFF]:
        path = mp.route(frm, goal, unsafe)
        if path is not None:
            break
    if path is None:
        if mp.route(start or mp.homes[0], goal, True) is not None:
            return f"the only way to {goal} uses a move listed under \"Take care\"; read that first, then use --unsafe", 1
        return f"no known way to {goal}", 1
    out = [f"from {frm}:"]
    remote = all(ticked(m["remote"]) for m, _ in path)
    for k, (m, t, n) in enumerate(squeeze(path), 1):
        out.append(f"{k:3d}. {m['do']}{f' x{n}' if n > 1 else ''}  -> {t}" + (f"   ({m['when']})" if m["when"] else ""))
        if remote:
            do, times = repeat(m["do"])
            out.append(f"       send {ticked(m['remote'])[0]}" + (f"  x{n * times}" if n * times > 1 else ""))
    out.append(f"you should see: {mp.states[goal].get('You see', '')}")
    out.append("remote: every step can be sent" if remote else "remote: no, at least one step needs a hand on the panel")
    return "\n".join(out + trap_warnings(mp, [t for _, t in path])), 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("list", "json"):
        sub.add_parser(name).add_argument("device")
    r = sub.add_parser("route")
    r.add_argument("device")
    r.add_argument("state")
    r.add_argument("--from", dest="start")
    r.add_argument("--unsafe", action="store_true")
    sub.add_parser("check").add_argument("device", nargs="*")
    a = ap.parse_args()
    if a.cmd == "check":
        devices = a.device or sorted(p.parent.name for p in ROOT.glob("*/menu-map.md") if p.parent.name != "TEMPLATE")
        bad = [p for d in devices for p in Map(ROOT / d / "menu-map.md").problems()]
        print("\n".join([*bad, f"menumap: {len(bad)} problems" if bad else "menumap: ok"]))
        return 1 if bad else 0
    f = ROOT / a.device / "menu-map.md"
    if not f.exists():
        print(f"{a.device} has no menu map yet")
        return 2
    mp = Map(f)
    if a.cmd == "list":
        for n, row in mp.states.items():
            print(f"{n:32s} {'[trap] ' if n in mp.traps else ''}{row.get('You see', '')}")
    elif a.cmd == "json":
        print(json.dumps({"device": mp.device, "home": mp.homes, "panel": mp.panel, "states": mp.states,
                          "moves": mp.moves, "take_care": mp.care, "traps": mp.trap_rows}, ensure_ascii=False, indent=1))
    else:
        text, code = cmd_route(mp, a.state, a.start, a.unsafe)
        print(text)
        return code
    return 0


if __name__ == "__main__":
    sys.exit(main())
