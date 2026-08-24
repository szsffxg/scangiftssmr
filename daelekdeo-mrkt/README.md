# Gifts Intelligence — Portals + MRKT

Multi-market Telegram Gifts signal bot. This build keeps the same high-level
architecture as the Portals project (`monitors / analyzers / notifications`)
and adds MRKT as a second independent source.

## What is included

- Portals listings via `portal-market.com/api/nfts/search`
- MRKT listings via `api.tgmrkt.io/api/v1/gifts/saling`
- MRKT flexible JSON parser (several common field layouts)
- `MRKT_DIAGNOSTIC=true`: logs sanitized first gift schema once after startup
- Cross-market comparable search
- Signals with native `t.me/nft/<GiftName>-<number>` card
- Platform-specific buy button
- SQLite deduplication
- Railway Docker setup
- No secrets in repository

## Railway variables

Required:
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`
- `PORTALS_AUTH_TOKEN`

To enable MRKT:
- `MRKT_ENABLED=true`
- `MRKT_AUTH_TOKEN=<token from MRKT Mini App auth>`

The MRKT token is not committed to GitHub. The unofficial API documentation
indicates it is obtained from `POST /api/v1/auth` using Telegram Mini App
`init_data` and its lifetime is not documented.

## First MRKT test

1. Deploy with `MRKT_ENABLED=true` and `MRKT_DIAGNOSTIC=true`.
2. Watch logs for:
   - `MRKT diagnostic keys: ...`
   - `MRKT first gift sample (sanitized): ...`
3. If the MRKT schema differs, the bot logs the real field names without the token.
4. You can also run `python mrkt_probe.py`.

## Important

MRKT's public stable deep-link format for a specific listing was not confirmed.
The parser uses a listing URL/deep-link if MRKT returns one. Otherwise the buy
button opens `https://t.me/mrkt/app`. The gift title and "Посмотреть подарок"
button always open Telegram's collectible card.

Portals and MRKT failures are isolated: an expired MRKT token does not stop
Portals scans.
