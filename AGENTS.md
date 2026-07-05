# Agent system

This is the map of the agent roster that runs Alex's life-and-lab assistant.
One agent talks to you (voice or text); it dispatches specialists and brings the
decisions back. You approve everything scientifically important. Nobody floods
the terminal.

## How to drive this (start here)

You always talk to **one** front-door agent. You never pick specialists by name —
you state intent and it routes. There are two halves that share that door:

- **Organisation half — GTD, runs on rhythm.** The review commands keep your day
  and board in order: `/morning`, `/endday`, `/inbox` (which switches itself to
  batch rescue mode when big), `/review`, `/monthly`, `/cleanup`, `/plan`.
  Mostly the assistant
  talking to you directly; it only calls a lightweight agent (`track-keeper`)
  when a project looks like it's drifting. **Approval here is the GUI Approve
  button** — spoken "yes" never commits.

- **Science half — the dispatcher.** `/model` is the orchestrator for real
  research work: it fans out to the seven specialists (architect → engineer →
  runner, with `lit-verifier` and `method-critic` red-teaming, grounded in your
  notes + Zotero) and holds them together under your approvals. **Approval here
  is scientific decisions** — likelihood, priors, the estimand, anything
  manuscript-bound — decided in conversation, not a button.

Routing examples:

| You say / type | What runs |
|---|---|
| "morning" / "plan the day" | `/morning` (organisation) |
| "anything new on cholinergic gain?" | `paper-scout` alone |
| "am I on the wrong track with the wagering analysis?" | `track-keeper` alone |
| "is a flat prior on d-prime actually standard?" | `lit-verifier` alone |
| "tear apart my methods section before I submit" | `method-critic` alone |
| "help me build the hierarchical SDT model" | `/model` → the whole team |

Rule of thumb: **let the organisation half run on cadence** (morning, endday,
weekly, monthly); **reach for `/model` when you sit down to do real modelling**;
fire a **single specialist** (`paper-scout`, `track-keeper`, `lit-verifier`,
`method-critic`) when you just want one fast check. If a review surfaces a
stalled analysis, it can hand straight to `/model` — the halves are built to
connect.

## The shape of it

```
                 YOU  (voice or text)
                  │
        ┌─────────┴─────────┐
        │   ORCHESTRATOR    │   the session you talk to (CLAUDE.md + /model)
        │  holds the thread │   opus-class judgement, GUI-gated writes
        └─────────┬─────────┘
                  │ dispatches (Task tool), 3–5 at a time
   ┌──────┬───────┼────────┬──────────┬───────────┐
paper-  lit-   method-  model-     model-      model-
scout   verif  critic   architect  engineer    runner      track-keeper
(haiku) (son)  (opus)   (opus)     (sonnet)    (haiku)     (sonnet)
```

The orchestrator is not a separate file — it is your main Claude Code session,
governed by `CLAUDE.md` (voice/tone, Trello rules) and, for modelling work, the
`/model` command. Everything below is a subagent it can call with the Task tool.

## The roster (and why each model tier)

Models are chosen so cheap work runs cheap and only genuine judgement burns opus.

| Agent | Model | Job | Why this tier |
|---|---|---|---|
| `paper-scout` | haiku | Morning paper radar + "anything new on X?" triage | High-volume, low-judgement filtering; speed and cost matter |
| `model-runner` | haiku | Run fits, report diagnostics only | Pure execution, no interpretation |
| `lit-verifier` | sonnet | Ground a claim/prior in Zotero then web, adversarially | Real reading + judgement, but bounded |
| `model-engineer` | sonnet | Implement the modelling plan in code | Strong coding, spec-driven |
| `track-keeper` | sonnet | "Am I on the wrong track?" orientation check | Fast honest reflection |
| `model-architect` | opus | Design the model, decompose the work | Hardest scientific reasoning |
| `method-critic` | opus | Red-team the methods and results | The check that saves you at review — worth the best model |

You talk to **one** thing. It fans out to these and reports back in a sentence.

## The daily / weekly / monthly reviews

These are voice-first GTD commands (already tuned for a scientist), in
`.claude/commands/`:

- `/morning` (sonnet) — scripted brief + one calendar call + **paper radar**,
  then drafts the whole day for one GUI approval.
- `/endday` (haiku) — shutdown, carryover defaults, EOD note.
- `/inbox` (haiku) — inbox processing; batch rescue mode built in.
- `/review` (main model) — weekly GTD review, project-by-project progress check.
- `/monthly` (main model) — direction, project mix, Someday review.
- `/plan`, `/cleanup` — quick planning and board hygiene.
- `/model` (opus) — the scientific-modelling orchestration described above.

