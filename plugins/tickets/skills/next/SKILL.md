---
name: next
description: Pick the next ticket to work on from a tk-style folder of Markdown tickets (.tickets/, Tickets/ or $TICKETS_DIR). Ranks the ready tickets, asks the user which one to start, then starts it through the tk CLI when it's installed. Use when the user types /next or asks "what's next", "what should I work on" or "pick the next ticket".
---

# Next ticket

Read `../../references/tk.md` (relative to this skill's directory) and follow its rules
for every change to a ticket.

## 1. Rank

```bash
tk next -n 15          # if `tk help` lists the next plugin
python3 -I <plugin>/scripts/tk-next -n 15   # otherwise
```

Pass through any filter the user gives: `-T TAG`, `-a ASSIGNEE`, `-m MACHINE` (keeps
tickets for that machine plus tickets with no machine set), `--dir PATH`. Add `--all`
to see blocked tickets as well, or `--json` for structured output.

The output lists ready tickets (every dep closed), most relevant first. A lower score
means more relevant. The score comes from priority (a higher-priority parent counts),
whether the ticket is in progress, and how many open tickets it unblocks. Epics and
`idea`-tagged tickets are pushed down.

## 2. Shortlist up to 4

Start from the script's order, then use judgment:

- Prefer concrete leaf tickets. A ready epic usually just means its children are ready.
- Favour tickets that are in progress, sit under a high-priority parent, or unblock
  other work.
- Offer only one of any duplicate pair. Mention the others at the end as cleanup, and
  suggest `/tickets:triage`.
- Read each candidate (`tk show ID`, or the file) so the option says what the actual
  next step is: the latest note, or the first unmet acceptance criterion.
- Flag tickets that can't be done from here: a `machine:` field naming another host,
  or notes saying the work needs hardware, credentials or tools this session lacks.
  When the project defines machine names, check which machine this is and pass `-m`.

## 3. Ask

Use AskUserQuestion with one question, header "Next ticket", and 2–4 options.

- Label each option `<id> <short title>`.
- In each description, say why it's relevant and what the next step is.
- In the question, say how many tickets are open and how many are ready.
- If only one ticket is ready, still ask, so the user can confirm or name another.
- If none are ready, show what the chains are blocked on (`tk blocked`) and ask which
  blocker to tackle.

## 4. Start

1. Read the chosen ticket in full, plus its parent (`tk dep tree ID`) and any ticket
   or note it links to.
2. Summarise where it stands and the next concrete step.
3. If it's `open`, run `tk start ID` before starting real work.
4. Do the work if this session can. If it needs another machine, credentials or tools
   that aren't here, say exactly what's missing and how to proceed. Don't fake
   progress, and don't mark the ticket started just because it was chosen.
5. As work happens, record milestones with `tk add-note`.
6. When the acceptance criteria look met, suggest `/tickets:done ID`. Don't close the
   ticket from this skill.
