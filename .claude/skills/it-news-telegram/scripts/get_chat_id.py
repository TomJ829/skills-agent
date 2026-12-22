"""Find your Telegram chat_id.

1. Send any message (e.g. /start) to your bot in Telegram.
2. Put TELEGRAM_BOT_TOKEN in the skill's .env file (or the environment).
   Keep it off the command line, where it would end up in shell history.
3. Run: python get_chat_id.py [--save] [--chat-id ID]
   --save writes the token and chat_id to the skill's .env file. If several
   chats are found, nothing is saved until one is picked with --chat-id.
"""
import argparse
import sys

from send_telegram import ENV_FILE, api, load_config

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", action="store_true", help="write token and chat_id to .env")
    ap.add_argument("--chat-id", type=int, help="which chat to save when several are found")
    args, extra = ap.parse_known_args()
    if extra:  # may be a token, so do not echo it
        ap.error("unexpected argument. Put the token in .env, not on the command line")
    token = load_config()[0]
    if not token:
        print(f"No token. Put TELEGRAM_BOT_TOKEN=... in {ENV_FILE}, then run this again.")
        sys.exit(2)

    res = api(token, "getUpdates", {})
    if not res.get("ok"):
        print(f"Error: {res.get('description')}")
        sys.exit(1)

    chats = {}
    for upd in res.get("result", []):
        msg = upd.get("message") or upd.get("channel_post") or {}
        chat = msg.get("chat")
        if chat:
            name = chat.get("username") or chat.get("title") or chat.get("first_name", "")
            chats[chat["id"]] = (chat.get("type"), name)

    if not chats:
        print("No messages found. Send /start to your bot in Telegram, then run this again.")
        sys.exit(1)

    for cid, (ctype, name) in chats.items():
        print(f"chat_id={cid}  type={ctype}  name={name}")

    if args.save:
        if args.chat_id is not None and args.chat_id not in chats:
            print(f"chat_id {args.chat_id} is not in the list above; not saved.")
            sys.exit(1)
        if args.chat_id is None and len(chats) > 1:
            print("Multiple chats found; not saved. Run again with --save --chat-id <ID>.")
            sys.exit(1)
        cid = args.chat_id if args.chat_id is not None else next(iter(chats))
        ENV_FILE.write_text(
            f"TELEGRAM_BOT_TOKEN={token}\nTELEGRAM_CHAT_ID={cid}\n", encoding="utf-8"
        )
        print(f"Saved to {ENV_FILE}")


if __name__ == "__main__":
    main()