The paper radar is wired into `/morning`: it runs `paper_scout.py`, mentions
matches in one sentence, and only escalates to the `paper-scout` agent if you
want a proper triage. It never blocks the day.

## Tone — how the assistant should talk to you

Grounded in what works for voice/executive-assistant agents (calm, direct,
low-latency, plain-English delivery) and already encoded in `CLAUDE.md`:

- One to three short sentences per spoken turn. Exactly one question at a time.
- Say counts and names, never enumerate lists, IDs, tables, or URLs aloud.
- Lead with the outcome, then the reason. No preamble, no "I'm about to…".
- Warm but concise; flag avoidance and drift gently but honestly.
- Never use em dashes or double dashes in spoken output.
- The GUI shows detail; the voice carries only decisions and results.

Subagents don't inherit the voice register — they return terse structured
reports **to the orchestrator**, which is what turns them into one calm spoken
line for you.

## You approve the science; agents never do

Always routed to you, never decided by an agent:

- likelihood family, model structure, any prior doing real inferential work;
- what counts as the effect / the estimand;
- any claim or figure headed for a manuscript, report, or talk;
- discarding data, or any analysis choice made after seeing results;
- every Trello mutation and every card placed into the day — via the **GUI
  Approve button**, never a spoken "yes" (see `CLAUDE.md`).

Reversible engineering (refactors, plots, file layout, sampler flags) the agents
handle themselves.

## When agents disagree

The orchestrator never averages two positions or picks the convenient one. It:
1. states the disagreement in one or two plain sentences (claim, both sides, the
   evidence each rests on);
2. gives its recommendation and reason;
3. if it's scientifically consequential, hands the decision to you; if it's
   purely technical, decides and tells you which way and why.

## Watching the work without terminal flood

- Subagents report to the orchestrator, not to your screen.
- Heavy agents write working notes to
  `LifeOS/11-AI-Generated/agent-logs/<agent>-<task>.md` as they go.
- You get one or two spoken sentences per phase; detail lives in the logs and
  the code.
- **Ctrl-O** opens the Claude Code Agent view to watch live agents; background
  agents notify on completion.

## Literature grounding — your notes, then Zotero, then the web

The scientific agents ground claims in this order: **your own Obsidian
literature notes → your Zotero library → the open web.** That keeps them anchored
in what you've actually read and thought about before reaching outside.

**Your literature notes** live in the vault at `08-Literature/`, one file per
paper named by its Zotero **BibTeX citekey** (e.g.
`fritsche2024TemporalRegularitiesShape.md`), from the `Zotero Literature Note`
template. The agents are told to read them and especially to mine your
**colour-coded annotations**, which they treat as your considered position:

| Colour | Meaning | How agents use it |
|---|---|---|
| Yellow | Relevant / important | what you flagged as key |
| **Red** | **Disagree** | your objection — first-class adversarial evidence |
| **Pink** | **Critiques** | your methodological doubts |
| Lavender | Questions / confusion | open threads |
| Green | TODO / follow up | unfinished business |

So if `lit-verifier` or `method-critic` finds that a plan leans on a paper you've
already highlighted red or pink, it raises that loudly — your own recorded
doubt is the strongest signal in the check. `paper-scout` also de-dupes against
these notes so it won't resurface something you've already written up.

Wired in `.mcp.json` as the `zotero` server (`uvx zotero-mcp`, `ZOTERO_LOCAL`).
Two one-time steps to activate it:

1. **Enable Zotero's local API.** Zotero → Settings → Advanced → check
   "Allow other applications on this computer to communicate with Zotero".
   (Right now the connector is up but the local API is off, so agents fall back
   to web-only until you flip this.)
2. **Prime the package once:** `uvx zotero-mcp --help` (first run downloads it).

Until both are done, the science agents still work — they just can't see your
library and rely on the open literature.

## Paper radar config

`paper_scout.py` reads `papers.config.json` (copy from
`papers.config.example.json`). Put your real keywords, categories, authors, and
`must` terms there. Scoring: keyword in title = 2, in abstract = 1, tracked
author = 3; anything below `min_score` is dropped. It's a first-pass filter — the
`paper-scout` agent does the judgement about what actually matters to you.

## Adding or editing agents

Agent files live in `.claude/agents/*.md` with frontmatter (`name`,
`description`, `model`, optional `tools`). To change one, edit its file. To let
the assistant improve a review command from your feedback, say "edit the skill"
and it runs `/edit-skill`, which updates the command and logs your exact words.
