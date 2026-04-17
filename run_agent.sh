#!/bin/bash

# =============================================================================
# run_agent.sh — AI Email Extraction Pipeline Runner
#
# Default (no args): processes today's emails (UTC+8 timezone).
#
# Usage:
#   ./run_agent.sh                                            # today's emails at UTC+8 (default)
#   ./run_agent.sh --mode unread                              # all unread emails
#   ./run_agent.sh --mode date-range --from-date 2024-01-15  # single specific day
#   ./run_agent.sh --mode date-range --from-date 2024-01-01 --to-date 2024-01-31
#
# Cron example (run daily at 11pm UTC+8 = 3pm UTC):
#   0 15 * * * /Users/jongos/Desktop/projects/mail_handler/run_agent.sh
# =============================================================================

# Exit immediately if a command exits with a non-zero status
set -e

# Define absolute paths (Cron runs in a limited environment, so absolute paths are strictly required)
PROJECT_DIR="/Users/jongos/Desktop/projects/mail_handler" # your project dir
VENV_PYTHON="/Users/jongos/Desktop/projects/venv/bin/python3" # Your env
MAIN_SCRIPT="$PROJECT_DIR/main.py"
CRON_LOG="$PROJECT_DIR/logs/cron.log"

# Navigate to the project directory so local relative paths (like .env and credentials.json) resolve correctly
cd "$PROJECT_DIR"

# If no arguments provided, default to date-range mode for today in UTC+8
if [ $# -eq 0 ]; then
    TODAY=$(TZ="Asia/Taipei" date '+%Y-%m-%d')
    set -- --mode date-range --from-date "$TODAY" --to-date "$TODAY"
fi

# Add timestamp and execute the Python script, appending output and errors to the cron log
echo "========================================" >> "$CRON_LOG"
echo "[$(date '+%Y-%m-%d %H:%M:%S')] Starting AI Email Extraction Pipeline... args: $*" >> "$CRON_LOG"

# Pass all arguments through to main.py
"$VENV_PYTHON" "$MAIN_SCRIPT" "$@" >> "$CRON_LOG" 2>&1

echo "[$(date '+%Y-%m-%d %H:%M:%S')] Pipeline execution finished." >> "$CRON_LOG"