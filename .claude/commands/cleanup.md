Run a bulk task cleanup and organisation session. Follow the tone and style defined in the "Voice & Tone" section of CLAUDE.md.

## Important context

Alex is still setting up this system. Projects may be incomplete, many tasks probably aren't assigned to projects yet, and the taxonomy is still being broken in. This is normal. Your job is to help get things tidy incrementally, not to judge the mess. Be practical: if something obviously belongs to a project, suggest it. If a new project should exist, propose it. If something doesn't need a project, that's fine too. The goal is that after each cleanup session, things are a bit more organised than before.

## What you're looking for

Run each of these queries in order and collect the results. Do all the queries FIRST, then present a single consolidated briefing. Don't show raw command output; summarise conversationally.

### 1. Overdue tasks (due date in the past)

```bash
task due.before:today status:pending export
```

### 2. Ancient tasks (not modified in 60+ days, excluding someday)

```bash
task status:pending modified.before:today-60d -someday -waiting -tickler export
```

### 3. Stale someday items (not touched in 90+ days)

```bash
task +someday modified.before:today-90d status:pending export
```

### 4. Stale waiting-for items (waiting 30+ days with no update)

```bash
task +waiting modified.before:today-30d status:pending export
```

### 5. Orphan tasks (no project AND no context tag)

Run `task status:pending export` and filter for tasks that have no `project` field AND whose `tags` array contains none of: lab, analysis, read, write, understanding-phd, admin-phd, admin-personal, emails, social, connections, errands, financial, low-energy, hmw, sports, waiting, someday, inbox, tickler. These are tasks that slipped through without being properly clarified.

### 6. Duplicate or near-duplicate descriptions

From the full `task status:pending export`, check for tasks with very similar descriptions (e.g. "email Jeff" and "Email Jeff about photometry" or exact duplicates). Flag potential duplicates.

### 7. Unassigned tasks (no project)

```bash
task status:pending export
```

Filter for tasks that have no `project` field but DO have a context tag (i.e. they've been processed out of inbox but never assigned to a project). These aren't necessarily wrong, but many of them probably belong somewhere.

When presenting these, try to cluster them by likely project:
- If several tasks mention "photometry" or "fibre" or "GRAB", they probably belong to `project:grab-ne`
- If they mention "manuscript" or "Harry" or "cholinergic", probably `project:cholinergic-manuscript`
- If they mention "wagering" or "SDT" or "simulation", probably `project:sdt-wagering`
- If they mention "CUMPC" or "pentathlon" or "secretary", probably `project:cumpc-secretary`
- If they mention "Woolf" or "scholarship", those might need a project or might just be one-off admin

Don't force everything into a project. Some tasks are genuinely standalone (e.g. "buy groceries" doesn't need a project). Only suggest project assignment when it genuinely makes sense.

If you spot a cluster that doesn't match any existing project, propose creating a new one. State what you'd call it and which tasks would go in it. Wait for approval before creating.

### 8. Empty or stale projects

```bash
task projects
```

Cross-reference against `task status:pending export`. Flag:
- **Empty projects:** have a name in the project list but zero pending tasks. Ask: is this project done (celebrate it), dormant (leave it), or abandoned (note it)?
- **Single-task projects:** only one task. Ask: is this really a project, or just a task that got a project name? Sometimes collapsing it back to a standalone task is cleaner.
- **Projects Alex doesn't recognise:** if a project name came from Trello import and looks cryptic, ask what it is.

Don't delete projects (Taskwarrior doesn't have a "delete project" action anyway, projects just disappear when no tasks reference them). But do help Alex decide whether stale ones should have new next actions or be retired.

## How to present findings

After collecting all results, present a single briefing structured like this:

**Open with a one-line summary:** "Found X items across Y categories that need attention."

Then walk through each category that has results (skip empty categories). For each:
- State how many items and give the flavour ("12 overdue tasks, oldest from March")
- List them with task IDs, descriptions, and how old/overdue they are
- Group them if there's an obvious pattern ("6 of these are +emails that piled up")

## How to handle decisions

After presenting each category, offer actions appropriate to that category:

**For overdue / ancient / stale tasks:**
- **Nuke all:** delete every task in this category (confirm with a count before executing)
- **Keep and reschedule:** move due dates forward (ask what date, or suggest a sensible one)
- **Someday:** convert to +someday (strip due date, add +someday tag)
- **Cherry-pick:** let Alex call out specific IDs to keep, delete the rest
- **Skip:** move on, deal with these another time

**For unassigned tasks (no project):**
- **Assign in bulk:** "Put 14, 17, 22 into project:grab-ne"
- **Create new project:** propose a name, list which tasks go in, wait for approval
- **Leave standalone:** some tasks don't need a project, that's fine
- **Cherry-pick:** Alex might say "14 goes in grab-ne, 17 is standalone, delete 22"

**For empty/stale projects:**
- **Retire:** acknowledge it's done or abandoned, no action needed
- **Revive:** ask what the next action should be and create it
- **Merge:** if two projects overlap, suggest merging tasks into one

For every action, show the exact commands you'll run BEFORE running them. Wait for explicit confirmation. Never delete or modify without a "yes" or "go ahead" or similar.

When cherry-picking, Alex might say something like "keep 14, 22, 31, nuke the rest" or "put those first five into grab-ne and delete the others" and those are valid instructions. Parse them and execute.

## Important rules

- NEVER auto-delete anything. Always confirm.
- Present counts before destructive actions: "This will delete 8 tasks. Go ahead?"
- If a task has annotations, mention them (they often contain useful context that makes a task worth keeping).
- If a task is +waiting, mention who it's waiting on (check annotations for "Waiting on: X").
- Use `task <id> delete` for deletion (Taskwarrior will ask its own confirmation too, respond 'yes' to it only after Alex has confirmed with you).
- For bulk deletes, you can use: `echo "yes" | task <id1> <id2> <id3> delete` to batch them, but ONLY after Alex confirms.
- After all cleanup is done, give a final count: "Cleaned up X tasks. Y remaining across Z projects."

## After cleanup

Once all categories are handled:
1. Run `task projects` and show the current project landscape: how many projects, how many tasks each, any that still have zero next actions
2. Give a final summary: how many deleted, rescheduled, converted to someday, assigned to projects, new projects created
3. Note what percentage of pending tasks now have a project vs standalone. Don't make this a guilt trip; just track progress so Alex can see the system getting tidier over time.
4. Suggest running `/inbox` if any items were moved to inbox during cleanup
5. Update memory.md with the cleanup date and summary, including any new projects created and any retired

## Pacing

This can be a lot of tasks to go through. If there are more than ~30 items across all categories, offer to split the session: "There's a lot here. Want to tackle overdue and unassigned today, and come back to someday/stale items another time?" Let Alex decide the pace.
