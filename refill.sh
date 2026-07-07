#!/bin/bash
# launchd entrypoint: top up posts.db game-shorts queue via GPU render + enqueue.
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/bin:/bin:$PATH"
mkdir -p logs
.venv/bin/python refill.py >> logs/refill.log 2>&1
