import store
import calendar_view


def test_render_groups_posts_by_day(tmp_path):
    conn = store.connect(str(tmp_path / "c.db"))
    store.record_posted(conn, app="game-shorts", platform="tiktok", account="aigroove99",
                        url="https://tiktok.com/@aigroove99/video/1",
                        posted_ts="2026-07-08T19:00:00Z")
    store.schedule(conn, app="game-shorts", platform="x", account="x-main",
                   scheduled_ts="2026-07-15T10:00:00Z", media_path="/a.mp4")

    html = calendar_view.render(conn, "2026-07")

    assert "2026-07-08" in html
    assert "2026-07-15" in html
    assert "posted" in html
    assert "pending" in html
    assert "tiktok" in html
    assert "aigroove99" in html
    assert "x-main" in html
    assert 'href="https://tiktok.com/@aigroove99/video/1"' in html


def test_render_excludes_posts_outside_month(tmp_path):
    conn = store.connect(str(tmp_path / "c2.db"))
    store.record_posted(conn, app="game-shorts", platform="tiktok", account="aigroove99",
                        url="u", posted_ts="2026-06-30T23:00:00Z")
    store.schedule(conn, app="game-shorts", platform="x", account="x-main",
                   scheduled_ts="2026-08-01T00:00:00Z", media_path="/a.mp4")

    html = calendar_view.render(conn, "2026-07")

    assert "2026-06-30" not in html
    assert "2026-08-01" not in html


def test_render_empty_month(tmp_path):
    conn = store.connect(str(tmp_path / "c3.db"))
    html = calendar_view.render(conn, "2026-07")
    assert "2026-07" in html
