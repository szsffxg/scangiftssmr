import html
import logging
from typing import Optional

from aiogram import Bot
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

import config
from database import Gift, ProfitAnalysis

logger = logging.getLogger(__name__)

class TelegramNotifier:
    def __init__(self):
        self.bot = Bot(token=config.TELEGRAM_BOT_TOKEN)
        self.chat_id = config.TELEGRAM_CHAT_ID

    @staticmethod
    def telegram_gift_url(gift: Gift) -> str:
        slug = "".join(ch for ch in gift.name if ch.isalnum())
        return f"https://t.me/nft/{slug}-{gift.number}"

    def _format_opportunity_message(self, gift: Gift, analysis: ProfitAnalysis) -> str:
        model = html.escape(gift.get_attribute("model") or "Unknown")
        backdrop = html.escape(gift.get_attribute("backdrop") or "Unknown")
        symbol = html.escape(gift.get_attribute("symbol") or "Unknown")
        name = html.escape(gift.name)
        tg_url = self.telegram_gift_url(gift)
        source = "Portals" if gift.platform == "portals" else "MRKT"
        return f"""🎁 <b><a href="{tg_url}">{name} #{gift.number}</a></b>

✨ <b>Model:</b> {model}
🎨 <b>Backdrop:</b> {backdrop}
🔹 <b>Symbol:</b> {symbol}

🛒 <b>Buy on {source}:</b> {gift.price:.2f} TON
🎯 <b>Target:</b> {analysis.target_price:.2f} TON

💎 <b>Profit:</b> +{analysis.profit_ton:.2f} TON
📈 <b>ROI:</b> +{analysis.profit_percent:.1f}%

⚡ <b>{html.escape(analysis.strategy)}</b>"""

    def _create_opportunity_keyboard(self, gift: Gift) -> InlineKeyboardMarkup:
        buy_text = "⚡ Купить на Portals" if gift.platform == "portals" else "⚡ Купить на MRKT"
        buy_url = gift.url or ("https://t.me/portals/market" if gift.platform == "portals" else "https://t.me/mrkt/app")
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎁 Посмотреть подарок", url=self.telegram_gift_url(gift))],
            [InlineKeyboardButton(text=buy_text, url=buy_url)],
        ])

    async def send_opportunity_alert(self, gift: Gift, analysis: ProfitAnalysis) -> bool:
        try:
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=self._format_opportunity_message(gift, analysis),
                reply_markup=self._create_opportunity_keyboard(gift),
                parse_mode="HTML",
                disable_web_page_preview=True,
            )
            return True
        except Exception as exc:
            logger.exception("Telegram notification failed: %s", exc)
            return False

    async def close(self):
        await self.bot.session.close()
