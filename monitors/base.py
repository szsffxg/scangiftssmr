from abc import ABC, abstractmethod
from typing import List
from database import Gift

class MarketMonitor(ABC):
    platform: str

    @abstractmethod
    async def scan_new_gifts(self) -> List[Gift]:
        raise NotImplementedError

    @abstractmethod
    async def get_similar_gifts(self, gift: Gift, limit: int = 30) -> List[Gift]:
        raise NotImplementedError

    async def healthcheck(self) -> bool:
        try:
            await self.scan_new_gifts()
            return True
        except Exception:
            return False
