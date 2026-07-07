import os
import sqlite3

SCHEMA_COLUMNS = [
    "id", "app", "category", "platform", "account", "media_path",
    "caption", "hook_variant", "scheduled_ts", "posted_ts", "url",
    "status", "pipeline", "error",
]

_DDL = """
CREATE TABLE IF NOT EXISTS posts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    app          TEXT NOT NULL,
    category     TEXT,
    platform     TEXT NOT NULL,
    account      TEXT NOT NULL,
    media_path   TEXT,
    caption      TEXT,
    hook_variant TEXT,
    scheduled_ts TEXT,
    posted_ts    TEXT,
    url          TEXT,
    status       TEXT NOT NULL DEFAULT 'pending',
    pipeline     TEXT,
    error        TEXT
);
"""


def _default_path():
    return os.environ.get(
        "SOCIAL_POSTS_DB",
        os.path.expanduser("~/.social-posts/posts.db"),
    )


def connect(path=None):
    path = path or _default_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute(_DDL)
    conn.commit()
    return conn


def schedule(conn, *, app, platform, account, scheduled_ts,
             category=None, media_path=None, caption=None,
             hook_variant=None, pipeline=None):
    cur = conn.execute(
        """INSERT INTO posts
           (app, category, platform, account, media_path, caption,
            hook_variant, scheduled_ts, status, pipeline)
           VALUES (?,?,?,?,?,?,?,?, 'pending', ?)""",
        (app, category, platform, account, media_path, caption,
         hook_variant, scheduled_ts, pipeline),
    )
    conn.commit()
    return cur.lastrowid


def mark_posted(conn, post_id, *, url, posted_ts):
    conn.execute(
        "UPDATE posts SET status='posted', url=?, posted_ts=? WHERE id=?",
        (url, posted_ts, post_id),
    )
    conn.commit()


def mark_failed(conn, post_id, *, error, at_ts):
    conn.execute(
        "UPDATE posts SET status='failed', error=?, posted_ts=? WHERE id=?",
        (error, at_ts, post_id),
    )
    conn.commit()


def mark_skipped(conn, post_id, *, reason, at_ts):
    conn.execute(
        "UPDATE posts SET status='skipped', error=?, posted_ts=? WHERE id=?",
        (reason, at_ts, post_id),
    )
    conn.commit()


def due(conn, now_ts):
    return conn.execute(
        """SELECT * FROM posts
           WHERE status='pending' AND scheduled_ts<=?
           ORDER BY scheduled_ts ASC""",
        (now_ts,),
    ).fetchall()


def record_posted(conn, *, app, platform, account, url, posted_ts,
                  category=None, media_path=None, caption=None,
                  hook_variant=None, pipeline=None):
    cur = conn.execute(
        """INSERT INTO posts
           (app, category, platform, account, media_path, caption,
            hook_variant, posted_ts, url, status, pipeline)
           VALUES (?,?,?,?,?,?,?,?,?, 'posted', ?)""",
        (app, category, platform, account, media_path, caption,
         hook_variant, posted_ts, url, pipeline),
    )
    conn.commit()
    return cur.lastrowid


def query(conn, *, status=None, app=None, platform=None, account=None,
          since_ts=None, limit=None):
    where, params = [], []
    if status:
        where.append("status=?"); params.append(status)
    if app:
        where.append("app=?"); params.append(app)
    if platform:
        where.append("platform=?"); params.append(platform)
    if account:
        where.append("account=?"); params.append(account)
    if since_ts:
        where.append("COALESCE(scheduled_ts, posted_ts) >= ?"); params.append(since_ts)
    order = ("scheduled_ts ASC" if status == "pending"
             else "COALESCE(posted_ts, scheduled_ts) DESC")
    sql = "SELECT * FROM posts"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += f" ORDER BY {order}"
    if limit:
        sql += " LIMIT ?"; params.append(limit)
    return conn.execute(sql, params).fetchall()
