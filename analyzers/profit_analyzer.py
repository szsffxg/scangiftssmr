import logging
from statistics import median
from typing import Dict, Iterable, List, Optional, Tuple

import config
from database import Gift, ProfitAnalysis

logger = logging.getLogger(__name__)

PREMIUM_BACKDROPS = {
    "midnight blue", "black", "onyx black", "electric indigo", "neon blue",
    "purple", "gold", "golden", "rainbow", "sapphire", "emerald"
}

class ProfitAnalyzer:
    def __init__(self, markets: Dict[str, object]):
        self.markets = markets

    @staticmethod
    def is_premium_backdrop(backdrop: Optional[str]) -> bool:
        return bool(backdrop and backdrop.strip().lower() in PREMIUM_BACKDROPS)

    async def _collect_comparables(self, gift: Gift) -> List[Gift]:
        result: List[Gift] = []
        for name, market in self.markets.items():
            try:
                rows = await market.get_similar_gifts(gift, config.SIMILAR_NFT_TARGET)
                result.extend(r for r in rows if r.price > 0 and r.id != gift.id)
            except Exception as exc:
                logger.warning("%s comparable search failed: %s", name, exc)
        return result

    @staticmethod
    def _floor_by_market(gifts: Iterable[Gift]) -> Dict[str, float]:
        floors: Dict[str, float] = {}
        for g in gifts:
            old = floors.get(g.platform)
            if old is None or g.price < old:
                floors[g.platform] = g.price
        return floors

    async def analyze_profit_opportunity(self, gift: Gift, portals_monitor=None) -> Optional[ProfitAnalysis]:
        if gift.price <= 0 or gift.price > config.MAX_PRICE_TON:
            return None

        comparable = await self._collect_comparables(gift)
        if len(comparable) < 2:
            return None

        prices = sorted(g.price for g in comparable if g.price > 0)
        floors = self._floor_by_market(comparable)

        # Avoid one absurdly expensive listing setting the target.
        sample = prices[: min(7, len(prices))]
        fair = median(sample)
        best_market, best_floor = max(floors.items(), key=lambda kv: kv[1])

        # Use the more conservative of robust median and highest real market floor.
        benchmark = min(fair, best_floor)
        target_price = benchmark * (1 - config.TARGET_UNDERCUT_PERCENT / 100)

        sell_after_fee = target_price * (1 - config.MARKET_FEE_PERCENT / 100)
        profit_ton = sell_after_fee - gift.price
        profit_percent = (profit_ton / gift.price) * 100

        if profit_percent < config.MIN_PROFIT_PERCENT:
            return None

        model = gift.get_attribute("model") or "?"
        backdrop = gift.get_attribute("backdrop") or "?"
        strategy = (
            f"{gift.platform.upper()} → {best_market.upper()}"
            if best_market != gift.platform
            else f"{gift.platform.upper()} floor"
        )
        if self.is_premium_backdrop(backdrop):
            strategy += " • Premium"

        confidence = min(95.0, 65.0 + len(sample) * 4)
        risk = max(10.0, 100.0 - confidence)

        return ProfitAnalysis(
            gift_id=gift.id,
            profit_percent=profit_percent,
            profit_ton=profit_ton,
            risk_score=risk,
            confidence=confidence,
            strategy=strategy,
            reasoning=(
                f"{gift.name} / {model} / {backdrop}; buy {gift.price:.2f}; "
                f"benchmark {benchmark:.2f}; {len(comparable)} comparables"
            ),
            target_price=target_price,
            target_market=best_market,
            market_floor=best_floor,
        )
