import pytz
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from datetime import datetime
from telegram.ext import (
    CallbackQueryHandler,
    ContextTypes
)

from reminders.navigation import TO_REMINDER_MENU

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from main import MyBot
    from reminders.reminder_scheduler import ReminderScheduler

timezone_translations = {
    'Asia/Anadyr': 'Анадырь',
    'Europe/Astrakhan': 'Астрахань',
    'Asia/Barnaul': 'Барнаул',
    'Asia/Vladivostok': 'Владивосток',
    'Europe/Volgograd': 'Волгоград',
    'Asia/Yekaterinburg': 'Екатеринбург',
    'Asia/Irkutsk': 'Иркутск',
    'Europe/Kaliningrad': 'Калининград',
    'Asia/Kamchatka': 'Камчатка',
    'Europe/Kirov': 'Киров',
    'Asia/Krasnoyarsk': 'Красноярск',
    'Asia/Magadan': 'Магадан',
    'Europe/Moscow': 'Москва',
    'Asia/Novokuznetsk': 'Новокузнецк',
    'Asia/Novosibirsk': 'Новосибирск',
    'Asia/Omsk': 'Омск',
    'Europe/Samara': 'Самара',
    'Europe/Saratov': 'Саратов',
    'Asia/Sakhalin': 'Сахалин',
    'Asia/Srednekolymsk': 'Среднеколымск',
    'Asia/Tomsk': 'Томск',
    'Europe/Ulyanovsk': 'Ульяновск',
    'Asia/Ust-Nera': 'Усть-Нера',
    'Asia/Khandyga': 'Хандыга',
    'Asia/Chita': 'Чита',
    'Asia/Yakutsk': 'Якутск',
}

def get_formatted_user_timezone_str(update: Update, context: ContextTypes.DEFAULT_TYPE):
    return get_translation_with_utc_offset_from_timezone_string(context.application.user_data[update.effective_chat.id]['timezone'])

def get_formatted_user_timezone_from_bot_str(bot: 'MyBot', chat_id: int):
    return pytz.timezone(get_translation_with_utc_offset_from_timezone_string(bot.app.user_data[chat_id]['timezone']))

def get_user_timezone(bot: 'MyBot', chat_id: int):
    return bot.app.user_data[chat_id]['timezone']

def get_translation_with_utc_offset_from_timezone_string(tz: str):
    now = datetime.now(pytz.utc)
        
    timezone = pytz.timezone(tz)
    local_time = now.astimezone(timezone)
    offset = local_time.utcoffset().total_seconds() / 3600
    offset_str = f"UTC{'+' if offset >= 0 else ''}{int(offset)}"

    translated_name = timezone_translations.get(tz, tz)

    return f"{translated_name} ({offset_str})"

class ReminderSetTimezone():
    def __init__(self, bot: 'MyBot', reminder_scheduler: 'ReminderScheduler'):
        self.bot = bot
        self.reminder_scheduler = reminder_scheduler
        
        self.add_handlers()
    
    def add_handlers(self):
        app = self.bot.app
        
        app.add_handler(CallbackQueryHandler(self.set_timezone, pattern=f"^set_timezone_"))

        
    async def open_time_zone_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        markup = self.generate_city_keyboard()
        await query.edit_message_text("🌍 Выберите часовой пояс:", reply_markup=markup)
        
    
    def generate_city_keyboard(self):
        keyboard = []
        for tz in pytz.country_timezones['RU']:
            
            timezone_str = get_translation_with_utc_offset_from_timezone_string(tz)
            
            keyboard.append([InlineKeyboardButton(timezone_str, callback_data=f"set_timezone_{tz}")])
        keyboard.append([InlineKeyboardButton("↩️ Назад", callback_data=TO_REMINDER_MENU)])
        return InlineKeyboardMarkup(keyboard)
    
    
    async def set_timezone(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        timezone = query.data.split('_')[-1]
        self.bot.app.user_data[update.effective_chat.id]['timezone'] = timezone
        
        self.reminder_scheduler.recreate_all_jobs_with_new_timezone(update.effective_chat.id)
        
        timezone_str = get_translation_with_utc_offset_from_timezone_string(timezone)
        
        keyboard = []
        keyboard.append([InlineKeyboardButton("🏠 В меню", callback_data=TO_REMINDER_MENU)])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(f"✅ Установлен часовой пояс: {timezone_str}", reply_markup=reply_markup)
        
    def set_default_timezone_if_not_set(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not 'timezone' in self.bot.app.user_data[update.effective_chat.id]:
            self.bot.app.user_data[update.effective_chat.id]['timezone'] = 'Europe/Moscow'