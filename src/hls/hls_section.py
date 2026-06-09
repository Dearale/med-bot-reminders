from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    CallbackQueryHandler,
    ContextTypes
)

from hls.navigation import TO_HLS_MENU

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from main import MyBot

class HLSSection:
    def __init__(self, bot: 'MyBot'):
        self.bot = bot
    
    async def open_section_with_data(self, update: Update, context: ContextTypes.DEFAULT_TYPE, data: str):
        query = update.callback_query
        await query.answer()
        
        keyboard = []
        keyboard.append([InlineKeyboardButton("↩️ Назад", callback_data=TO_HLS_MENU)])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(data, reply_markup=reply_markup, parse_mode="Markdown")
