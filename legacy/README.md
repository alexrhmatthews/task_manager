# legacy/ — superseded Taskwarrior-era files

These are the files from the original Taskwarrior-backed system, kept for
reference until the Trello/MCP rewrite is fully verified. They are no longer
used by the running system.

| File | Was |
|------|-----|
| `kanban_server.py` | Live board + proposal window backed by Taskwarrior. Replaced by `trello_server.py` + `board_pages.py`. |
| `tw` | The agent CLI (propose/commit against Taskwarrior). Replaced by the MCP tools in `mcp_server.py`. |
| `setup-taskwarrior.sh` | One-time Taskwarrior config. Not needed; Trello is the store now. |
| `kanban.py` | Static HTML snapshot board. |
| `trello-import.py` | Old importer that generated `task add` commands. Its list/label maps live on in `gtd_map.py`; bulk loading is now `trello_bulk_import.py`. |
| `import-tasks.sh` | A generated import script (historical artifact). |

Once the new system has run happily for a while, this folder can be deleted.
