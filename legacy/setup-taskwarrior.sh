#!/bin/bash
# setup-taskwarrior.sh
#
# Configures Taskwarrior with your GTD taxonomy.
# Run once after installing Taskwarrior: bash setup-taskwarrior.sh
#
# Safe to re-run (appends only if config not already present).

set -e

TASKRC="$HOME/.taskrc"

# Ensure taskwarrior is installed
if ! command -v task &> /dev/null; then
    echo "Taskwarrior not found. Install it first:"
    echo "  Debian/Ubuntu: sudo apt install taskwarrior"
    echo "  Arch:          sudo pacman -S task"
    echo "  Fedora:        sudo dnf install task"
    exit 1
fi

# Create default config if it doesn't exist
if [ ! -f "$TASKRC" ]; then
    echo "Creating default config..."
    task version > /dev/null 2>&1 || true
fi

# Check if we've already configured
if grep -q "# === ALEX GTD CONFIG ===" "$TASKRC" 2>/dev/null; then
    echo "Already configured. To reconfigure, remove everything below"
    echo "'# === ALEX GTD CONFIG ===' in $TASKRC and re-run."
    exit 0
fi

echo "Configuring Taskwarrior..."

cat >> "$TASKRC" << 'GTDCONFIG'

# === ALEX GTD CONFIG ===

# --- Display ---
dateformat=Y-M-D
weekstart=monday
default.command=next

# --- Inbox report ---
report.inbox.description=Unprocessed inbox items
report.inbox.columns=id,entry.age,description
report.inbox.filter=+inbox status:pending
report.inbox.sort=entry+
report.inbox.labels=ID,Age,Description

# --- Waiting report ---
report.wait.description=Waiting-for items
report.wait.columns=id,description,project,tags
report.wait.filter=+waiting status:pending
report.wait.sort=project+

# --- Someday report ---
report.someday.description=Someday/maybe items
report.someday.columns=id,modified.age,description,project,tags
report.someday.filter=+someday status:pending
report.someday.sort=modified+

# --- Review report (all pending, grouped) ---
report.review.description=Weekly review dashboard
report.review.columns=id,project,description,due,tags
report.review.filter=status:pending -someday -waiting
report.review.sort=project+/urgency-

# --- Tickler report ---
report.tickler.description=Tickler items (upcoming)
report.tickler.columns=id,wait,description,project
report.tickler.filter=+tickler status:waiting
report.tickler.sort=wait+

# --- Urgency tweaks ---
# Inbox items float to top (process them, don't work them)
urgency.user.tag.inbox.coefficient=15.0
# Waiting items sink (blocked, can't act)
urgency.user.tag.waiting.coefficient=-6.0
# Someday items sink further
urgency.user.tag.someday.coefficient=-10.0
# Low-energy items sink slightly
urgency.user.tag.low_energy.coefficient=-2.0
# Tickler items are hidden by wait: anyway, but just in case
urgency.user.tag.tickler.coefficient=-8.0

# --- Context definitions ---
# Switch with: task context phd / task context personal / task context none
context.phd.read=+lab or +analysis or +read or +write or +understanding_phd or +admin_phd or +emails
context.phd.write=+phd
context.personal.read=+admin_personal or +errands or +financial or +social or +connections or +sports
context.personal.write=+personal
context.lowenergy.read=+low_energy or +emails or +read
context.lowenergy.write=+low_energy

# --- Color theme tweaks (optional, looks nice in terminal) ---
color.tag.inbox=white on rgb010
color.tag.waiting=gray10
color.tag.someday=gray10
color.overdue=bold red
color.due.today=bold yellow

GTDCONFIG

echo "Done. Taskwarrior configured with your GTD taxonomy."
echo ""
echo "Quick test:"
echo "  task add 'Test inbox item' +inbox"
echo "  task inbox"
echo "  task 1 done"
echo ""
echo "Your contexts:"
echo "  +inbox +lab +analysis +read +write +understanding_phd"
echo "  +admin_phd +admin_personal +emails +social +connections"
echo "  +errands +financial +low_energy +hmw +sports +waiting +someday"
echo ""
echo "Your reports:"
echo "  task inbox     - unprocessed items"
echo "  task wait      - waiting-for items"
echo "  task someday   - someday/maybe"
echo "  task tickler   - upcoming tickler items"
echo "  task review    - weekly review dashboard"
echo ""
echo "Contexts (filter your view):"
echo "  task context phd        - PhD work only"
echo "  task context personal   - personal stuff only"
echo "  task context lowenergy  - low_energy tasks"
echo "  task context none       - clear filter"
