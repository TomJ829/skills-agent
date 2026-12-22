"""Send a message (Telegram HTML) to a Telegram chat via a bot.

Config is read from environment variables first, then from a `.env` file
in the skill folder:
    TELEGRAM_BOT_TOKEN=123456:ABC...
    TELEGRAM_CHAT_ID=123456789

Usage:
    python send_telegram.py --check
    python send_telegram.py --file report.html
    python send_telegram.py --text "hello"
    python send_telegram.py --file report.txt --plain
    python send_telegram.py --file msg.html --document report.pdf
"""
import argparse
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

MAX_LEN = 4000  # Telegram limit is 4096; keep a margin
SKILL_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = SKILL_DIR / ".env"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def load_config():
    cfg = {}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            cfg[k.strip()] = v.strip().strip('"').strip("'")
    token = os.environ.get("TELEGRAM_BOT_TOKEN") or cfg.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID") or cfg.get("TELEGRAM_CHAT_ID")
    if token and not re.fullmatch(r"\d+:[A-Za-z0-9_-]+", token):
        # Stop here without printing the value: urllib would echo it in its error.
        print("BAD TOKEN: malformed (keep only the token on its line: no spaces or comments)")
        sys.exit(1)
    return token, chat_id


def api(token, method, params):
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = urllib.parse.urlencode(params).encode("utf-8")
    try:
        with urllib.request.urlopen(url, data=data, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode("utf-8"))
        except Exception:
            return {"ok": False, "description": f"HTTP {e.code}"}
    except OSError as e:  # URLError, or a timeout while reading the reply
        return {"ok": False, "description": f"network error: {getattr(e, 'reason', e)}"}


def send_document(token, chat_id, path, caption=""):
    """Upload a file (e.g. the PDF report) with multipart/form-data."""
    path = Path(path)
    boundary = "----itnews" + os.urandom(8).hex()
    parts = []
    for name, value in (("chat_id", str(chat_id)), ("caption", caption[:1024])):
        if value:
            parts.append(
                f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode("utf-8")
            )
    parts.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="document"; filename="{path.name}"\r\n'
        f"Content-Type: application/octet-stream\r\n\r\n".encode("utf-8")
    )
    body = b"".join(parts) + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode("utf-8")
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendDocument", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            res = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            res = json.loads(e.read().decode("utf-8"))
        except Exception:
            res = {"ok": False, "description": f"HTTP {e.code}"}
    except OSError as e:  # URLError, or a timeout while reading the reply
        res = {"ok": False, "description": f"network error: {getattr(e, 'reason', e)}"}
    if res.get("ok"):
        print(f"sent document {path.name} ({path.stat().st_size // 1024} KB)")
        return True
    print(f"FAILED document: {res.get('description')}")
    return False


def split_message(text, limit=MAX_LEN):
    """Split on blank lines, then single lines, so tags/items stay intact."""
    if len(text) <= limit:
        return [text]
    chunks, cur = [], ""
    for block in re.split(r"(\n\s*\n)", text):
        if len(cur) + len(block) <= limit:
            cur += block
            continue
        if cur.strip():
            chunks.append(cur.strip())
        cur = ""
        while len(block) > limit:  # a single huge block: split by lines
            cut = block.rfind("\n", 0, limit)
            cut = cut if cut > 0 else limit
            chunks.append(block[:cut].strip())
            block = block[cut:]
        cur = block
    if cur.strip():
        chunks.append(cur.strip())
    return chunks


def html_to_plain(text):
    text = re.sub(r'<a\s+href="([^"]*)"[^>]*>(.*?)</a>', r"\2 (\1)", text, flags=re.S)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text)


def send(token, chat_id, text, plain=False):
    parts = split_message(text)
    for i, part in enumerate(parts, 1):
        params = {"chat_id": chat_id, "text": part, "disable_web_page_preview": "true"}
        if not plain:
            params["parse_mode"] = "HTML"
        res = api(token, "sendMessage", params)
        if not res.get("ok") and not plain and "parse" in res.get("description", "").lower():
            print(f"[part {i}] HTML parse error ({res.get('description')}); resending as plain text")
            params.pop("parse_mode")
            params["text"] = html_to_plain(part)
            res = api(token, "sendMessage", params)
        if not res.get("ok"):
            print(f"FAILED [part {i}/{len(parts)}]: {res.get('description')}")
            return False
        print(f"sent part {i}/{len(parts)} ({len(part)} chars)")
    return True


def fail_check(label, res, hint=""):
    desc = res.get("description") or ""
    if desc.startswith("network error"):
        print(f"NETWORK ERROR: {desc.removeprefix('network error: ')}")
    else:
        print(f"{label}: {desc}{hint}")
    sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--check", action="store_true", help="verify token and chat_id")
    g.add_argument("--file", help="path to message file (UTF-8)")
    g.add_argument("--text", help="message text")
    ap.add_argument("--document", help="file to attach after the message (e.g. PDF report)")
    ap.add_argument("--caption", default="", help="caption for --document")
    ap.add_argument("--plain", action="store_true", help="send without HTML parsing")
    args = ap.parse_args()
    if not (args.check or args.file or args.text or args.document):
        ap.error("give --check, --file, --text or --document")
    if args.document and not Path(args.document).exists():
        print(f"Document not found: {args.document}")
        sys.exit(1)

    token, chat_id = load_config()
    if not token or not chat_id:
        missing = [n for n, v in (("TELEGRAM_BOT_TOKEN", token), ("TELEGRAM_CHAT_ID", chat_id)) if not v]
        print(f"NOT CONFIGURED: missing {', '.join(missing)}")
        print(f"Set them as environment variables or in {ENV_FILE}")
        print("See references/telegram-setup.md")
        sys.exit(2)

    if args.check:
        me = api(token, "getMe", {})
        if not me.get("ok"):
            fail_check("BAD TOKEN", me)
        chat = api(token, "getChat", {"chat_id": chat_id})
        if not chat.get("ok"):
            fail_check("BAD CHAT_ID", chat, " (did you send /start to the bot?)")
        print(f"OK: bot @{me['result'].get('username')} -> chat {chat_id}")
        return

    ok = True
    if args.file or args.text:
        text = Path(args.file).read_text(encoding="utf-8-sig") if args.file else args.text
        if not text.strip():
            print("Empty message; nothing sent")
            sys.exit(1)
        ok = send(token, chat_id, text, plain=args.plain)
    if ok and args.document:
        ok = send_document(token, chat_id, args.document, args.caption)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
