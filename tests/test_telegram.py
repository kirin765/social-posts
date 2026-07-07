import telegram


def test_format_posted():
    row = {"app": "game-shorts", "platform": "tiktok", "account": "aigroove99"}
    msg = telegram.format_message(row, {"ok": True, "url": "https://t/x"})
    assert "✅" in msg and "aigroove99" in msg and "https://t/x" in msg


def test_format_failed():
    row = {"app": "game-shorts", "platform": "tiktok", "account": "aigroove99"}
    msg = telegram.format_message(row, {"ok": False, "error": "boom"})
    assert "⚠️" in msg and "boom" in msg
