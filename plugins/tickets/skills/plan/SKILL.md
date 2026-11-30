---
name: plan
description: Turn a goal, idea, checklist or the current conversation into tk tickets (an epic with child tickets, dependencies and acceptance criteria). Shows the plan first and creates tickets only after the user approves, using the tk CLI when it's installed. Use when the user types /plan, or asks to "make tickets for this", "break this down into tickets" or "create a ticket".
---

# Plan work as tickets

Read `../../references/tk.md` (relative to this skill's directory) and follow its rules.

## 1. Understand the goal

- Take the goal from the user's arguments, or the conversation so far.
- Check existing tickets so you don't create duplicates: `tk ready`, `tk blocked`, or
  grep titles in the tickets folder. If an existing ticket already covers part of the
  goal, plan around it: depend on it or extend it, don't recreate it.
- Look at how this folder is organised: prefixes, the tags in use, whether epics list
  their children in `deps:`, the usual priority, and extra fields the project rules
  ask for (such as `machine:`). Follow what's there.
- If something essential is unclear (scope, which machine, a decision only the user can
  make), ask before planning. Write down assumptions instead of asking about minor
  things.

## 2. Draft

A single small change gets one ticket and no epic. Otherwise draft one epic plus
children. For each ticket, draft:

- **Title:** imperative, specific, under about 70 characters.
- **Type:** task, bug, feature, chore or epic. **Priority:** 0–4, where 0 is highest
  (2 is normal).
- **Description:** what and why, with enough context for someone starting cold in a
  later session. Include paths, hostnames and decisions already made.
- **Acceptance criteria:** observable checks ("`curl …` returns 200", "file X lists
  Y"), not "it works".
- **Deps:** only real ordering, where B can't start until A is done. List order alone
  isn't a dependency.
- **Tags** that already exist in the folder, plus project fields like `machine:`.

Keep each child small enough to finish in one sitting. Make decisions their own
tickets ("Decide X: A or B") rather than hiding them inside other tickets.

## 3. Confirm

Show the plan as a compact tree: titles, types, priorities, deps, and one line of
acceptance criteria each. Ask the user to approve or adjust. Don't create anything yet.

## 4. Create

Create the tickets top-down, so each child can reference its parent:

```bash
epic=$(tk create "Epic title" -t epic -p 1 -d "..." --acceptance "..." --tags a,b)
t1=$(tk create "Child one" --parent "$epic" -d "..." --acceptance "...")
t2=$(tk create "Child two" --parent "$epic" -d "..." --acceptance "...")
tk dep "$t2" "$t1"                      # t2 waits on t1
tk dep "$epic" "$t1"; tk dep "$epic" "$t2"   # only if this folder's epics list children in deps
```

- Pass multi-line descriptions as quoted strings. tk keeps the newlines.
- Add fields tk has no flag for (like `machine:`) afterwards with a one-line Edit,
  following the reference rules.
- Without tk, write the files by hand in the format from the reference.

Finish with the created IDs as a tree, and the first ticket that's ready to start.
