import subprocess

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


def test_pipelines_has_all_platforms():
    import dispatch
    assert {"tiktok", "youtube", "ig", "x"}.issubset(dispatch.PIPELINES)


def test_youtube_dry_no_subprocess(monkeypatch):
    import dispatch
    monkeypatch.setattr(dispatch.subprocess, "run",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("subprocess called on dry")))
    assert dispatch._youtube_pipeline({"media_path": "/v.mp4", "caption": "t"}, True) == {"ok": True, "dryRun": True}


def test_youtube_parses_url(monkeypatch):
    import dispatch
    class P: returncode = 0; stdout = "OK: video id=abc\nURL: https://youtu.be/abc\n"; stderr = ""
    monkeypatch.setattr(dispatch.subprocess, "run", lambda *a, **k: P())
    assert dispatch._youtube_pipeline({"media_path": "/v.mp4", "caption": "t"}, False) == {"ok": True, "url": "https://youtu.be/abc"}


def test_ig_missing_serial(monkeypatch):
    import dispatch
    monkeypatch.delenv("IG_ANDROID_SERIAL", raising=False)
    r = dispatch._ig_pipeline({"media_path": "/v.mp4", "account": "asipalseri", "caption": "c"}, False)
    assert r["ok"] is False and "IG_ANDROID_SERIAL" in r["error"]


def test_ig_rehearsal_ok(monkeypatch):
    import dispatch
    monkeypatch.setenv("IG_ANDROID_SERIAL", "1.2.3.4:5555")
    class P: returncode = 0; stdout = "Rehearsal complete — stopped before share."; stderr = ""
    monkeypatch.setattr(dispatch.subprocess, "run", lambda *a, **k: P())
    assert dispatch._ig_pipeline({"media_path": "/v.mp4", "account": "asipalseri", "caption": "c"}, True)["ok"] is True


def test_dispatch_marks_failed_when_pipeline_raises(tmp_path):
    conn = store.connect(str(tmp_path / "t.db"))
    pid = _row(conn)
    def raising(row, dry):
        raise RuntimeError("boom")
    seen = []
    dispatch.dispatch_once(conn, "2026-07-08T19:00:00Z", pipelines={"tiktok": raising},
                           notify=lambda row, res: seen.append(res))
    r = _status(conn, pid)
    assert r["status"] == "failed"
    assert seen and seen[0]["ok"] is False and "boom" in seen[0]["error"]


def test_dispatch_marks_failed_on_timeout(tmp_path):
    conn = store.connect(str(tmp_path / "t.db"))
    pid = _row(conn)
    def timing_out(row, dry):
        raise subprocess.TimeoutExpired(cmd="x", timeout=1)
    seen = []
    dispatch.dispatch_once(conn, "2026-07-08T19:00:00Z", pipelines={"tiktok": timing_out},
                           notify=lambda row, res: seen.append(res))
    r = _status(conn, pid)
    assert r["status"] == "failed"
    assert seen and seen[0]["ok"] is False
