import fcntl
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

import store

_HERE = os.path.dirname(os.path.abspath(__file__))


def _tiktok_pipeline(row, dry):
    cap = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8")
    try:
        cap.write(row["caption"] or "")
        cap.close()
        cmd = ["node", os.path.join(_HERE, "dispatch_tiktok.mjs"),
               "--account", row["account"],
               "--video", row["media_path"],
               "--caption-file", cap.name]
        if dry:
            cmd.append("--dry")
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.stderr:
            sys.stderr.write(proc.stderr)
        last = [l for l in proc.stdout.splitlines() if l.strip()]
        if not last:
            return {"ok": False, "error": f"no output (exit {proc.returncode})"}
        return json.loads(last[-1])
    finally:
        os.unlink(cap.name)


PIPELINES = {"tiktok": _tiktok_pipeline}


def dispatch_once(conn, now_ts, pipelines=PIPELINES, dry=False, limit=1, notify=None):
    results = []
    for row in store.due(conn, now_ts)[:limit]:
        fn = pipelines.get(row["platform"])
        if fn is None:
            sys.stderr.write(f"skip id={row['id']}: no pipeline for {row['platform']}\n")
            continue
        res = fn(row, dry)
        if not dry:
            if res.get("ok"):
                store.mark_posted(conn, row["id"], url=res.get("url", ""), posted_ts=now_ts)
            else:
                store.mark_failed(conn, row["id"], error=res.get("error", ""), at_ts=now_ts)
            if notify:
                notify(row, res)
        results.append(res)
    return results


def _utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


if __name__ == "__main__":
    import telegram

    # Single-flight: minute-polling launchd + ~90s posts would otherwise overlap
    # and double-post the same due row. Hold an exclusive lock or exit.
    _lock = open("/tmp/social-posts-dispatch.lock", "w")
    try:
        fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit(0)
    conn = store.connect()
    now = _utc_now()
    res = dispatch_once(conn, now, dry=False, limit=1, notify=telegram.notify)
    if res:
        print(now, res)
