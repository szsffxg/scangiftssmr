import asyncio
import logging
import sys
from typing import Dict, List

import config
from analyzers.profit_analyzer import ProfitAnalyzer
from database import Database, Gift
from monitors.mrkt import MRKTAuthError, MRKTMonitor
from monitors.portals import PortalsMonitor
from notifications.telegram_bot import TelegramNotifier

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL, logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("gifts-intelligence")

class NFTGiftBot:
    def __init__(self):
        self.db = Database(config.DATABASE_PATH)
        self.markets: Dict[str, object] = {}
        if config.PORTALS_ENABLED:
            self.markets["portals"] = PortalsMonitor()
        if config.MRKT_ENABLED:
            self.markets["mrkt"] = MRKTMonitor()
        self.analyzer = ProfitAnalyzer(self.markets)
        self.notifier = TelegramNotifier()
        self.sem = asyncio.Semaphore(config.MAX_PARALLEL_ANALYSES)

    def _dedupe(self, gifts: List[Gift]) -> List[Gift]:
        unique = []
        for gift in gifts:
            if not self.db.is_nft_processed(gift.id):
                self.db.mark_nft_as_processed(gift)
                unique.append(gift)
        return unique

    async def _scan_market(self, name: str, market) -> List[Gift]:
        try:
            return await market.scan_new_gifts()
        except MRKTAuthError as exc:
            logger.error("%s", exc)
            return []
        except Exception as exc:
            logger.exception("%s scan failed: %s", name, exc)
            return []

    async def _analyze(self, gift: Gift):
        async with self.sem:
            try:
                analysis = await self.analyzer.analyze_profit_opportunity(gift)
                if not analysis:
                    return
                self.db.save_analysis(analysis)
                ok = await self.notifier.send_opportunity_alert(gift, analysis)
                if ok:
                    logger.info(
                        "SIGNAL %s %s #%s %.2f TON -> %.2f TON (%.1f%%)",
                        gift.platform, gift.name, gift.number, gift.price,
                        analysis.target_price, analysis.profit_percent,
                    )
            except Exception as exc:
                logger.exception("Analysis failed for %s: %s", gift.id, exc)

    async def cycle(self):
        tasks = [self._scan_market(name, market) for name, market in self.markets.items()]
        batches = await asyncio.gather(*tasks)
        gifts = self._dedupe([g for batch in batches for g in batch])
        if not gifts:
            logger.info("No new listings")
            return
        logger.info("Analyzing %s new listings from %s", len(gifts), ", ".join(self.markets))
        await asyncio.gather(*(self._analyze(g) for g in gifts))

    async def run(self):
        errors = config.validate()
        if errors:
            raise RuntimeError("Configuration errors: " + "; ".join(errors))
        logger.info("Starting markets: %s", ", ".join(self.markets))
        try:
            while True:
                await self.cycle()
                await asyncio.sleep(config.SCAN_INTERVAL_SECONDS)
        finally:
            await self.notifier.close()

if __name__ == "__main__":
    asyncio.run(NFTGiftBot().run())
