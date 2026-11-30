# claude-tickets

A Claude Code plugin marketplace with one plugin, **tickets**. Its `next` skill picks
the next ticket to work on from a folder of Markdown tickets, asks you which one to
start, then starts it.

## Install

```
/plugin marketplace add <owner>/claude-tickets
/plugin install tickets@claude-tickets
```

Then run `/tickets:next`, or ask "what should I work on next?".

## Where your tickets live

The skill uses the first of these that exists:

1. a folder you name ("/tickets:next in ~/notes/Tickets")
2. the `TICKETS_DIR` environment variable
3. `Tickets/`, `tickets/` or `.tickets/` in the current directory or any parent

To set it once, add it to `~/.claude/settings.json`:

```json
{ "env": { "TICKETS_DIR": "~/notes/Tickets" } }
```

## Ticket format

One Markdown file per ticket, with YAML frontmatter. Every field is optional:

```markdown
---
id: abc-123            # default: the file name
status: open           # open | in_progress | closed (synonyms accepted, see below)
priority: 1            # lower = more urgent; also P1, or high/medium/low; default 2
deps: [abc-100]        # tickets this one waits on
parent: abc-001        # parent ticket or epic; a higher parent priority counts
type: task             # task, bug, chore, feature, epic...
tags: [backend, idea]  # an "idea" tag lowers the ranking
machine: laptop        # where the work has to happen (shown, not scored)
---
# Title

What to do.

## Acceptance Criteria

When it's done.

## Notes
```

This matches what `tk`-style ticket CLIs write to `.tickets/`, and it also works as
plain notes in an Obsidian vault.

Statuses that count as closed: closed, done, resolved, complete(d), cancelled/canceled,
wontfix, archived, duplicate. Statuses that count as in progress: in_progress,
in-progress, doing, active, started, wip. To override either list, set
`TICKETS_DONE_STATUSES` or `TICKETS_ACTIVE_STATUSES` to a comma-separated list.

## How it ranks

A ticket is **ready** when every ticket in its `deps` is closed. A dep that doesn't
exist counts as blocking. Ready tickets are sorted by score, lowest first:

```
score = 10 × min(priority, parent priority)
        − 15 if in progress
        − 4 × number of open tickets it unblocks
        + 5 if it's an epic, + 3 if tagged idea
```

The script only builds the list. Claude then reads the top candidates, drops
duplicates and tickets that need another machine, and offers you up to four.

To see the ranking yourself:

```
python3 plugins/tickets/skills/next/scripts/ready_tickets.py [--dir PATH] [--ready] [--limit N] [--json]
```

The script needs Python 3 and nothing else. If PyYAML is installed, it's used to parse
the frontmatter.

## Updating ticket files

The skill edits a ticket only after real work happened. It sets an open ticket to in
progress and appends a timestamped note under `## Notes`. It closes a ticket only
after you confirm. If your folder is managed by a CLI such as `tk`, Claude uses that
CLI instead of editing the files.

## Development

```
python3 -m unittest discover tests
claude plugin validate .
```

## License

MIT
