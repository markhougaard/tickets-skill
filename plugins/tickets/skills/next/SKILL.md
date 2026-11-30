---
name: next
description: Pick the next ticket to work on from a folder of Markdown tickets with YAML frontmatter (e.g. Tickets/ in an Obsidian vault, or .tickets/ in a repo). Ranks the tickets that are ready, asks the user which one to start, then starts it. Use when the user types /next or asks "what's next", "what should I work on" or "pick the next ticket".
---

# Next ticket

Tickets are Markdown files, one per ticket. Each has YAML frontmatter and a `# Title`,
usually followed by a description, `## Acceptance Criteria` and `## Notes`. Common
frontmatter fields: `id`, `status` (open / in_progress / closed), `priority` (lower
number = more urgent), `deps` (ids this ticket waits on), `parent`, `type`, `tags`,
`machine`. All of them are optional. See the docstring in `scripts/ready_tickets.py`
for the synonyms it accepts.

## Steps

1. **Rank.** Run:

   ```
   python3 -I "${CLAUDE_PLUGIN_ROOT}/skills/next/scripts/ready_tickets.py"
   ```

   If `CLAUDE_PLUGIN_ROOT` isn't set, use the `scripts/` folder next to this file.
   The script finds the folder in this order: `--dir PATH`, then `$TICKETS_DIR`, then
   `Tickets/`, `tickets/` or `.tickets/` in the current directory or any parent.
   - If the user named a folder, pass it with `--dir`.
   - If the script finds no folder, ask the user where their tickets are. Suggest they
     set `TICKETS_DIR`, for example in the `env` block of `~/.claude/settings.json`.

   Output: one line per ticket that isn't closed. READY tickets come first (every dep
   closed), sorted by score, where lower is more relevant. The score rises with
   priority (a parent's higher priority counts) and falls for tickets in progress and
   for each open ticket this one unblocks. Epics and `idea`-tagged tickets are pushed
   down. Add `--json` for structured output.

2. **Shortlist up to 4 READY tickets.** Start from the script's order, then use judgment:
   - Prefer concrete leaf tasks over epics. A READY epic usually just means its
     children are ready.
   - Favour tickets that are in progress, sit under a high-priority parent, or unblock
     other work.
   - If two tickets look like duplicates (same or near-identical title), offer only one
     and mention the duplicate afterwards as cleanup.
   - Read the top candidates' files (description and latest note) so each option says
     what the actual next step is, not just the title.
   - Flag tickets that look impossible from this session: a `machine:` field naming
     another host, or notes saying the work needs tools or hardware that aren't here.

3. **Ask.** Use AskUserQuestion with one question, header "Next ticket", and 2–4
   options. Label each option `<id> <short title>`. In the description, say why it's
   relevant and what the next step is. In the question, say how many tickets are open
   in total. The automatic "Other" option lets the user name any ticket.
   If only one ticket is READY, still ask, so the user can confirm it or pick another.
   If none are READY, say what the chains are blocked on and ask which blocker to
   tackle.

4. **Start the chosen ticket.**
   - Read the full ticket, its parent, and any tickets or notes it links to.
   - Summarise where it stands and the next concrete step.
   - If the work can be done in this session, do it. If it needs another machine,
     credentials or tools that aren't available, say exactly what's missing and how to
     proceed. Don't pretend progress was made.
   - Change the ticket file only after real work happened. Then:
     - set `status: in_progress` if it was open, keeping the status words the folder
       already uses;
     - append a note under `## Notes` in the same format as the existing notes. If
       there are none, use `**<UTC ISO timestamp>**`, a blank line, then a short
       factual entry: what was done, numbers, commit hashes, what's next.
   - Mark a ticket closed only when its acceptance criteria are met, and only after the
     user confirms.
   - If the folder is managed by a CLI (for example a `tk`-style tool that owns
     `.tickets/`), prefer that tool's commands over editing the files by hand.
