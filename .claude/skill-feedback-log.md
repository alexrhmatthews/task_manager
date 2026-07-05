# Skill Feedback Log

Use this log when Alex says "edit the skill". Keep exact examples, not vague
summaries. Each entry should show what the model did wrong, what Alex said, and
how the skill changed because of it.

## 2026-07-02 - system-wide approval policy

Exact feedback:
> aCTUALY FOR NOW LEACVE IT AS THE BUTTON

What went wrong:
- The proposed workflow allowed spoken "yes" to function as approval for Trello
  commits.

Skill change:
- Updated command skills to use GUI-only approval: the Approve button or the
  configured GUI shortcut.
- Added `button_status` and `wait_for_button` as the normal continuation path.

Improved behavior example:
- The agent stages a batch, asks Alex to approve in the GUI, waits for the GUI
  event, and continues only after approval.

## 2026-07-02 - edit-skill feedback loop

Exact feedback:
> ALSO ADD SOMEHTIGN TO EVERY SKILL SO THAT WHEN i DONT LIKE SOMETHIGNF THE MDEL DOES - THIS IS A NREW SKILL CALLED EDIT SKILLT HATS INVOKED WHEN i SAY EDIT THE SKILL that can edit the skills docs safely as we go ,a s well as a log somehwere f expampels exaclty of what was wornf what i said and then how the mdoel changed the skill absed on what ui sauid

What went wrong:
- There was no reusable correction path for skill behavior after a bad model
  response.

Skill change:
- Added `/edit-skill`.
- Added a Skill Feedback Hook section to command skills.
- Created this feedback log.

Improved behavior example:
- When Alex says "edit the skill", the agent updates the relevant command file
  and logs the exact feedback, failure, document change, and better behavior.

## 2026-07-03 - morning: draft plan, approve each item, never decide

Exact feedback:
> edit your mornig prmot so you always get aproval for me on eahc thig in the day taht we take form trello , as opposed to jyts pitting it inthere., we draft vocally,a dn that hsoul show up in a gui pag eof the daysdraft with tiem and activity. then same shoudl be done on the week where i get a while blocked overview of th week that I can see as we are drafting. say things like there are 8 high priority things, which ones are the top 3 dont ever decive. then when i approve the drft plan write it to the md docs.

What went wrong:
- The morning skill built the whole day itself (chose the Top 3, placed Trello
  cards straight into the schedule) and only wrote the plan to the md file, with
  no per-item approval and no live GUI draft Alex could watch.

Skill change:
- `.claude/commands/morning.md`: GUI approval now covers placing a card into the
  day, not just Trello mutations. Added a "Never decide for Alex" rule (surface
  counts like "eight high-priority, which three are top three?" and let Alex
  pick). Draft the day out loud item by item, keep a running time/activity draft
  visible on the GUI, show a time-blocked weekly overview while drafting, and
  write the md docs only after Alex approves the draft.

Improved behavior example:
- Agent says "eight high-priority cards, which three are today's top three?",
  places only what Alex approves in the GUI as time+activity blocks, shows the
  day and week draft on the GUI page, and writes the md files only once Alex
  approves the full draft.

## 2026-07-02 - GUI shortcut approvals

Exact feedback:
> no i want the shortcuts in case I want them i dshdpuld be abel to altert tat in the settigns

What went wrong:
- The approval policy was being described too narrowly as button-only, which
  would have discouraged the existing configurable GUI shortcut.

Skill change:
- Updated docs and command language to "GUI-only approval": Approve button or
  configured GUI shortcut, never spoken approval.

Improved behavior example:
- The agent says "approve in the GUI if that looks right", and the board or
  proposal window can send approval from either the button or the configured
  shortcut.

## 2026-07-03 - morning + endday: switch to draft-first planning

Exact feedback:
> (system review session) Asked: draft-first, where the agent proposes the
> whole day as one staged plan to edit and approve in the GUI, or keep the
> question-by-question interview? Alex chose: "Draft-first (Recommended)".

What went wrong:
- The 2026-07-03 "never decide for Alex" rule made mornings an interview
  (many spoken questions per day), which conflicted with Alex's standing
  "stage don't ask" feedback and cost time daily.

Skill change:
- `.claude/commands/morning.md`: the agent now drafts the full day (Top 3,
  blocks, carryover) silently, stages it to the live `/plan` page, and Alex
  adjusts with per-block skips and one approval. What the earlier feedback
  actually demanded is preserved: the live GUI draft, per-item veto, and
  writing the md only after `plan_approve`. Voice block-by-block planning
  remains available on request. Model raised haiku -> sonnet since the agent
  now exercises judgement.
- `.claude/commands/endday.md`: carryover is drafted with defaults (tomorrow,
  or archive for clearly dead cards) and staged as one skippable batch
  instead of one question per card.

Improved behavior example:
- "Two meetings today, and I have drafted the day around them with grab-ne
  analysis as the top item. It is on the plan page, skip anything and
  approve." One approval, under three minutes.
