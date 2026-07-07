import argparse
import html
from datetime import datetime, timezone

import store

_STYLE = """
body { font-family: -apple-system, sans-serif; background: #111; color: #eee; padding: 16px; }
h1 { font-size: 18px; }
.day { border: 1px solid #333; border-radius: 6px; padding: 8px 12px; margin-bottom: 10px; }
.day-header { font-weight: bold; margin-bottom: 6px; }
.post { padding: 3px 0; border-top: 1px solid #222; }
.post:first-of-type { border-top: none; }
.status-posted { color: #4caf50; }
.status-pending { color: #ffb300; }
.empty { color: #888; font-style: italic; }
a { color: #66b3ff; }
"""


def _parse(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def _post_date_key(row):
    ts = row["posted_ts"] if row["status"] == "posted" else row["scheduled_ts"]
    ts = ts or row["posted_ts"] or row["scheduled_ts"]
    return _parse(ts).strftime("%Y-%m-%d") if ts else None


def _collect(conn, month):
    by_day = {}
    for row in store.query(conn):
        key = _post_date_key(row)
        if key and key.startswith(month):
            by_day.setdefault(key, []).append(row)
    return dict(sorted(by_day.items()))


def _render_post(row):
    status = row["status"]
    parts = [
        f'<span class="status-{html.escape(status)}">{html.escape(status)}</span>',
        html.escape(row["platform"]),
        html.escape(row["account"]),
        html.escape(row["app"]),
    ]
    if row["url"]:
        parts.append(f'<a href="{html.escape(row["url"])}">link</a>')
    return f'<div class="post">{" · ".join(parts)}</div>'


def render(conn, month):
    by_day = _collect(conn, month)

    body = []
    if not by_day:
        body.append('<p class="empty">No posts this month.</p>')
    for day, rows in by_day.items():
        posts_html = "\n".join(_render_post(r) for r in rows)
        body.append(
            f'<div class="day"><div class="day-header">{day}</div>{posts_html}</div>'
        )

    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>Posts calendar — {month}</title>
<style>{_STYLE}</style>
</head>
<body>
<h1>Posts calendar — {month}</h1>
{''.join(body)}
</body>
</html>
"""


def write(conn, month, out_path):
    with open(out_path, "w") as f:
        f.write(render(conn, month))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", default=datetime.now(timezone.utc).strftime("%Y-%m"))
    ap.add_argument("--out", default="calendar.html")
    args = ap.parse_args()

    conn = store.connect()
    write(conn, args.month, args.out)
    print(args.out)
