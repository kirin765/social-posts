import os
import urllib.parse
import urllib.request


def format_message(row, res):
    head = f'{row["app"]} → {row["platform"]}/{row["account"]}'
    if res.get("ok"):
        return f'✅ {head} 게시\n{res.get("url", "")}'
    return f'⚠️ {head} 게시 실패\n{res.get("error", "")}'


def _creds(creds_path):
    tok = cid = None
    with open(os.path.expanduser(creds_path), encoding="utf-8") as f:
        for line in f:
            if line.startswith("TELEGRAM_BOT_TOKEN="):
                tok = line.split("=", 1)[1].strip().strip('"')
            elif line.startswith("TELEGRAM_CHAT_ID="):
                cid = line.split("=", 1)[1].strip().strip('"')
    return tok, cid


def send_text(text, *, creds_path="~/niche-finder/.env"):
    try:
        tok, cid = _creds(creds_path)
        if not (tok and cid):
            return False
        data = urllib.parse.urlencode({"chat_id": cid, "text": text}).encode()
        urllib.request.urlopen(
            f"https://api.telegram.org/bot{tok}/sendMessage", data=data, timeout=10)
        return True
    except Exception:
        return False


def notify(row, res, *, creds_path="~/niche-finder/.env"):
    try:
        return send_text(format_message(row, res), creds_path=creds_path)
    except Exception:
        return False
