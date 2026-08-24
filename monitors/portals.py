import logging
from typing import Any, Dict, List
import httpx

import config
from database import Gift
from .base import MarketMonitor

logger = logging.getLogger(__name__)

class PortalsMonitor(MarketMonitor):
    platform = "portals"

    def __init__(self):
        self.base_url = config.PORTALS_BASE_URL.rstrip("/")
        self.headers = {
            "Authorization": config.PORTALS_AUTH_TOKEN,
            "Accept": "application/json",
            "User-Agent": "GiftsIntelligence/2.0",
        }

    async def _get(self, path: str, params: Dict[str, Any]):
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            response = await client.get(f"{self.base_url}{path}", params=params, headers=self.headers)
            response.raise_for_status()
            return response.json()

    @staticmethod
    def _attrs(item: Dict[str, Any]) -> List[Dict[str, Any]]:
        attrs = item.get("attributes") or item.get("traits") or []
        out = []
        for attr in attrs:
            t = attr.get("type") or attr.get("trait_type") or attr.get("name")
            v = attr.get("value")
            if t and v is not None:
                t = str(t).lower()
                if t in {"background", "backgrounds"}:
                    t = "backdrop"
                out.append({"type": t, "value": str(v)})
        return out

    @classmethod
    def _gift(cls, item: Dict[str, Any]) -> Gift:
        gift_id = str(item.get("id") or item.get("_id") or item.get("nft_id") or "")
        name = str(item.get("name") or item.get("collection_name") or item.get("gift_name") or "Unknown")
        number = item.get("external_collection_number") or item.get("number") or item.get("mint_number") or 0
        price = item.get("price") or item.get("floor_price") or 0
        collection_id = str(item.get("collection_id") or item.get("collectionId") or "")
        photo = str(item.get("photo_url") or item.get("image") or item.get("preview") or "")
        url = f"https://t.me/portals/market?startapp=gift_{gift_id}_gkal9v" if gift_id else "https://t.me/portals/market"
        return Gift(
            id=f"portals:{gift_id}",
            name=name,
            number=int(number or 0),
            price=float(price or 0),
            collection_id=collection_id,
            photo_url=photo,
            attributes=cls._attrs(item),
            platform="portals",
            url=url,
            raw=item,
        )

    async def scan_new_gifts(self) -> List[Gift]:
        if not config.PORTALS_ENABLED:
            return []
        data = await self._get("/api/nfts/search", {
            "offset": 0,
            "limit": config.SCAN_LIMIT,
            "sort_by": "listed_at desc",
            "status": "listed",
            "exclude_bundled": "true",
        })
        rows = data.get("nfts") or data.get("gifts") or data.get("items") or data.get("results") or []
        gifts = []
        for row in rows:
            try:
                gift = self._gift(row)
                if 0 < gift.price <= config.MAX_PRICE_TON and gift.number:
                    gifts.append(gift)
            except Exception as exc:
                logger.debug("Portals parse error: %s", exc)
        logger.info("Portals: fetched %s listings", len(gifts))
        return gifts

    async def get_similar_gifts(self, gift: Gift, limit: int = 30) -> List[Gift]:
        params = {
            "offset": 0,
            "limit": min(limit, 100),
            "sort_by": "price asc",
            "status": "listed",
            "exclude_bundled": "true",
        }
        if gift.collection_id:
            params["collection_ids"] = gift.collection_id
        model = gift.get_attribute("model")
        backdrop = gift.get_attribute("backdrop")
        if model:
            params["filter_by_models"] = model
        if backdrop:
            params["filter_by_backdrops"] = backdrop
        data = await self._get("/api/nfts/search", params)
        rows = data.get("nfts") or data.get("gifts") or data.get("items") or data.get("results") or []
        return [self._gift(r) for r in rows]
