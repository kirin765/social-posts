#!/bin/bash
# launchd entrypoint: send daily Telegram summary (yesterday posted + today/tomorrow due).
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/bin:/bin:$PATH"
mkdir -p logs
.venv/bin/python summary.py --send >> logs/summary.log 2>&1
