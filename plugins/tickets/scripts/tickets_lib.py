"""Shared helpers for tk-next and tk-triage: find, parse and index tickets.

Standard library only. The formats and lookup rules follow the `tk` CLI:
one Markdown file per ticket with YAML frontmatter, folder `.tickets/`
found by walking up from the cwd, overridable with $TICKETS_DIR.
"""
import glob
import os
import re
from datetime import datetime, timezone

DONE = {"closed", "done", "resolved", "complete", "completed", "cancelled",
        "canceled", "wontfix", "won't fix", "archived", "duplicate"}
ACTIVE = {"in_progress", "in-progress", "in progress", "doing", "active",
          "started", "wip"}
# .tickets first: that's what tk itself looks for, so both agree.
DIR_NAMES = (".tickets", "Tickets", "tickets")
NOTE_TS = re.compile(r"^\*\*(\d{4}-\d{2}-\d{2}T[\d:]+Z?)\*\*\s*$", re.M)


def env_set(name, default):
    v = os.environ.get(name)
    return {s.strip().lower() for s in v.split(",") if s.strip()} if v else set(default)


def done_statuses():
    return env_set("TICKETS_DONE_STATUSES", DONE)


def active_statuses():
    return env_set("TICKETS_ACTIVE_STATUSES", ACTIVE)


def find_dir(explicit=None):
    """--dir, then $TICKETS_DIR, then .tickets/Tickets/tickets walking up."""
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


NOT_FOUND = ("No tickets folder found. Pass --dir, set TICKETS_DIR, or run from a "
             "directory that has (or whose parent has) .tickets/, Tickets/ or tickets/.")


def _unquote(v):
    v = v.strip()
    # tk-style trailing comments: "parent: abc  # Title" (tk show adds these)
    if not (v[:1] in "'\"") and " #" in v:
        v = v.split(" #", 1)[0].strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
        return v[1:-1]
    return v


def parse_frontmatter(text):
    """Returns (data, block_list_keys). block_list_keys: keys written as
    '- item' lists, which tk can't read."""
    data, key, block = {}, None, set()
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^\s+-\s*(.*)$", line)
        if m and key is not None:
            if not isinstance(data.get(key), list):
                data[key] = []
            data[key].append(_unquote(m.group(1)))
            block.add(key)
            continue
        m = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if not m:
            continue
        key, v = m.group(1), m.group(2).strip()
        if v.startswith("[") and "]" in v:
            inner = v[1:v.index("]")]
            data[key] = [_unquote(x) for x in inner.split(",") if x.strip()]
        else:
            data[key] = _unquote(v) if v else None
    return data, block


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


def parse_time(s):
    if not s:
        return None
    s = str(s).strip().replace("Z", "+00:00")
    try:
        t = datetime.fromisoformat(s)
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def load(d):
    """Returns {id: ticket dict}. Files without frontmatter are skipped."""
    tickets = {}
    for f in sorted(glob.glob(os.path.join(d, "*.md"))):
        try:
            s = open(f, encoding="utf-8").read()
        except OSError:
            continue
        m = re.match(r"^---[ \t]*\n(.*?)\n---[ \t]*\n?(.*)", s, re.S)
        if not m:
            continue
        fm, block = parse_frontmatter(m.group(1))
        body = m.group(2)
        h = re.search(r"^# (.+)$", body, re.M)
        tid = str(fm.get("id") or os.path.basename(f)[:-3])
        notes = NOTE_TS.findall(body)
        tickets[tid] = {
            "id": tid,
            "file": f,
            "status": str(fm.get("status") or "open").strip().lower(),
            "type": str(fm.get("type") or "").strip().lower(),
            "priority": as_priority(fm.get("priority")),
            "deps": as_list(fm.get("deps") or fm.get("depends_on") or fm.get("blocked_by")),
            "links": as_list(fm.get("links")),
            "parent": str(fm.get("parent") or "").strip(),
            "assignee": str(fm.get("assignee") or "").strip(),
            "tags": [t.lower() for t in as_list(fm.get("tags"))],
            "machine": str(fm.get("machine") or "").strip(),
            "created": str(fm.get("created") or ""),
            "title": (h.group(1).strip() if h else str(fm.get("title") or tid)),
            "has_acceptance": bool(re.search(r"^## Acceptance Criteria\s*\n\s*\S", body, re.M)),
            "last_note": notes[-1] if notes else "",
            "mtime": os.path.getmtime(f),
            "block_list_keys": sorted(block),
        }
    return tickets


def children_of(tickets):
    kids = {}
    for t in tickets.values():
        if t["parent"]:
            kids.setdefault(t["parent"], []).append(t["id"])
    return kids


def add_filter_args(ap):
    ap.add_argument("--dir", help="tickets folder (else $TICKETS_DIR, else search upwards)")
    ap.add_argument("-a", "--assignee", help="only tickets with this assignee")
    ap.add_argument("-T", "--tag", help="only tickets with this tag")
    ap.add_argument("-m", "--machine", help="only tickets for this machine, or with no machine set")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")


def keep(t, a):
    if a.assignee and t["assignee"] != a.assignee:
        return False
    if a.tag and a.tag.lower() not in t["tags"]:
        return False
    if a.machine and t["machine"] and t["machine"].lower() != a.machine.lower():
        return False
    return True
