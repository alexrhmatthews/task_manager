---
description: Safely update a command skill from Alex's feedback and log the exact example.
allowed-tools: Read, Grep, Glob, Edit, Write, Bash(date *), Bash(git diff *)
---

Use this when Alex says "edit the skill" or clearly says a command behaved the
wrong way and should be changed for next time.

## Scope

You may edit:
- `.claude/commands/*.md`
- `.claude/skill-feedback-log.md`

Do not edit Python code, settings, Trello data, Obsidian vault files, or README
docs from this command unless Alex explicitly asks for that too.

## Workflow

1. Identify the target skill file. If it is unclear, ask one short question:
   "Which skill should I update?"
2. Capture Alex's exact words. Quote them in the log.
3. State what went wrong in behavioral terms, not as a defence.
4. Patch the smallest useful rule change into the target skill.
5. Append an entry to `.claude/skill-feedback-log.md` with:
   - date
   - target skill
   - exact user feedback
   - wrong behavior or risk
   - document change made
   - example of the improved behavior
6. Show Alex a short summary and the changed file path.

## Guardrails

- Preserve the GUI-only approval policy unless Alex explicitly changes it.
- Do not weaken safety rules around Trello writes, vault writes, or deletion.
- Do not rewrite an entire skill when a sentence or small section will do.
- If the requested change conflicts with GTD practice, explain the tradeoff and
  suggest a safer wording before editing.

## Skill Feedback Hook

If Alex says "edit the skill" while this command is the thing that failed,
update this file using the same workflow and append the exact example to the
feedback log.

## Log Template

Append entries like this:

```markdown
## YYYY-MM-DD - <skill name>

Exact feedback:
> <Alex's words>

What went wrong:
- <specific model behavior>

Skill change:
- <file and rule changed>

Improved behavior example:
- <what the agent should do next time>
```
