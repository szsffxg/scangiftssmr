import os

def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}

def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default

def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

PORTALS_ENABLED = _bool("PORTALS_ENABLED", True)
PORTALS_AUTH_TOKEN = os.getenv("PORTALS_AUTH_TOKEN", "")
PORTALS_BASE_URL = os.getenv("PORTALS_BASE_URL", "https://portal-market.com")

MRKT_ENABLED = _bool("MRKT_ENABLED", False)
MRKT_AUTH_TOKEN = os.getenv("MRKT_AUTH_TOKEN", "")
MRKT_BASE_URL = os.getenv("MRKT_BASE_URL", "https://api.tgmrkt.io/api/v1")
MRKT_REFERER = os.getenv("MRKT_REFERER", "https://cdn.tgmrkt.io/")
MRKT_DIAGNOSTIC = _bool("MRKT_DIAGNOSTIC", True)

MIN_PROFIT_PERCENT = _float("MIN_PROFIT_PERCENT", 30.0)
MAX_PRICE_TON = _float("MAX_PRICE_TON", 100.0)
MARKET_FEE_PERCENT = _float("MARKET_FEE_PERCENT", 5.0)
TARGET_UNDERCUT_PERCENT = _float("TARGET_UNDERCUT_PERCENT", 2.0)

SCAN_INTERVAL_SECONDS = _int("SCAN_INTERVAL_SECONDS", 10)
SCAN_LIMIT = min(_int("SCAN_LIMIT", 100), 100)
MRKT_SCAN_LIMIT = min(_int("MRKT_SCAN_LIMIT", 20), 20)
SIMILAR_NFT_TARGET = _int("SIMILAR_NFT_TARGET", 30)
MAX_PARALLEL_ANALYSES = _int("MAX_PARALLEL_ANALYSES", 3)

DATABASE_PATH = os.getenv("DATABASE_PATH", "nft_bot.db")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

def validate():
    errors = []
    if not TELEGRAM_BOT_TOKEN:
        errors.append("TELEGRAM_BOT_TOKEN is empty")
    if not TELEGRAM_CHAT_ID:
        errors.append("TELEGRAM_CHAT_ID is empty")
    if PORTALS_ENABLED and not PORTALS_AUTH_TOKEN:
        errors.append("PORTALS_ENABLED=true but PORTALS_AUTH_TOKEN is empty")
    if MRKT_ENABLED and not MRKT_AUTH_TOKEN:
        errors.append("MRKT_ENABLED=true but MRKT_AUTH_TOKEN is empty")
    return errors
