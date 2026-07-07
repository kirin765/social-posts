import glob
import json
import os
from datetime import datetime, timedelta

import store


def _add_days(iso_ts, days):
    dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00")) + timedelta(days=days)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _exists(conn, media_path):
    return conn.execute("SELECT 1 FROM posts WHERE media_path=?", (media_path,)).fetchone() is not None


def enqueue(conn, queue_dir, *, start_ts, account="aigroove99", per_day=1):
    ids = []
    metas = sorted(glob.glob(os.path.join(queue_dir, "*.json")))
    idx = 0
    for meta_path in metas:
        meta = json.loads(open(meta_path, encoding="utf-8").read())
        mp4 = meta.get("mp4")
        media_path = os.path.abspath(os.path.join(queue_dir, mp4)) if mp4 else None
        if not media_path or not os.path.exists(media_path):
            continue
        if _exists(conn, media_path):
            continue
        scheduled_ts = _add_days(start_ts, idx // per_day)
        pid = store.schedule(conn, app="game-shorts", category="game",
                             platform="tiktok", account=account,
                             scheduled_ts=scheduled_ts, media_path=media_path,
                             caption=meta.get("caption"), pipeline="tiktok-skill")
        ids.append(pid)
        idx += 1
    return ids
