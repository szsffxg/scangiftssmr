import json
import logging
from typing import Any, Dict, Iterable, List, Optional
import httpx

import config
from database import Gift
from .base import MarketMonitor

logger = logging.getLogger(__name__)

class MRKTAuthError(RuntimeError):
    pass

class MRKTMonitor(MarketMonitor):
    platform = "mrkt"

    def __init__(self):
        self.base_url = config.MRKT_BASE_URL.rstrip("/")
        self.headers = {
            "Authorization": config.MRKT_AUTH_TOKEN,
            "Referer": config.MRKT_REFERER,
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "GiftsIntelligence/2.0",
        }
        self._diagnostic_logged = False

    async def _post(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            response = await client.post(f"{self.base_url}{path}", headers=self.headers, json=payload)
            if response.status_code in (401, 403):
                raise MRKTAuthError(
                    f"MRKT auth rejected ({response.status_code}). Refresh MRKT_AUTH_TOKEN."
                )
            response.raise_for_status()
            data = response.json()
            if config.MRKT_DIAGNOSTIC and not self._diagnostic_logged:
                self._log_schema(data)
                self._diagnostic_logged = True
            return data

    def _log_schema(self, data: Dict[str, Any]):
        rows = data.get("gifts") or []
        if rows:
            sample = rows[0]
            safe = {k: v for k, v in sample.items() if k.lower() not in {"token", "authorization", "auth"}}
            logger.info("MRKT diagnostic keys: %s", sorted(safe.keys()))
            logger.info("MRKT first gift sample (sanitized): %s", json.dumps(safe, ensure_ascii=False)[:3000])
        else:
            logger.info("MRKT diagnostic response keys: %s", sorted(data.keys()))

    @staticmethod
    def _first(d: Dict[str, Any], keys: Iterable[str], default=None):
        for key in keys:
            value = d.get(key)
            if value is not None and value != "":
                return value
        return default

    @staticmethod
    def _attribute_from_nested(item: Dict[str, Any], names: List[str]) -> Optional[str]:
        lower_names = {n.lower() for n in names}
        for container_key in ("attributes", "traits", "giftAttributes"):
            attrs = item.get(container_key) or []
            if isinstance(attrs, dict):
                for k, v in attrs.items():
                    if str(k).lower() in lower_names and v:
                        return str(v.get("name") if isinstance(v, dict) else v)
            elif isinstance(attrs, list):
                for attr in attrs:
                    if not isinstance(attr, dict):
                        continue
                    t = str(attr.get("type") or attr.get("trait_type") or attr.get("name") or "").lower()
                    if t in lower_names:
                        v = attr.get("value") or attr.get("title")
                        if v:
                            return str(v)
        return None

    @classmethod
    def _trait(cls, item: Dict[str, Any], direct_keys: List[str], nested_names: List[str]) -> Optional[str]:
        value = cls._first(item, direct_keys)
        if isinstance(value, dict):
            value = value.get("name") or value.get("title") or value.get("value")
        if value:
            return str(value)
        return cls._attribute_from_nested(item, nested_names)

    @classmethod
    def parse_gift(cls, item: Dict[str, Any]) -> Gift:
        raw_id = cls._first(item, ["id", "_id", "giftId", "gift_id", "listingId", "listing_id"], "")
        name = cls._first(item, ["collectionName", "collection_name", "giftName", "gift_name", "name"], "Unknown")
        if isinstance(name, dict):
            name = name.get("name") or name.get("title") or "Unknown"

        number = cls._first(item, [
            "number", "giftNumber", "gift_number", "mint", "mintNumber",
            "mint_number", "externalCollectionNumber", "external_collection_number"
        ], 0)

        price = cls._first(item, [
            "price", "salePrice", "sale_price", "tonPrice", "ton_price",
            "listingPrice", "listing_price"
        ], 0)
        if isinstance(price, dict):
            price = cls._first(price, ["amount", "value", "ton", "price"], 0)

        model = cls._trait(item, ["modelName", "model_name", "model"], ["model"])
        backdrop = cls._trait(
            item,
            ["backdropName", "backdrop_name", "backdrop", "backgroundName", "background"],
            ["backdrop", "background"],
        )
        symbol = cls._trait(item, ["symbolName", "symbol_name", "symbol"], ["symbol", "pattern"])

        attrs = []
        if model:
            attrs.append({"type": "model", "value": model})
        if backdrop:
            attrs.append({"type": "backdrop", "value": backdrop})
        if symbol:
            attrs.append({"type": "symbol", "value": symbol})

        url = cls._first(item, [
            "url", "link", "deepLink", "deep_link", "telegramUrl", "telegram_url",
            "marketUrl", "market_url"
        ], "https://t.me/mrkt/app")

        photo = cls._first(item, ["image", "imageUrl", "image_url", "photo", "photoUrl", "photo_url"], "")
        collection_id = cls._first(item, ["collectionId", "collection_id", "collectionSlug", "collection_slug"], "")

        return Gift(
            id=f"mrkt:{raw_id or f'{name}:{number}:{price}'}",
            name=str(name),
            number=int(number or 0),
            price=float(price or 0),
            collection_id=str(collection_id or ""),
            photo_url=str(photo or ""),
            attributes=attrs,
            platform="mrkt",
            url=str(url),
            raw=item,
        )

    @staticmethod
    def _payload(gift: Optional[Gift] = None, limit: int = 20) -> Dict[str, Any]:
        model = gift.get_attribute("model") if gift else None
        backdrop = gift.get_attribute("backdrop") if gift else None
        symbol = gift.get_attribute("symbol") if gift else None
        return {
            "collectionNames": [gift.name] if gift and gift.name != "Unknown" else [],
            "modelNames": [model] if model else [],
            "backdropNames": [backdrop] if backdrop else [],
            "symbolNames": [symbol] if symbol else [],
            "ordering": "Price" if gift else None,
            "lowToHigh": True if gift else False,
            "maxPrice": config.MAX_PRICE_TON,
            "minPrice": None,
            "mintable": None,
            "number": None,
            "count": min(limit, 20),
            "cursor": "",
            "query": None,
            "promotedFirst": False,
        }

    async def scan_new_gifts(self) -> List[Gift]:
        if not config.MRKT_ENABLED:
            return []
        payload = self._payload(limit=config.MRKT_SCAN_LIMIT)
        # ordering=None generally returns marketplace/native order, which is suitable
        # for discovering fresh listings. If the API changes, diagnostic logging exposes it.
        data = await self._post("/gifts/saling", payload)
        rows = data.get("gifts") or []
        gifts = []
        for row in rows:
            try:
                gift = self.parse_gift(row)
                if gift.number and 0 < gift.price <= config.MAX_PRICE_TON:
                    gifts.append(gift)
            except Exception as exc:
                logger.warning("MRKT gift parse failed: %s; keys=%s", exc, sorted(row.keys()))
        logger.info("MRKT: fetched %s listings", len(gifts))
        return gifts

    async def get_similar_gifts(self, gift: Gift, limit: int = 20) -> List[Gift]:
        data = await self._post("/gifts/saling", self._payload(gift=gift, limit=limit))
        gifts = []
        for row in data.get("gifts") or []:
            try:
                gifts.append(self.parse_gift(row))
            except Exception as exc:
                logger.debug("MRKT similar parse failed: %s", exc)
        return gifts
