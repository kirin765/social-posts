import subprocess, sys, os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(args, db):
    env = {**os.environ, "SOCIAL_POSTS_DB": db}
    return subprocess.run(
        [sys.executable, os.path.join(HERE, "posts.py"), *args],
        capture_output=True, text=True, env=env,
    )


def test_cli_schedule_then_upcoming(tmp_path):
    db = str(tmp_path / "c.db")
    r = run(["schedule", "--app", "퀵투두", "--platform", "youtube",
             "--account", "util-brand", "--at", "2026-07-10T09:00:00Z",
             "--caption", "hi"], db)
    assert r.returncode == 0, r.stderr
    r2 = run(["upcoming"], db)
    assert "퀵투두" in r2.stdout and "youtube" in r2.stdout
