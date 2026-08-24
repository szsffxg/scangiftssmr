"""
One-shot MRKT diagnostic.
Run locally/Railway shell:
    python mrkt_probe.py

It never prints MRKT_AUTH_TOKEN. It prints only response/gift keys and a
sanitized first object so we can adapt to API schema changes.
"""
import asyncio
import json
import logging
import config
from monitors.mrkt import MRKTMonitor

logging.basicConfig(level=logging.INFO)

async def main():
    if not config.MRKT_AUTH_TOKEN:
        raise SystemExit("Set MRKT_AUTH_TOKEN first")
    m = MRKTMonitor()
    gifts = await m.scan_new_gifts()
    print(f"Parsed gifts: {len(gifts)}")
    if gifts:
        g = gifts[0]
        print(json.dumps({
            "id": g.id, "name": g.name, "number": g.number, "price": g.price,
            "platform": g.platform, "url": g.url, "attributes": g.attributes,
        }, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    asyncio.run(main())
