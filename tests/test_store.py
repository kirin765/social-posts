import sqlite3
import store


def test_connect_creates_posts_table(tmp_path):
    db = tmp_path / "t.db"
    conn = store.connect(str(db))
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(posts)")}
    assert cols == {
        "id", "app", "category", "platform", "account", "media_path",
        "caption", "hook_variant", "scheduled_ts", "posted_ts", "url",
        "status", "pipeline", "error",
    }
    assert conn.row_factory is sqlite3.Row


def test_schedule_inserts_pending_row():
    conn = store.connect(":memory:")
    pid = store.schedule(
        conn, app="퀵투두", platform="youtube", account="util-brand",
        scheduled_ts="2026-07-10T09:00:00Z", category="util",
        media_path="/tmp/a.mp4", caption="hi", pipeline="youtube-upload",
    )
    row = conn.execute("SELECT * FROM posts WHERE id=?", (pid,)).fetchone()
    assert row["status"] == "pending"
    assert row["app"] == "퀵투두"
    assert row["scheduled_ts"] == "2026-07-10T09:00:00Z"
    assert row["posted_ts"] is None


def test_mark_posted_sets_url_and_status():
    conn = store.connect(":memory:")
    pid = store.schedule(conn, app="a", platform="tiktok",
                         account="aigroove99", scheduled_ts="2026-07-10T09:00:00Z")
    store.mark_posted(conn, pid, url="https://tt/x", posted_ts="2026-07-10T09:01:00Z")
    row = conn.execute("SELECT * FROM posts WHERE id=?", (pid,)).fetchone()
    assert row["status"] == "posted"
    assert row["url"] == "https://tt/x"
    assert row["posted_ts"] == "2026-07-10T09:01:00Z"


def test_mark_failed_records_error():
    conn = store.connect(":memory:")
    pid = store.schedule(conn, app="a", platform="tiktok",
                         account="aigroove99", scheduled_ts="2026-07-10T09:00:00Z")
    store.mark_failed(conn, pid, error="2FA", at_ts="2026-07-10T09:01:00Z")
    row = conn.execute("SELECT status, error FROM posts WHERE id=?", (pid,)).fetchone()
    assert row["status"] == "failed"
    assert row["error"] == "2FA"


def test_due_returns_only_past_pending_sorted():
    conn = store.connect(":memory:")
    a = store.schedule(conn, app="a", platform="x", account="main",
                       scheduled_ts="2026-07-10T08:00:00Z")
    b = store.schedule(conn, app="b", platform="x", account="main",
                       scheduled_ts="2026-07-10T07:00:00Z")
    store.schedule(conn, app="c", platform="x", account="main",
                   scheduled_ts="2026-07-10T12:00:00Z")  # future
    ids = [r["id"] for r in store.due(conn, "2026-07-10T09:00:00Z")]
    assert ids == [b, a]  # earlier scheduled first, future excluded


def test_record_posted_inserts_posted_row():
    conn = store.connect(":memory:")
    pid = store.record_posted(
        conn, app="냥기록", platform="tiktok", account="asipalseri",
        url="https://tt/cat", posted_ts="2026-07-07T10:00:00Z", category="pet",
    )
    row = conn.execute("SELECT * FROM posts WHERE id=?", (pid,)).fetchone()
    assert row["status"] == "posted"
    assert row["url"] == "https://tt/cat"
    assert row["scheduled_ts"] is None


def test_query_upcoming_pending_sorted_ascending():
    conn = store.connect(":memory:")
    store.schedule(conn, app="a", platform="youtube", account="games",
                   scheduled_ts="2026-07-11T09:00:00Z")
    store.schedule(conn, app="b", platform="youtube", account="games",
                   scheduled_ts="2026-07-10T09:00:00Z")
    rows = store.query(conn, status="pending")
    assert [r["app"] for r in rows] == ["b", "a"]


def test_query_filters_by_app_and_platform():
    conn = store.connect(":memory:")
    store.record_posted(conn, app="게임X", platform="youtube",
                        account="games", url="u1", posted_ts="2026-07-07T01:00:00Z")
    store.record_posted(conn, app="게임X", platform="tiktok",
                        account="aigroove99", url="u2", posted_ts="2026-07-07T02:00:00Z")
    rows = store.query(conn, app="게임X", platform="tiktok")
    assert len(rows) == 1 and rows[0]["url"] == "u2"


def test_query_history_recent_first_with_limit():
    conn = store.connect(":memory:")
    store.record_posted(conn, app="a", platform="x", account="main",
                        url="old", posted_ts="2026-07-07T01:00:00Z")
    store.record_posted(conn, app="a", platform="x", account="main",
                        url="new", posted_ts="2026-07-07T05:00:00Z")
    rows = store.query(conn, status="posted", limit=1)
    assert len(rows) == 1 and rows[0]["url"] == "new"
