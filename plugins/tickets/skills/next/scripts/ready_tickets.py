#!/usr/bin/env python3
"""Rank open tickets in a folder of Markdown tickets with YAML frontmatter.

Finds the tickets folder, reads every *.md file in it, and prints every
ticket that isn't closed: READY ones (all deps closed) first, sorted by
relevance score (lower = more relevant), then BLOCKED ones.

Folder lookup, first match wins:
  1. --dir PATH
  2. $TICKETS_DIR
  3. Tickets/, tickets/ or .tickets/ in the current directory or any parent

Only the Python standard library is used. PyYAML is used if installed,
otherwise a small parser handles the common frontmatter shapes
(scalars, inline [a, b] lists and block "- a" lists).

Recognised frontmatter (all optional):
  id        defaults to the file name without .md
  status    open | in_progress | closed (synonyms below; override with
            $TICKETS_DONE_STATUSES / $TICKETS_ACTIVE_STATUSES, comma-separated)
  priority  0-9 (lower = more urgent), P1, or high/medium/low; default 2
  deps      ids this ticket waits on
  parent    id of the parent ticket/epic
  type      task, bug, chore, feature, epic, ...
  tags      list; an "idea" tag lowers the ranking
  machine   where the work has to happen (shown, not scored)
Title: the first "# " heading, else the "title" field, else the id.
"""
import argparse
import glob
import json
import os
import re
import sys

DONE = {"closed", "done", "resolved", "complete", "completed", "cancelled",
        "canceled", "wontfix", "won't fix", "archived", "duplicate"}
ACTIVE = {"in_progress", "in-progress", "in progress", "doing", "active",
          "started", "wip"}
DIR_NAMES = ("Tickets", "tickets", ".tickets")


def env_set(name, default):
    v = os.environ.get(name)
    return {s.strip().lower() for s in v.split(",") if s.strip()} if v else default


def find_dir(explicit):
    if explicit:
        return os.path.expanduser(explicit)
    if os.environ.get("TICKETS_DIR"):
        return os.path.expanduser(os.environ["TICKETS_DIR"])
    cur = os.getcwd()
    while True:
        for n in DIR_NAMES:
            p = os.path.join(cur, n)
            if os.path.isdir(p) and glob.glob(os.path.join(p, "*.md")):
                return p
        parent = os.path.dirname(cur)
        if parent == cur:
            return None
        cur = parent


def unquote(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
        return v[1:-1]
    return v


def mini_yaml(text):
    data, key = {}, None
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^\s+-\s*(.*)$", line)
        if m and key is not None:
            if not isinstance(data.get(key), list):
                data[key] = []
            data[key].append(unquote(m.group(1)))
            continue
        m = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if not m:
            continue
        key, v = m.group(1), m.group(2).strip()
        if v.startswith("[") and v.endswith("]"):
            data[key] = [unquote(x) for x in v[1:-1].split(",") if x.strip()]
        else:
            data[key] = unquote(v) if v else None
    return data


def parse_frontmatter(text):
    try:
        import yaml  # optional
        d = yaml.safe_load(text)
        if isinstance(d, dict):
            return d
    except Exception:
        pass
    return mini_yaml(text)


def as_list(v):
    if v is None:
        return []
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    return [s.strip() for s in re.split(r"[,\s]+", str(v)) if s.strip()]


def as_priority(v):
    if v is None or v == "":
        return 2
    s = str(v).strip().lower()
    words = {"critical": 0, "urgent": 0, "highest": 0, "high": 1,
             "medium": 2, "normal": 2, "low": 3, "lowest": 4}
    if s in words:
        return words[s]
    m = re.search(r"\d+", s)
    return int(m.group()) if m else 2


def load(d):
    tickets = {}
    for f in sorted(glob.glob(os.path.join(d, "*.md"))):
        try:
            s = open(f, encoding="utf-8").read()
        except OSError:
            continue
        m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)", s, re.S)
        if not m:
            continue
        fm = parse_frontmatter(m.group(1)) or {}
        h = re.search(r"^# (.+)$", m.group(2), re.M)
        tid = str(fm.get("id") or os.path.basename(f)[:-3])
        tickets[tid] = {
            "id": tid,
            "file": f,
            "status": str(fm.get("status") or "open").strip().lower(),
            "type": str(fm.get("type") or "").strip().lower(),
            "priority": as_priority(fm.get("priority")),
            "deps": as_list(fm.get("deps") or fm.get("depends_on") or fm.get("blocked_by")),
            "parent": str(fm.get("parent") or "").strip(),
            "tags": [t.lower() for t in as_list(fm.get("tags"))],
            "machine": str(fm.get("machine") or "").strip(),
            "created": str(fm.get("created") or ""),
            "title": (h.group(1).strip() if h else str(fm.get("title") or tid)),
        }
    return tickets


