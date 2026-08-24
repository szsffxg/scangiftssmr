import json
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

@dataclass
class Gift:
    id: str
    name: str
    number: int
    price: float
    collection_id: str = ""
    photo_url: str = ""
    attributes: List[Dict] = field(default_factory=list)
    platform: str = "portals"
    url: str = ""
    timestamp: Optional[datetime] = None
    raw: Dict = field(default_factory=dict)

    def __post_init__(self):
        self.timestamp = self.timestamp or datetime.now()

    @property
    def tg_id(self) -> int:
        return self.number

    def get_attribute(self, attr_type: str) -> Optional[str]:
        wanted = attr_type.lower()
        for attr in self.attributes:
            key = str(attr.get("type") or attr.get("name") or "").lower()
            if key == wanted:
                return attr.get("value")
        return None

@dataclass
class ProfitAnalysis:
    gift_id: str
    profit_percent: float
    profit_ton: float
    risk_score: float
    confidence: float
    strategy: str
    reasoning: str
    target_price: float
    target_market: str = ""
    market_floor: float = 0.0

class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.init_database()

    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_database(self):
        with self.get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS gifts (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    number INTEGER NOT NULL,
                    price REAL NOT NULL,
                    collection_id TEXT,
                    photo_url TEXT,
                    attributes TEXT,
                    platform TEXT,
                    url TEXT,
                    timestamp TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS processed_gifts (
                    id TEXT PRIMARY KEY,
                    timestamp TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS profit_analysis (
                    gift_id TEXT PRIMARY KEY,
                    profit_percent REAL,
                    profit_ton REAL,
                    risk_score REAL,
                    confidence REAL,
                    strategy TEXT,
                    reasoning TEXT,
                    target_price REAL,
                    target_market TEXT,
                    market_floor REAL,
                    timestamp TEXT
                )
            """)

    def is_nft_processed(self, nft_id: str) -> bool:
        with self.get_connection() as conn:
            return conn.execute("SELECT 1 FROM processed_gifts WHERE id=?", (nft_id,)).fetchone() is not None

    def mark_nft_as_processed(self, gift: Gift):
        self.save_gift(gift)
        with self.get_connection() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO processed_gifts(id,timestamp) VALUES(?,?)",
                (gift.id, datetime.now().isoformat()),
            )

    def save_gift(self, gift: Gift):
        with self.get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO gifts
                (id,name,number,price,collection_id,photo_url,attributes,platform,url,timestamp)
                VALUES(?,?,?,?,?,?,?,?,?,?)
            """, (
                gift.id, gift.name, gift.number, gift.price, gift.collection_id,
                gift.photo_url, json.dumps(gift.attributes, ensure_ascii=False),
                gift.platform, gift.url, gift.timestamp.isoformat()
            ))

    def save_analysis(self, a: ProfitAnalysis):
        with self.get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO profit_analysis
                (gift_id,profit_percent,profit_ton,risk_score,confidence,strategy,
                 reasoning,target_price,target_market,market_floor,timestamp)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)
            """, (
                a.gift_id, a.profit_percent, a.profit_ton, a.risk_score,
                a.confidence, a.strategy, a.reasoning, a.target_price,
                a.target_market, a.market_floor, datetime.now().isoformat()
            ))
