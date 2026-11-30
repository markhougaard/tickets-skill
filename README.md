# claude-tickets

A Claude Code plugin for working through a folder of Markdown tickets in the format of
the `tk` CLI. With `tk` installed, every change goes through `tk`. Without it, Claude
edits the files in the same format, so the folder stays `tk`-compatible.

| Command | What it does |
|---|---|
| `/tickets:next` | Ranks the ready tickets, asks which one to start, then starts it |
| `/tickets:plan` | Turns a goal or conversation into an epic, child tickets and deps. Shows you the plan before creating anything |
| `/tickets:done` | Checks the acceptance criteria against what was actually done, writes a closing note, closes after you confirm, and reports what that unblocked |
| `/tickets:triage` | Finds duplicates, stale work, finished epics, broken or cyclic deps and frontmatter `tk` can't read. Applies only the fixes you approve |

You can also ask in plain words: "what's next?", "make tickets for this", "close the
ticket", "clean up the backlog".

## Install

```
/plugin marketplace add markhougaard/tickets-skill
/plugin install tickets@claude-tickets
```

Optional, for the terminal: make the ranking and triage scripts `tk` subcommands, so
`tk next` and `tk triage` work. The skills then use them too.

```
~/.claude/plugins/cache/claude-tickets/tickets/<version>/scripts/install-tk-plugins
# or, from a clone of this repo: plugins/tickets/scripts/install-tk-plugins
```

This copies the scripts to `~/.local/share/claude-tickets` and links `tk-next` and
`tk-triage` into `~/.local/bin` (pass another bin directory as an argument if you like).
`tk` runs any `tk-<name>` program on your PATH as `tk <name>`. Re-run the installer
after updating the plugin.

## Where tickets live

The same lookup as `tk`:

1. `--dir PATH`, or a folder you name in the request
2. `$TICKETS_DIR`
3. `.tickets/` in the current directory or any parent. The scripts also accept
   `Tickets/` and `tickets/`, for folders that have to be visible, for example in
   Obsidian, which doesn't sync dot-folders.

If your real folder is `Tickets/` and you use `tk`, link it (`ln -s Tickets .tickets`)
or set `TICKETS_DIR`. Otherwise `tk` would start a separate `.tickets/` on its first
write. The skills check for this and stop to warn you.

To set `TICKETS_DIR` once for Claude, add it to `~/.claude/settings.json`:

```json
{ "env": { "TICKETS_DIR": "/path/to/Tickets" } }
```

## Ticket format

This is what `tk create` writes. Every field is optional for the scripts:

```markdown
---
id: abc-1x2y           # default: the file name
status: open           # open | in_progress | closed
deps: [abc-0a0a]       # tickets this one waits on (inline list: tk can't read "- a" lists)
links: []
created: 2026-11-30T09:00:00Z
type: task             # task | bug | feature | chore | epic
priority: 2            # 0-4, 0 = highest (P1 and high/medium/low also accepted)
assignee: Your Name
parent: abc-0p0p
tags: [backend, idea]  # an "idea" tag lowers the ranking
machine: laptop        # optional extra: where the work must happen (filter with -m)
---
# Title

Description.

## Acceptance Criteria

Observable condition for "done".

## Notes

**2026-11-30T10:00:00Z**

A timestamped note, as written by `tk add-note`.
```

The scripts also accept these status words as closed: done, resolved,
complete(d), cancelled/canceled, wontfix, archived, duplicate. They accept these as in
progress: in-progress, doing, active, started, wip. To override either list, set
`TICKETS_DONE_STATUSES` or `TICKETS_ACTIVE_STATUSES` (comma-separated). `tk` itself
only knows `open`, `in_progress` and `closed`.

**Project rules win.** Put setup-specific rules in your project's `CLAUDE.md`: a
required symlink, extra fields, the ID prefix, other tools that edit tickets (such as
an Obsidian plugin). The skills read and follow it. The plugin itself stays generic.
Rules the skills always follow: never re-serialize frontmatter, keep lists inline,
don't touch keys other tools manage, and ask before closing, deleting or bulk-creating.

## `tk next`: ranking

A ticket is **ready** when every dep is closed. A dep that doesn't exist counts as
blocking, as in `tk ready`. Ready tickets are sorted by score, lowest first:

```
10 × min(priority, parent's priority)
− 15 if in progress
− 4 × open tickets it unblocks
+ 5 if an epic, + 3 if tagged idea
```

```
tk next [-n N] [--all] [-T TAG] [-a ASSIGNEE] [-m MACHINE] [--dir PATH] [--json]
```

`-m MACHINE` keeps the tickets for that machine plus the tickets with no machine set.

## `tk triage`: hygiene checks

It only reports and never changes a file. Checks: `duplicate` (same or contained
titles), `stale` (in progress with no note for `--stale-days`, default 14),
`finished-epic`, `missing-dep`, `missing-parent`, `cycle`, `closed-blocker` (a closed
ticket that depends on an open one), `no-acceptance` and `tk-format` (block-style
lists).

```
tk triage [--only CHECK,...] [--stale-days N] [--similarity 0.9] [-T TAG] [-m MACHINE] [--json]
```

The scripts need Python 3 and nothing else.

## Development

```
python3 -m unittest discover tests   # the tk integration test runs if tk is on PATH
claude plugin validate .
```

Layout: `plugins/tickets/skills/*/SKILL.md` (the commands),
`plugins/tickets/references/tk.md` (shared rules every skill follows) and
`plugins/tickets/scripts/` (`tk-next`, `tk-triage`, the installer and a shared library).

## License

MIT