def rank(tickets, done, active):
    def is_done(i):
        t = tickets.get(i)
        return t is not None and t["status"] in done

    unblocks = {i: 0 for i in tickets}
    for t in tickets.values():
        if t["status"] not in done:
            for dep in t["deps"]:
                if dep in unblocks:
                    unblocks[dep] += 1

    rows = []
    for t in tickets.values():
        if t["status"] in done:
            continue
        # A dep that doesn't exist as a ticket counts as blocking: unknown work.
        blocked_by = [x for x in t["deps"] if not is_done(x)]
        parent = tickets.get(t["parent"])
        eff_pri = min(t["priority"], parent["priority"]) if parent else t["priority"]
        score = (eff_pri * 10
                 - (15 if t["status"] in active else 0)
                 - 4 * unblocks[t["id"]]
                 + (5 if t["type"] == "epic" else 0)
                 + (3 if "idea" in t["tags"] else 0))
        rows.append(dict(t, ready=not blocked_by, blocked_by=blocked_by,
                         unblocks=unblocks[t["id"]], score=score,
                         parent_priority=parent["priority"] if parent else None))
    rows.sort(key=lambda r: (not r["ready"], r["score"], r["created"], r["id"]))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", help="tickets folder (else $TICKETS_DIR, else search upwards)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    ap.add_argument("--ready", action="store_true", help="only READY tickets")
    ap.add_argument("--limit", type=int, default=0, help="max rows (0 = all)")
    a = ap.parse_args()

    d = find_dir(a.dir)
    if not d or not os.path.isdir(d):
        sys.exit("No tickets folder found. Pass --dir, set TICKETS_DIR, or run from a "
                 "directory that has (or whose parent has) Tickets/, tickets/ or .tickets/.")
    tickets = load(d)
    rows = rank(tickets, env_set("TICKETS_DONE_STATUSES", DONE),
                env_set("TICKETS_ACTIVE_STATUSES", ACTIVE))
    not_closed = len(rows)
    if a.ready:
        rows = [r for r in rows if r["ready"]]
    if a.limit:
        rows = rows[:a.limit]

    if a.json:
        print(json.dumps({"dir": d, "total": len(tickets), "not_closed": not_closed,
                          "tickets": rows}, indent=1, default=str))
        return

    print(f"# dir={d} total={len(tickets)} not_closed={not_closed} listed={len(rows)}")
    for r in rows:
        state = "READY" if r["ready"] else "BLOCKED by " + ",".join(r["blocked_by"])
        extra = []
        if r["parent"]:
            pp = r["parent_priority"]
            extra.append(f"parent={r['parent']}" + (f"(P{pp})" if pp is not None else "(missing)"))
        if r["unblocks"]:
            extra.append(f"unblocks={r['unblocks']}")
        if r["machine"]:
            extra.append(f"machine={r['machine']}")
        tags = f" [{', '.join(r['tags'])}]" if r["tags"] else ""
        print(f"{r['id']}\t{r['status']}\t{r['type'] or '-'}\tP{r['priority']}\t"
              f"score={r['score']}\t{state}\t{' '.join(extra)}\t| {r['title']}{tags}")


if __name__ == "__main__":
    main()
