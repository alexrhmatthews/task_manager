# Obsidian Vault Map (routing guide for the agent)

Purpose: decide where a converted note belongs. PARA-style (Projects / Areas /
Resources) plus specialised research folders. Rules: never delete or overwrite,
only append or create; tag AI content; British spelling; no em dashes. The agent
proposes a destination; Alex pastes into the vault himself.

## Decision order (stop at first match)

1. Dated / journal / meeting-of-the-day  -> `01-Daily/`
2. About one named person                -> `07-People/`
3. One academic paper (filename=citekey) -> `08-Literature/`
4. Concrete experiment/animal/protocol   -> `05-Experiments/`
5. Active piece of work with an outcome   -> `02-Projects/`
6. Standing life domain, not a task       -> `03-Areas/`
7. AI-produced drafting/summary           -> `11-AI-Generated/`
8. Raw research spark                      -> `12-Insights-Inbox/` (later `06-Insights/`)
9. Otherwise reference knowledge           -> `04-Resources/<topic>/`

## Folder reference

| Folder | What goes here | Filename |
|---|---|---|
| `01-Daily/` | Dated notes, meetings, daily logs | `YYYY-MM-DD` or `topic DD-MM-YYYY` |
| `02-Projects/` | Active work with an end state (subfolders: Work, Personal, Crossmodal task) | descriptive title |
| `03-Areas/` | Ongoing life/research domains (Health, Finances, PhD research, Career, Habits) | domain name |
| `04-Resources/` | Topic knowledge base, one subfolder per topic | title inside topic folder |
| `05-Experiments/` | Protocols, training stages, acquisition; subfolder per run | descriptive title |
| `06-Insights/` | Developed research insights (promoted from inbox) | insight title |
| `07-People/` | One note per person | person name |
| `08-Literature/` | One note per paper | citekey |
| `09-Templates/` | Templates, scripts, snippets | template name |
| `10-Reviews/` | Weekly/Monthly reviews and indexes | period |
| `11-AI-Generated/` | AI drafting, summaries, coding plans, lit maps | descriptive title |
| `12-Insights-Inbox/` | Raw research sparks awaiting triage | idea title |
| `99-Archive/` | Dead/superseded notes | keep original name |

## 04-Resources topic folders (route into existing ones)

Research: `Noradrenaline Project`, `Acetylcholine Project`, `Maps_of_literature_me`,
`Specific Literature`, `Methods`, `Brain areas`, `Machine Learning Bayesan Inference`,
`Understanding Machine learning`, `Neuroscience Lectures`, `Neuroscience Questions`,
`Neurotech`, `Paul Bays projec`, `LLM_debate`, `Half Baked Ideas`.

PhD admin: `PhD Thesis`, `pHd requirements`, `Grants and proposals`, `Jeff Lab Admin`,
`Meetings`, `Debriefs`, `My Talks`, `Courses`, `CAF`, `Writing lessons from jeff`,
`Science Communciation`.

Life: `Financial`, `Sports`, `Clubs`, `Gigs`, `Fun-Todos`, `Media Recommendations`,
`Bookings`, `Politics`, `Specific Contacts`, `Computer Setup`, `AI workflow`,
`Note_system`, `LifeOS`.

## Special routing rules

- `03-Areas/Life Lessons/` holds ADVICE, subfoldered by domain (career, neuroscience,
  people, grantmanship, ...). Any advice-type note pipes here, linked in-note to the
  person who gave it.
- `Politics` (under Resources/Life) = notes about people and dynamics: who knows whom,
  who thinks what, standing.
- Actionable items are NOT notes: they stay on the Trello board, not the vault.

## New folders worth creating

(none specified yet — ask Alex before creating a new top-level or topic folder)
