from datetime import datetime, timedelta
import store
from enqueue_gameshorts import enqueue

def _add_days(iso_ts, days):
    dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00")) + timedelta(days=days)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")

def pending_days(conn, app="game-shorts"):
    return len(store.query(conn, status="pending", app=app))

def next_start_ts(conn, now_ts, app="game-shorts"):
    rows = store.query(conn, status="pending", app=app)
    last = max((r["scheduled_ts"] for r in rows if r["scheduled_ts"]), default=None)
    return _add_days(last or now_ts, 1)

def refill(conn, queue_dir, *, now_ts, render_fn, threshold=3, account="aigroove99"):
    if pending_days(conn) >= threshold:
        return {"rendered": False, "enqueued": []}
    render_fn()
    ids = enqueue(conn, queue_dir, start_ts=next_start_ts(conn, now_ts), account=account)
    return {"rendered": True, "enqueued": ids}
