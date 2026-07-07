import store
import summary
import telegram


def test_build_counts(tmp_path):
    conn = store.connect(str(tmp_path / "s.db"))
    store.record_posted(conn, app="game-shorts", platform="tiktok", account="aigroove99",
                        url="u", posted_ts="2026-07-06T10:00:00Z")
    store.schedule(conn, app="game-shorts", platform="tiktok", account="aigroove99",
                   scheduled_ts="2026-07-08T10:00:00Z", media_path="/a.mp4")
    txt = summary.build(conn, "2026-07-07T09:00:00Z")
    assert "게시 1건" in txt and "예정 1건" in txt


def test_build_zero_counts(tmp_path):
    conn = store.connect(str(tmp_path / "s2.db"))
    txt = summary.build(conn, "2026-07-07T09:00:00Z")
    assert "게시 0건" in txt and "예정 0건" in txt


def test_build_counts_posted_after_scheduled_before_yesterday(tmp_path):
    conn = store.connect(str(tmp_path / "s4.db"))
    post_id = store.schedule(conn, app="game-shorts", platform="tiktok", account="aigroove99",
                              scheduled_ts="2026-07-01T10:00:00Z", media_path="/a.mp4")
    store.mark_posted(conn, post_id, url="u", posted_ts="2026-07-06T10:00:00Z")
    txt = summary.build(conn, "2026-07-07T09:00:00Z")
    assert "게시 1건" in txt


def test_send_calls_send_text_with_build_output(tmp_path, monkeypatch):
    conn = store.connect(str(tmp_path / "s3.db"))
    seen = {}

    def fake_send_text(text, *, creds_path="~/niche-finder/.env"):
        seen["text"] = text
        seen["creds_path"] = creds_path
        return True

    monkeypatch.setattr(telegram, "send_text", fake_send_text)
    now_ts = "2026-07-07T09:00:00Z"
    ok = summary.send(conn, now_ts)
    assert ok is True
    assert seen["text"] == summary.build(conn, now_ts)
