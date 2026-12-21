import argparse, asyncio, csv, json, os
from datetime import datetime, timezone
from pathlib import Path

try:
    from telethon import TelegramClient
    from telethon.tl.types import PeerChannel
except ImportError:
    raise SystemExit("pip install telethon")

async def collect(client, channel, start, end, out_path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with out_path.open("w", encoding="utf-8") as f:
        async for msg in client.iter_messages(channel, offset_date=end, reverse=False):
            if msg.date < start:
                break
            if msg.date > end:
                continue
            rec = {
                "id": msg.id,
                "channel": channel,
                "ts": msg.date.isoformat(),
                "text": (msg.message or "") + " " + (msg.raw_text or ""),
                "forwarded_from": getattr(msg.forward, "chat_id", None) if msg.forward else None,
                "reply_to": msg.reply_to_msg_id,
            }
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            count += 1
    return count

async def main_async(args):
    api_id = int(os.environ["TELEGRAM_API_ID"])
    api_hash = os.environ["TELEGRAM_API_HASH"]
    session = os.environ.get("TELEGRAM_SESSION_NAME", "petlya_session")

    channels = []
    with open(args.registry, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            channels.append(row["channel_username"])

    start = datetime.fromisoformat(args.date_from).replace(tzinfo=timezone.utc)
    end = datetime.fromisoformat(args.date_to).replace(tzinfo=timezone.utc)
    out = Path(args.out)

    async with TelegramClient(session, api_id, api_hash) as client:
        for ch in channels:
            try:
                n = await collect(client, ch, start, end, out / f"{ch}.json")
                print(f"{ch}: {n}")
            except Exception as e:
                print(f"{ch}: FAILED {e}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", required=True)
    ap.add_argument("--date-from", required=True)
    ap.add_argument("--date-to", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    asyncio.run(main_async(args))

if __name__ == "__main__":
    main()
