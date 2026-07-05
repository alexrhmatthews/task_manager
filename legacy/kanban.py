#!/usr/bin/env python3
"""
kanban.py

Generates an HTML kanban board from your Taskwarrior data.
Columns are grouped by context tag. Opens in your default browser.

Usage:
    python3 kanban.py                       # full board, all pending
    python3 kanban.py 204 205 206           # only these task IDs
    python3 kanban.py +inbox                # any Taskwarrior filter
    python3 kanban.py due.before:today      # e.g. overdue set
    python3 kanban.py --contexts lab,analysis,write   # specific columns
    python3 kanban.py --by project          # group by project instead
    python3 kanban.py --title "About to nuke" 204 205  # label the board
    python3 kanban.py --watch               # regenerate every 10 seconds

Any argument that is not a known --flag is passed straight to
`task <args> export` as a filter, so you can preview the exact set of
tasks you are about to act on before deciding anything.
"""

import json
import subprocess
import sys
import os
import tempfile
import webbrowser
import time
from datetime import datetime, date
from pathlib import Path

# Your context tags, in the column order you want
DEFAULT_CONTEXTS = [
    "inbox",
    "lab",
    "analysis",
    "read",
    "write",
    "understanding_phd",
    "admin_phd",
    "admin_personal",
    "emails",
    "social",
    "connections",
    "errands",
    "financial",
    "sports",
    "low_energy",
    "hmw",
    "waiting",
    "tickler",
    "someday",
]

# Display names (optional, falls back to tag name)
CONTEXT_LABELS = {
    "inbox": "📥 Inbox",
    "lab": "🔬 Lab",
    "analysis": "📊 Analysis",
    "read": "📖 Read",
    "write": "✍️ Write",
    "understanding_phd": "🧠 Understanding",
    "admin_phd": "🎓 Admin (PhD)",
    "admin_personal": "🏠 Admin (Personal)",
    "emails": "📧 Emails",
    "social": "👋 Social",
    "connections": "🤝 Connections",
    "errands": "🏃 Errands",
    "financial": "💰 Financial",
    "sports": "🏅 Sports",
    "low_energy": "🔋 Low Energy",
    "hmw": "💡 HMW",
    "waiting": "⏳ Waiting",
    "tickler": "⏰ Tickler",
    "someday": "🌤 Someday",
}

PRIORITY_COLORS = {
    "H": "#ef4444",
    "M": "#f59e0b",
    "L": "#3b82f6",
}

PRIORITY_LABELS = {
    "H": "!!!",
    "M": "!!",
    "L": "!",
}


