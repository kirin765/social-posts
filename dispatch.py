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
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        if proc.stderr:
            sys.stderr.write(proc.stderr)
        last = [l for l in proc.stdout.splitlines() if l.strip()]
        if not last:
            return {"ok": False, "error": f"no output (exit {proc.returncode})"}
        return json.loads(last[-1])
    finally:
        os.unlink(cap.name)


def _node_json(script, row, dry):
    cap = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8")
    try:
        cap.write(row["caption"] or "")
        cap.close()
        cmd = ["node", script, "--video", row["media_path"], "--caption-file", cap.name]
        if dry:
            cmd.append("--dry")
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        if proc.stderr:
            sys.stderr.write(proc.stderr)
        last = [l for l in proc.stdout.splitlines() if l.strip()]
        return json.loads(last[-1]) if last else {"ok": False, "error": f"no output (exit {proc.returncode})"}
    finally:
        os.unlink(cap.name)


_YT = os.path.expanduser("~/.claude/skills/youtube-upload/scripts/yt_upload.py")
_IG = os.path.expanduser("~/.claude/skills/ig-android/scripts/upload_reel.py")


def _youtube_pipeline(row, dry):
    if dry:
        return {"ok": True, "dryRun": True}
    desc = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8")
    try:
        desc.write(row["caption"] or "")
        desc.close()
        title = (row["caption"] or "post")[:100]
        proc = subprocess.run(["python3", _YT, "--video", row["media_path"],
                               "--title", title, "--description-file", desc.name],
                              capture_output=True, text=True, timeout=900)
        if proc.returncode != 0:
            return {"ok": False, "error": (proc.stderr or proc.stdout)[-300:]}
        url = next((l[5:].strip() for l in proc.stdout.splitlines() if l.startswith("URL: ")), "")
        return {"ok": True, "url": url}
    finally:
        os.unlink(desc.name)


def _ig_pipeline(row, dry):
    serial = os.environ.get("IG_ANDROID_SERIAL")
    if not serial:
        return {"ok": False, "error": "IG_ANDROID_SERIAL unset (IM-H031 device)"}
    cap = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8")
    try:
        cap.write(row["caption"] or "")
        cap.close()
        cmd = ["python3", _IG, "--serial", serial, "--account", row["account"],
               "--video", row["media_path"], "--caption-file", cap.name]
        if dry:
            cmd.append("--stop-before-share")
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        if proc.returncode == 0 and ("PUBLISHED" in proc.stdout or "Rehearsal" in proc.stdout):
            return {"ok": True, "url": ""}
        return {"ok": False, "error": (proc.stderr or proc.stdout)[-300:]}
    finally:
        os.unlink(cap.name)


def _x_pipeline(row, dry):
    return _node_json(os.path.join(_HERE, "dispatch_x.mjs"), row, dry)


PIPELINES = {"tiktok": _tiktok_pipeline, "youtube": _youtube_pipeline,
             "ig": _ig_pipeline, "x": _x_pipeline}


def dispatch_once(conn, now_ts, pipelines=PIPELINES, dry=False, limit=1, notify=None):
    results = []
    for row in store.due(conn, now_ts)[:limit]:
        fn = pipelines.get(row["platform"])
        if fn is None:
            sys.stderr.write(f"skip id={row['id']}: no pipeline for {row['platform']}\n")
            continue
        try:
            res = fn(row, dry)
        except Exception as e:
            res = {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}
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
