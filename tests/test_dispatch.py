import store
import dispatch


def _row(conn, platform="tiktok", ts="2026-07-08T10:00:00Z"):
    return store.schedule(conn, app="game-shorts", platform=platform,
                          account="aigroove99", scheduled_ts=ts,
                          media_path="/tmp/x.mp4", caption="c")


def _status(conn, pid):
    return conn.execute("SELECT status, url, error FROM posts WHERE id=?", (pid,)).fetchone()


def test_success_marks_posted(tmp_path):
    conn = store.connect(str(tmp_path / "t.db"))
    pid = _row(conn)
    fake = {"tiktok": lambda row, dry: {"ok": True, "url": "https://t/1"}}
    dispatch.dispatch_once(conn, "2026-07-08T19:00:00Z", pipelines=fake)
    r = _status(conn, pid)
    assert r["status"] == "posted" and r["url"] == "https://t/1"


def test_failure_marks_failed(tmp_path):
    conn = store.connect(str(tmp_path / "t.db"))
    pid = _row(conn)
    fake = {"tiktok": lambda row, dry: {"ok": False, "error": "boom"}}
    dispatch.dispatch_once(conn, "2026-07-08T19:00:00Z", pipelines=fake)
    r = _status(conn, pid)
    assert r["status"] == "failed" and r["error"] == "boom"


def test_dry_leaves_status_unchanged(tmp_path):
    conn = store.connect(str(tmp_path / "t.db"))
    pid = _row(conn)
    fake = {"tiktok": lambda row, dry: {"ok": True, "dryRun": True}}
    dispatch.dispatch_once(conn, "2026-07-08T19:00:00Z", pipelines=fake, dry=True)
    assert _status(conn, pid)["status"] == "pending"


def test_unsupported_platform_skipped(tmp_path):
    conn = store.connect(str(tmp_path / "t.db"))
    pid = _row(conn, platform="youtube")
    dispatch.dispatch_once(conn, "2026-07-08T19:00:00Z", pipelines={})
    assert _status(conn, pid)["status"] == "pending"


def test_limit_caps_processing(tmp_path):
    conn = store.connect(str(tmp_path / "t.db"))
    a = _row(conn, ts="2026-07-08T09:00:00Z")
    b = _row(conn, ts="2026-07-08T10:00:00Z")
    fake = {"tiktok": lambda row, dry: {"ok": True, "url": "u"}}
    dispatch.dispatch_once(conn, "2026-07-08T19:00:00Z", pipelines=fake, limit=1)
    assert _status(conn, a)["status"] == "posted"
    assert _status(conn, b)["status"] == "pending"


def test_dispatch_calls_notify_on_post(tmp_path):
    conn = store.connect(str(tmp_path / "t.db"))
    store.schedule(conn, app="game-shorts", platform="tiktok", account="aigroove99",
                   scheduled_ts="2026-07-01T00:00:00Z", media_path="/x.mp4")
    seen = []
    dispatch.dispatch_once(conn, "2026-07-02T00:00:00Z",
                           pipelines={"tiktok": lambda row, dry: {"ok": True, "url": "u"}},
                           notify=lambda row, res: seen.append(res))
    assert seen and seen[0]["url"] == "u"


def test_dispatch_notify_none_default_no_error(tmp_path):
    conn = store.connect(str(tmp_path / "t2.db"))
    store.schedule(conn, app="g", platform="tiktok", account="a",
                   scheduled_ts="2026-07-01T00:00:00Z", media_path="/y.mp4")
    dispatch.dispatch_once(conn, "2026-07-02T00:00:00Z",
                           pipelines={"tiktok": lambda row, dry: {"ok": True, "url": "u"}})
