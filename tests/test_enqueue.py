import json

import store
import enqueue_gameshorts as eq


def _make_queue(tmp_path, n=3):
    q = tmp_path / "queue"
    q.mkdir()
    for i in range(n):
        stem = f"game{i}-2026070{i}-000000"
        (q / f"{stem}.mp4").write_bytes(b"x")
        (q / f"{stem}.json").write_text(json.dumps(
            {"game": f"game{i}", "mp4": f"{stem}.mp4", "caption": f"cap{i}"}))
    return str(q)


def test_enqueue_creates_daily_pending_rows(tmp_path):
    conn = store.connect(str(tmp_path / "t.db"))
    q = _make_queue(tmp_path, 3)
    ids = eq.enqueue(conn, q, start_ts="2026-07-08T19:00:00Z")
    assert len(ids) == 3
    rows = store.query(conn, status="pending", platform="tiktok")
    assert len(rows) == 3
    ts = sorted(r["scheduled_ts"] for r in rows)
    assert ts == ["2026-07-08T19:00:00Z", "2026-07-09T19:00:00Z", "2026-07-10T19:00:00Z"]
    assert rows[0]["account"] == "aigroove99"


def test_enqueue_is_idempotent(tmp_path):
    conn = store.connect(str(tmp_path / "t.db"))
    q = _make_queue(tmp_path, 3)
    eq.enqueue(conn, q, start_ts="2026-07-08T19:00:00Z")
    again = eq.enqueue(conn, q, start_ts="2026-07-20T19:00:00Z")
    assert again == []
    assert len(store.query(conn, status="pending")) == 3


def test_enqueue_skips_missing_mp4(tmp_path):
    conn = store.connect(str(tmp_path / "t.db"))
    q = tmp_path / "queue"; q.mkdir()
    (q / "a-20260708-000000.json").write_text(json.dumps(
        {"game": "a", "mp4": "a-20260708-000000.mp4", "caption": "c"}))
    ids = eq.enqueue(conn, str(q), start_ts="2026-07-08T19:00:00Z")
    assert ids == []
