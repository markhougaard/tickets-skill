---
name: triage
description: Clean up a tk-style ticket folder. Finds duplicates, stale in-progress tickets, epics whose children are all closed, broken or cyclic dependencies, tickets without acceptance criteria and frontmatter tk can't read, then proposes fixes and applies only the ones the user approves. Use when the user types /triage or asks to "clean up the tickets", "groom the backlog" or "check the tickets".
---

# Triage the ticket folder

Read `../../references/tk.md` (relative to this skill's directory) and follow its rules.

## 1. Collect findings

```bash
tk triage            # if `tk help` lists the triage plugin
python3 -I <plugin>/scripts/tk-triage   # otherwise
tk dep cycle         # tk's own cycle check, when tk is installed
```

Useful flags: `--only duplicate,stale`, `--stale-days N` (default 14), `--similarity
0.8` (catches looser duplicates), `-T TAG`, `-m MACHINE`, `--json`.

The script is read-only and errs on the side of reporting. Review each finding before
proposing anything:

- **duplicate:** read both tickets. Real duplicates usually have the same goal. Keep
  the one with more history or the better description. Same-titled tickets about
  different machines aren't duplicates.
- **stale:** in progress with no recent note. Read the last note. The ticket may be
  waiting on something outside (an order, a person), may need to go back to `open`,
  or may already be done.
- **finished-epic:** all children are closed. The epic may be done, or may be missing
  a child for work not yet ticketed.
- **missing-dep, missing-parent:** often a typo or a deleted ticket. Search for the
  intended ID.
- **cycle:** find which dep is wrong. Usually one direction was meant.
- **closed-blocker:** a closed ticket still depends on an open one. The ticket may
  have been closed too early, or the dep was obsolete.
- **no-acceptance:** draft criteria from the description. Only list these when there
  are a handful. Otherwise just report the count and offer them as a separate pass.
- **tk-format:** a tool rewrote `deps:` or another list as a block list. tk can't read
  that, so it's the most urgent fix.

Also look for problems the script can't see: tickets whose description no longer
matches reality, and priorities that look wrong next to their siblings.

## 2. Propose

Group the proposals by action, with each one specific enough to run:

- **Close as duplicate:** `tk add-note B "Duplicate of A"; tk link A B; tk close B`.
- **Close finished:** `tk add-note`, then `tk close` (as in `/tickets:done`).
- **Back to open:** `tk status ID open`, plus a note saying why.
- **Fix deps:** `tk undep` / `tk dep` pairs.
- **Add acceptance criteria:** show the exact text to add under `## Acceptance Criteria`.
- **Fix format:** the exact one-line edit, for example `deps: [a, b]`.

Use AskUserQuestion with `multiSelect: true`, one option per group (at most 4 options
per question; use more questions if needed), so the user approves whole groups. They
can name exceptions in "Other".

## 3. Apply and report

Apply only what was approved, through tk where it has a command. Then re-run the
triage script, and report what changed and what's left.