def get_tasks(filter_terms: list[str] | None = None) -> list[dict]:
    """Export tasks from Taskwarrior as JSON.

    filter_terms is passed straight through to `task <terms> export`.
    Defaults to all pending tasks when no filter is given.
    """
    terms = filter_terms if filter_terms else ["status:pending"]
    result = subprocess.run(
        ["task", *terms, "export"],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        print(f"Error running task export: {result.stderr}")
        sys.exit(1)
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        # Taskwarrior sometimes outputs empty for no tasks
        return []


def get_completed_this_week() -> list[dict]:
    """Get tasks completed in the last 7 days."""
    result = subprocess.run(
        ["task", "status:completed", "end.after:today-7d", "export"],
        capture_output=True, text=True
    )
    try:
        return json.loads(result.stdout)
    except (json.JSONDecodeError, Exception):
        return []


def group_by_context(tasks: list[dict], contexts: list[str]) -> dict:
    """Group tasks into columns by context tag."""
    columns = {ctx: [] for ctx in contexts}
    columns["_uncategorized"] = []

    for task in tasks:
        tags = task.get("tags", [])
        placed = False
        for ctx in contexts:
            if ctx in tags:
                columns[ctx].append(task)
                placed = True
                break  # Only place in first matching column
        if not placed:
            columns["_uncategorized"].append(task)

    return columns


def group_by_project(tasks: list[dict]) -> dict:
    """Group tasks into columns by project."""
    columns = {}
    for task in tasks:
        proj = task.get("project", "(no project)")
        if proj not in columns:
            columns[proj] = []
        columns[proj].append(task)
    return columns


def is_overdue(task: dict) -> bool:
    """Check if a task is overdue."""
    due = task.get("due")
    if not due:
        return False
    try:
        due_date = datetime.strptime(due[:10], "%Y%m%d").date()
        return due_date < date.today()
    except (ValueError, TypeError):
        try:
            due_date = datetime.fromisoformat(due).date()
            return due_date < date.today()
        except (ValueError, TypeError):
            return False


def format_due(task: dict) -> str:
    """Format a due date for display."""
    due = task.get("due")
    if not due:
        return ""
    try:
        due_date = datetime.strptime(due[:10], "%Y%m%d").date()
    except (ValueError, TypeError):
        try:
            due_date = datetime.fromisoformat(due).date()
        except (ValueError, TypeError):
            return due[:10]

    today = date.today()
    delta = (due_date - today).days

    if delta < 0:
        return f"overdue {abs(delta)}d"
    elif delta == 0:
        return "today"
    elif delta == 1:
        return "tomorrow"
    elif delta < 7:
        return due_date.strftime("%A")
    else:
        return due_date.strftime("%b %d")


def render_card(task: dict) -> str:
    """Render a single task card as HTML."""
    desc = task.get("description", "")
    task_id = task.get("id", "?")
    project = task.get("project", "")
    priority = task.get("priority", "")
    tags = task.get("tags", [])
    annotations = task.get("annotations", [])
    urgency = task.get("urgency", 0)

    overdue = is_overdue(task)
    due_str = format_due(task)

    # Priority indicator
    pri_html = ""
    if priority in PRIORITY_COLORS:
        pri_html = (
            f'<span class="priority" style="color:{PRIORITY_COLORS[priority]}">'
            f'{PRIORITY_LABELS[priority]}</span>'
        )

    # Due date
    due_html = ""
    if due_str:
        due_class = "due overdue" if overdue else "due"
        due_html = f'<span class="{due_class}">{due_str}</span>'

    # Project badge
    proj_html = ""
    if project:
        proj_html = f'<span class="project">{project}</span>'

    # Annotation (show first one as subtitle)
    anno_html = ""
    if annotations:
        first = annotations[-1].get("description", "")[:80]
        if first:
            anno_html = f'<div class="annotation">{first}</div>'

    # Tags (exclude context tags and common ones to reduce noise)
    display_tags = [t for t in tags if t not in DEFAULT_CONTEXTS
                    and t not in ("inbox", "someday", "tickler", "waiting")]
    tags_html = ""
    if display_tags:
        tags_html = '<div class="tags">' + \
            "".join(f'<span class="tag">@{t}</span>' for t in display_tags[:3]) + \
            "</div>"

    border_color = PRIORITY_COLORS.get(priority, "var(--border)")

    return f"""
    <div class="card" style="border-left: 3px solid {border_color}">
        <div class="card-header">
            <span class="card-id">#{task_id}</span>
            {pri_html}
            {due_html}
        </div>
        <div class="card-desc">{desc}</div>
        {anno_html}
        <div class="card-footer">
            {proj_html}
            {tags_html}
        </div>
    </div>
    """


def render_board(columns: dict, contexts: list[str],
                 completed_count: int, group_by: str,
                 title: str | None = None) -> str:
    """Render the full HTML board."""

    # Build column HTML
    cols_html = ""
    total = 0

    col_order = contexts if group_by == "context" else sorted(columns.keys())

    for ctx in col_order:
        tasks = columns.get(ctx, [])
        if group_by == "context" and not tasks and ctx != "inbox":
            continue  # Hide empty non-inbox columns

        label = CONTEXT_LABELS.get(ctx, ctx.replace("-", " ").title())
        count = len(tasks)
        total += count

        # Sort: overdue first, then by urgency descending
        tasks.sort(key=lambda t: (
            -int(is_overdue(t)),
            -t.get("urgency", 0)
        ))

        cards_html = "\n".join(render_card(t) for t in tasks)

        cols_html += f"""
        <div class="column">
            <div class="column-header">
                <span class="column-title">{label}</span>
                <span class="column-count">{count}</span>
            </div>
            <div class="column-body">
                {cards_html}
            </div>
        </div>
        """

    # Handle uncategorized
    uncat = columns.get("_uncategorized", [])
    if uncat and group_by == "context":
        total += len(uncat)
        cards_html = "\n".join(render_card(t) for t in uncat)
        cols_html += f"""
        <div class="column">
            <div class="column-header">
                <span class="column-title">❓ Uncategorized</span>
                <span class="column-count">{len(uncat)}</span>
            </div>
            <div class="column-body">
                {cards_html}
            </div>
        </div>
        """

    now = datetime.now().strftime("%A %d %B, %H:%M")
    grouped_by = "project" if group_by == "project" else "context"
    heading = title if title else f"Task Board &middot; by {grouped_by}"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Task Board</title>
<style>
    :root {{
        --bg: #0f1117;
        --surface: #1a1d27;
        --card-bg: #22252f;
        --border: #2e3140;
        --text: #e2e4e9;
        --text-dim: #8b8fa3;
        --text-faint: #5c5f73;
        --accent: #6c9eff;
        --danger: #ef4444;
        --success: #22c55e;
    }}

    @media (prefers-color-scheme: light) {{
        :root {{
            --bg: #f0f2f5;
            --surface: #ffffff;
            --card-bg: #ffffff;
            --border: #e0e2e8;
            --text: #1a1d27;
            --text-dim: #6b7080;
            --text-faint: #9ca0b0;
            --accent: #4a7cdb;
            --danger: #dc2626;
            --success: #16a34a;
        }}
    }}

    * {{ margin: 0; padding: 0; box-sizing: border-box; }}

    body {{
        font-family: 'JetBrains Mono', 'SF Mono', 'Fira Code', monospace;
        background: var(--bg);
        color: var(--text);
        min-height: 100vh;
    }}

    .header {{
        padding: 16px 24px;
        background: var(--surface);
        border-bottom: 1px solid var(--border);
        display: flex;
        justify-content: space-between;
        align-items: center;
    }}

    .header h1 {{
        font-size: 14px;
        font-weight: 600;
        letter-spacing: 0.5px;
        text-transform: uppercase;
        color: var(--text-dim);
    }}

    .header .stats {{
        font-size: 12px;
        color: var(--text-faint);
    }}

    .header .stats .done {{
        color: var(--success);
    }}

    .board {{
        display: flex;
        gap: 12px;
        padding: 16px;
        overflow-x: auto;
        min-height: calc(100vh - 53px);
        align-items: flex-start;
    }}

    .column {{
        min-width: 260px;
        max-width: 300px;
        flex-shrink: 0;
        background: var(--surface);
        border-radius: 8px;
        border: 1px solid var(--border);
        display: flex;
        flex-direction: column;
        max-height: calc(100vh - 85px);
    }}

    .column-header {{
        padding: 12px 14px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        border-bottom: 1px solid var(--border);
        position: sticky;
        top: 0;
        background: var(--surface);
        border-radius: 8px 8px 0 0;
    }}

    .column-title {{
        font-size: 12px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.3px;
    }}

    .column-count {{
        font-size: 11px;
        color: var(--text-faint);
        background: var(--bg);
        padding: 2px 7px;
        border-radius: 10px;
    }}

    .column-body {{
        padding: 8px;
        overflow-y: auto;
        flex: 1;
    }}

    .card {{
        background: var(--card-bg);
        border: 1px solid var(--border);
        border-radius: 6px;
        padding: 10px 12px;
        margin-bottom: 6px;
        transition: transform 0.1s;
    }}

    .card:hover {{
        transform: translateY(-1px);
        border-color: var(--accent);
    }}

    .card-header {{
        display: flex;
        align-items: center;
        gap: 6px;
        margin-bottom: 4px;
        font-size: 11px;
    }}

    .card-id {{
        color: var(--text-faint);
        font-size: 10px;
    }}

    .priority {{
        font-weight: 700;
        font-size: 11px;
    }}

    .due {{
        margin-left: auto;
        color: var(--text-dim);
        font-size: 10px;
    }}

    .due.overdue {{
        color: var(--danger);
        font-weight: 600;
    }}

    .card-desc {{
        font-size: 12px;
        line-height: 1.4;
        color: var(--text);
    }}

    .annotation {{
        font-size: 10px;
        color: var(--text-faint);
        margin-top: 4px;
        font-style: italic;
        line-height: 1.3;
    }}

    .card-footer {{
        display: flex;
        flex-wrap: wrap;
        gap: 4px;
        margin-top: 6px;
    }}

    .project {{
        font-size: 10px;
        color: var(--accent);
        background: rgba(108, 158, 255, 0.1);
        padding: 1px 6px;
        border-radius: 3px;
    }}

    .tag {{
        font-size: 10px;
        color: var(--text-faint);
        background: var(--bg);
        padding: 1px 5px;
        border-radius: 3px;
    }}

    .tags {{
        display: flex;
        gap: 3px;
        flex-wrap: wrap;
    }}
</style>
</head>
<body>
    <div class="header">
        <h1>{heading}</h1>
        <div class="stats">
            {total} pending &middot;
            <span class="done">{completed_count} done this week</span>
            &middot; {now}
        </div>
    </div>
    <div class="board">
        {cols_html}
    </div>
</body>
</html>"""


def open_in_browser(url: str) -> None:
    """Open the board in a browser, but never crash if headless."""
    try:
        if webbrowser.open(url):
            print("Opened in browser.")
        else:
            print(f"Open it manually: {url}")
    except Exception:
        print(f"Open it manually: {url}")


def main():
    group_by = "context"
    contexts = DEFAULT_CONTEXTS
    watch = False
    title = None
    filter_terms: list[str] = []

    args = sys.argv[1:]
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--watch":
            watch = True
        elif a == "--by":
            i += 1
            if i < len(args) and args[i] == "project":
                group_by = "project"
        elif a == "--contexts":
            i += 1
            if i < len(args):
                contexts = args[i].split(",")
        elif a == "--title":
            i += 1
            if i < len(args):
                title = args[i]
        else:
            # anything else is a Taskwarrior filter term (IDs, +tags, attrs)
            filter_terms.append(a)
        i += 1

    # Write next to the script (a host-visible, shared location) rather
    # than /tmp, which may be a private/sandboxed tmpfs the browser can't see.
    output_path = Path(__file__).resolve().parent / "task-board.html"

    def generate():
        tasks = get_tasks(filter_terms or None)
        completed = get_completed_this_week()

        if group_by == "project":
            columns = group_by_project(tasks)
        else:
            columns = group_by_context(tasks, contexts)

        html = render_board(columns, contexts, len(completed),
                            group_by, title)

        with open(output_path, "w") as f:
            f.write(html)

        flt = " ".join(filter_terms) if filter_terms else "all pending"
        print(f"Board: {output_path} ({len(tasks)} tasks | filter: {flt})")
        return len(tasks)

    count = generate()

    if not watch:
        open_in_browser(f"file://{output_path}")
    else:
        open_in_browser(f"file://{output_path}")
        print("Watching for changes (Ctrl+C to stop)...")
        try:
            while True:
                time.sleep(10)
                new_count = generate()
                if new_count != count:
                    print(f"  Updated: {new_count} tasks")
                    count = new_count
        except KeyboardInterrupt:
            print("\nStopped.")


if __name__ == "__main__":
    main()
