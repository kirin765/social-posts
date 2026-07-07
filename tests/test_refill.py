import os, json, tempfile
import store, refill

def _db():
    return store.connect(":memory:")

def _queue(tmp, names):
    for n in names:
        mp4 = os.path.join(tmp, n + ".mp4")
        open(mp4, "w").close()
        json.dump({"mp4": n + ".mp4", "caption": "c"}, open(os.path.join(tmp, n + ".json"), "w"))

def test_pending_days_counts_future_pending():
    conn = _db()
    store.schedule(conn, app="game-shorts", platform="tiktok", account="aigroove99",
                   scheduled_ts="2026-07-10T10:00:00Z", media_path="/a.mp4")
    store.schedule(conn, app="game-shorts", platform="tiktok", account="aigroove99",
                   scheduled_ts="2026-07-11T10:00:00Z", media_path="/b.mp4")
    assert refill.pending_days(conn) == 2

def test_next_start_ts_after_last_pending():
    conn = _db()
    store.schedule(conn, app="game-shorts", platform="tiktok", account="aigroove99",
                   scheduled_ts="2026-07-11T10:00:00Z", media_path="/b.mp4")
    assert refill.next_start_ts(conn, "2026-07-07T10:00:00Z") == "2026-07-12T10:00:00Z"

def test_next_start_ts_no_pending_uses_now_plus_1d():
    conn = _db()
    assert refill.next_start_ts(conn, "2026-07-07T10:00:00Z") == "2026-07-08T10:00:00Z"

def test_refill_skips_when_enough():
    conn = _db()
    for d in ("08", "09", "10"):
        store.schedule(conn, app="game-shorts", platform="tiktok", account="aigroove99",
                       scheduled_ts=f"2026-07-{d}T10:00:00Z", media_path=f"/{d}.mp4")
    called = []
    r = refill.refill(conn, "/nope", now_ts="2026-07-07T10:00:00Z",
                      render_fn=lambda: called.append(1), threshold=3)
    assert r["rendered"] is False and called == []

def test_refill_renders_and_enqueues_when_low():
    conn = _db()
    tmp = tempfile.mkdtemp()
    _queue(tmp, ["clipA", "clipB"])
    r = refill.refill(conn, tmp, now_ts="2026-07-07T10:00:00Z",
                      render_fn=lambda: None, threshold=3)
    assert r["rendered"] is True and len(r["enqueued"]) == 2
    assert refill.pending_days(conn) == 2
