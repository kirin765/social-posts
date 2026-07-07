#!/usr/bin/env python3
import argparse
import datetime as _dt
import store


def _now():
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _fmt(rows):
    if not rows:
        return "(none)"
    out = []
    for r in rows:
        when = r["scheduled_ts"] or r["posted_ts"] or "-"
        out.append(f'{when}  {r["status"]:<7} {r["platform"]:<8} '
                   f'{r["account"]:<16} {r["app"]:<14} {r["url"] or ""}')
    return "\n".join(out)


def main(argv=None):
    p = argparse.ArgumentParser(prog="posts.py")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("schedule")
    for f in ("app", "platform", "account", "at"):
        s.add_argument(f"--{f}", required=True)
    for f in ("category", "media", "caption", "hook", "pipeline"):
        s.add_argument(f"--{f}")

    for name in ("upcoming", "history"):
        q = sub.add_parser(name)
        for f in ("app", "platform", "account", "since"):
            q.add_argument(f"--{f}")
        q.add_argument("--last", type=int)

    a = p.parse_args(argv)
    conn = store.connect()
    if a.cmd == "schedule":
        pid = store.schedule(conn, app=a.app, platform=a.platform,
                             account=a.account, scheduled_ts=a.at,
                             category=a.category, media_path=a.media,
                             caption=a.caption, hook_variant=a.hook,
                             pipeline=a.pipeline)
        print(f"scheduled #{pid} {a.app} → {a.platform}/{a.account} @ {a.at}")
    else:
        status = "pending" if a.cmd == "upcoming" else "posted"
        rows = store.query(conn, status=status, app=a.app, platform=a.platform,
                           account=a.account, since_ts=a.since, limit=a.last)
        print(_fmt(rows))


if __name__ == "__main__":
    main()
