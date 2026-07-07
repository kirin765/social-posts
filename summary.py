import argparse
from datetime import datetime, timedelta, timezone

import store
import telegram


def _parse(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def _iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _group(rows):
    counts = {}
    for r in rows:
        key = f'{r["app"]}/{r["platform"]}'
        counts[key] = counts.get(key, 0) + 1
    return counts


def _breakdown(rows):
    counts = _group(rows)
    return "\n".join(f"- {k}: {v}건" for k, v in sorted(counts.items()))


def build(conn, now_ts):
    now = _parse(now_ts)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    yesterday_start = today_start - timedelta(days=1)
    tomorrow_end = today_start + timedelta(days=2)

    posted_rows = [
        r for r in store.query(conn, status="posted", since_ts=_iso(yesterday_start))
        if r["posted_ts"] and _parse(r["posted_ts"]) < today_start
    ]
    upcoming_rows = [
        r for r in store.query(conn, status="pending")
        if r["scheduled_ts"] and today_start <= _parse(r["scheduled_ts"]) < tomorrow_end
    ]

    lines = [f"📊 일일 요약 ({today_start.strftime('%Y-%m-%d')})",
             f"어제({yesterday_start.strftime('%Y-%m-%d')}) 게시 {len(posted_rows)}건"]
    if posted_rows:
        lines.append(_breakdown(posted_rows))
    lines.append(f"오늘/내일 예정 {len(upcoming_rows)}건")
    if upcoming_rows:
        lines.append(_breakdown(upcoming_rows))
    return "\n".join(lines)


def send(conn, now_ts, *, creds_path="~/niche-finder/.env"):
    return telegram.send_text(build(conn, now_ts), creds_path=creds_path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--send", action="store_true")
    args = ap.parse_args()

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn = store.connect()
    if args.send:
        print(now, send(conn, now))
    else:
        print(build(conn, now))
