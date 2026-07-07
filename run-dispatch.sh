#!/bin/bash
# launchd entrypoint: dispatch one due post via posts.db. Single-flight lock is
# handled inside dispatch.py (fcntl), so overlapping minute ticks are safe.
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/bin:/bin:$PATH"
mkdir -p logs
.venv/bin/python dispatch.py >> logs/dispatch.log 2>&1
