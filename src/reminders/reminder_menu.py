from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    CallbackQueryHandler,
    ContextTypes
)

from reminders.reminder_list import ReminderList
from reminders.reminder_add import ReminderAdd
from reminders.navigation import TO_REMINDER_MENU
from reminders.reminder_recommendations import ReminderRecommendations
from reminders.reminder_handler import ReminderHandler
from reminders.reminder_set_timezone import ReminderSetTimezone

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from main import MyBot

class ReminderMenu:
    def __init__(self, bot: 'MyBot'):
        self.bot = bot
        self.reminder_handler = ReminderHandler(bot)
        self.reminder_add = ReminderAdd(bot, self.reminder_handler)
        self.reminder_list = ReminderList(bot, self.reminder_handler)
        self.reminder_recommendations = ReminderRecommendations(bot)
        self.reminder_set_timezone = ReminderSetTimezone(bot, self.reminder_handler.reminder_scheduler)
        self.add_handlers()
    
    def add_handlers(self):
        app = self.bot.app
        app.add_handler(CallbackQueryHandler(self.reminder_menu, pattern=f"^{TO_REMINDER_MENU}$"))
        app.add_handler(CallbackQueryHandler(self.reminder_list.list_reminders, pattern="^list_reminders$"))
        app.add_handler(CallbackQueryHandler(self.reminder_recommendations.reminder_recommendations, pattern="^recommended_reminders$"))
        app.add_handler(CallbackQueryHandler(self.open_time_zone_menu, pattern="^open_time_zone_menu$"))
        app.add_handler(CallbackQueryHandler(self.back_to_menu, pattern="^back_to_menu$"))
        app.add_handler(CallbackQueryHandler(self.answer_empty_buttons_query, pattern="^dummy$"))

    async def reminder_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        self.set_up(update, context)
        
        keyboard = [
            [InlineKeyboardButton("✍️ Добавить напоминание", callback_data="add_reminder")], # triggers ConversationHandler in ReminderAdd
            [InlineKeyboardButton("🗂️ Список напоминаний", callback_data="list_reminders")],
            [InlineKeyboardButton("🌟 Рекомендуемые напоминания", callback_data="recommended_reminders")],
            [InlineKeyboardButton("🌍 Выбрать часовой пояс", callback_data="open_time_zone_menu")],
            [InlineKeyboardButton("🏠 Главное меню", callback_data="back_to_menu")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text("⏰ Меню напоминаний:", reply_markup=reply_markup)

    
    def set_up(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        self.bot.app.user_data[update.effective_chat.id]["list_reminders_open"] = False
        
        self.reminder_set_timezone.set_default_timezone_if_not_set(update, context)
        
    
    async def open_time_zone_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await self.reminder_set_timezone.open_time_zone_menu(update, context)
    
    async def back_to_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        await self.bot.start(update, context)
    
    async def answer_empty_buttons_query(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.callback_query.answer()