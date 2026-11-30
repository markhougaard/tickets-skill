---
name: done
description: Finish a ticket properly. Checks its acceptance criteria against what was actually done, writes a closing note, closes it with the tk CLI after the user confirms, and reports what that unblocks. Use when the user types /done, or says a ticket is finished ("close the ticket", "mark it done", "we're done with X").
---

# Close a ticket

Read `../../references/tk.md` (relative to this skill's directory) and follow its rules.

## 1. Which ticket

Use the ID the user gave. Otherwise use the ticket worked on in this conversation.
Otherwise take the in-progress tickets (`tk ready | grep in_progress`) and ask which
one. Read it in full with `tk show ID`.

## 2. Check the acceptance criteria

For each criterion, decide whether it's **met**, **not met** or **unverified**, with
evidence:

- Verify what you can from here: run the check, read the file, look at the git log.
  Don't mark a criterion met just because the work was discussed.
- If something can only be verified elsewhere (another machine, a phone, a person),
  say so and ask the user whether they've checked it.
- If the ticket has no acceptance criteria, judge from the description, and say that
  you did.

Show a short table: criterion, status, evidence.

## 3. Decide with the user

- **Everything met:** propose the closing note and ask to close.
- **Something not met:** don't offer to close. Suggest one of these instead:
  - finish the remaining work now;
  - add a note recording progress and leave the ticket open;
  - split the rest into a follow-up ticket (`tk create … --parent <same parent>`),
    then close this one. Use this only if the user agrees the ticket's scope changes.

## 4. Close

After the user confirms:

```bash
printf '%s\n' "Done: <what was delivered>. Verified: <how>. <Follow-ups: IDs>" | tk add-note ID
tk close ID
```

The note is the permanent record. Include specifics such as commit hashes, paths and
numbers, and anything a future reader would need.

## 5. Report what's next

- **What got unblocked:** run `tk ready` before and after closing, and list the
  tickets that became ready.
- **Parent:** if this was the parent's last open child (check `tk dep tree PARENT`),
  say so and offer to close the parent through this same flow.
- **Machine-specific checklists:** if the project keeps a per-machine checklist on the
  parent, tick off the relevant item there, as the ticket's text asks.
- Suggest `/tickets:next` to pick up the next ticket.
