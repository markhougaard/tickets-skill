# Working with tickets: shared rules for every tickets skill

Read this before the first change to a ticket in a session.

## 1. Detect the setup (once per session)

```bash
command -v tk || command -v ticket   # is the tk CLI installed?
python3 -I <plugin>/scripts/tk-next -n 1   # which folder? (first line names it)
```

`<plugin>` is this plugin's root: `${CLAUDE_PLUGIN_ROOT}` if that's set, otherwise
two levels up from the skill's own directory.

- **Read the project's instructions first.** `CLAUDE.md` or `AGENTS.md` at the project
  root may have ticket rules: a required symlink, extra fields such as `machine:`, an
  ID prefix, or tools that also edit the files (for example an Obsidian plugin). Those
  rules win over this file.
- **Folder lookup** matches tk: `$TICKETS_DIR`, then `.tickets/` in the cwd or any
  parent. The scripts also accept `Tickets/` and `tickets/`. If tk is installed but
  the scripts found `Tickets/` while tk finds no `.tickets`, tk would create a new,
  separate `.tickets/` on its first write. Stop and tell the user. The fix is
  `export TICKETS_DIR=<path>` or `ln -s Tickets .tickets`.
- Run `tk` from the folder that contains `.tickets` (usually the project root).
  New tk IDs get their prefix from that folder's name.

## 2. With tk installed, every change goes through tk

| Intent | Command |
|---|---|
| Create | `tk create "Title" -d "..." --acceptance "..." -t task -p 2 [--parent ID] [--tags a,b] [-a NAME] [--design "..."] [--external-ref X]`. Prints the new ID |
| Start | `tk start ID` |
| Note | `tk add-note ID "text"`, or pipe longer text: `printf '%s\n' "..." \| tk add-note ID` |
| Close / reopen | `tk close ID` / `tk reopen ID` |
| Depend | `tk dep ID DEP_ID` (ID waits on DEP_ID); `tk undep ID DEP_ID` |
| Link | `tk link ID ID [ID...]` (symmetric); `tk unlink ID ID` |
| Inspect | `tk show ID`, `tk ready`, `tk blocked`, `tk closed`, `tk dep tree ID`, `tk dep cycle` |

- Run `tk help` once. It also lists any installed `tk-*` plugins. Prefer `tk next` and
  `tk triage` when they appear there; otherwise call the scripts in `<plugin>/scripts/`.
- IDs can be partial (`tk show 5c4`). In anything you write, use full IDs.
- **Fields tk has no command for** (`machine:`, `title` or description changes, tag
  edits): edit that one line in place with the Edit tool. Never parse the frontmatter
  and re-serialize it. Lists stay inline (`deps: [a, b]`), the key order stays the
  same, and no keys are added unless the project's rules ask for them.
- Don't touch keys other tools manage (for example an `aliases:` line kept in sync by
  an Obsidian plugin). After `tk close`, such a tool may update checkboxes elsewhere;
  that's expected.

## 3. Without tk: edit the files in tk's format

Then the same rules apply by hand, so the folder stays tk-compatible:

```markdown
---
id: <prefix>-<4 lowercase alphanumerics, unique in the folder>
status: open
deps: []
links: []
created: <UTC, e.g. 2026-11-30T09:00:00Z>
type: task
priority: 2
assignee: <name, if the folder uses assignees>
parent: <id, if any>
tags: [a, b]
---
# Title

Description.

## Acceptance Criteria

Observable condition for "done".
```

- **Prefix:** reuse the prefix most existing IDs in the folder use.
- **File name:** `<id>.md`.
- **Status values:** `open`, `in_progress` or `closed`, unless the folder already uses
  other words.
- **Notes:** append to `## Notes`, creating that heading if it's missing:
  `**<UTC timestamp>**`, a blank line, the text, then a blank line.
- **Deps and links:** a dep means "this ticket waits on that one". A link is
  symmetric, so add it to both tickets.

## 4. Always

- **Ask before anything that's hard to undo or that the user didn't ask for:** closing
  a ticket, deleting a ticket file, merging duplicates, or creating more than a couple
  of tickets.
- **Write notes as a factual record:** what was done, numbers, file paths, commit
  hashes, what's next. No filler. Each note should still make sense in six months.
- **Never put secrets in a ticket:** tokens, passwords, private keys. Ticket folders
  are often synced or committed.
- **Report what you changed:** `tk` command lines, or the file names you edited.
