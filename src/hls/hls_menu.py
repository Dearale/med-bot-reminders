from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    CallbackQueryHandler,
    ContextTypes
)

from hls.navigation import TO_HLS_MENU
from hls.hls_data import *
from hls.hls_section import HLSSection

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from main import MyBot

class HLSMenu:
    def __init__(self, bot: 'MyBot'):
        self.bot = bot
        self.hls_section = HLSSection(bot)
        self.add_handlers()
    
    def add_handlers(self):
        app = self.bot.app
        app.add_handler(CallbackQueryHandler(self.hls_menu, pattern=f"^{TO_HLS_MENU}$"))
        app.add_handler(CallbackQueryHandler(self.open_hls_section, pattern=f"^open_hls_"))
        app.add_handler(CallbackQueryHandler(self.back_to_menu, pattern="^back_to_menu$"))

    async def hls_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        keyboard = [
            [InlineKeyboardButton("🍎 Питание", callback_data=f"open_hls_{DIET}")], # triggers ConversationHandler in ReminderAdd
            [InlineKeyboardButton("🚴‍♀️ Физическая активность", callback_data=f"open_hls_{PHYSICAL}")],
            [InlineKeyboardButton("🪥 Гигиена", callback_data=f"open_hls_{HYGIENE}")],
            [InlineKeyboardButton("🌙 Сон", callback_data=f"open_hls_{SLEEP}")],
            [InlineKeyboardButton("🧘‍♀️ Ментальное здоровье", callback_data=f"open_hls_{MENTAL}")],
            [InlineKeyboardButton("🌟 Полезные привычки", callback_data=f"open_hls_{HABITS}")],
            [InlineKeyboardButton("🩺 Профилактика", callback_data=f"open_hls_{PREVENTION}")],
            [InlineKeyboardButton("🏠 Главное меню", callback_data="back_to_menu")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text("🌱 Здоровый образ жизни:", reply_markup=reply_markup)
        
    async def open_hls_section(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        data = hls_data[int(update.callback_query.data.split('_')[-1])]
        await self.hls_section.open_section_with_data(update, context, data)
    
    async def back_to_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        await self.bot.start(update, context)