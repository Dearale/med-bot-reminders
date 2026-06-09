from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    CallbackQueryHandler,
    ContextTypes
)

from reminders.navigation import TO_REMINDER_MENU

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from main import MyBot


class RecommendedReminder:
    def __init__(self, name: str, period: str):
        self.name = name
        self.period = period
        
    def get_full_name(self):
        return f"{self.name} — {self.period}"


recommended_reminders_data = [
["🏥 Общее медицинское обследование", "раз в год"],
["🦷 Проверка здоровья зубов", "каждые 6 месяцев"],
["🪥 Профессиональная чистка зубов", "каждые 6 месяцев"],
["🔄 Замена зубной щетки", "каждые 2-3 месяца"],
["💪 Тренировка мышц спины и осанки", "ежедневно или раз в неделю"],
["💉 Вакцинация против гриппа", "раз в год (осенью)"],
["🌞 Тестирование уровня витамина D", "раз в год (особенно зимой)"],
["🩺 Измерение артериального давления", "раз в неделю"],
["⚖️ Контроль массы тела и окружности талии", "раз в месяц"],
["💊 Обновление аптечки (проверка сроков годности лекарств)", "раз в полгода"],
["🍬 День отказа от сахара", "раз в месяц"],
["🌙 Вечер без гаджетов (для улучшения сна)", "раз в неделю"],
["🌳 День прогулки на природе", "раз в месяц"],
["🧹 Глубокая уборка в доме", "раз в месяц"],
["🍃 Очищение организма (детокс-питание)", "раз в год"],
]

recommended_reminders: list[RecommendedReminder] = list()
for el in recommended_reminders_data:
    recommended_reminders.append(RecommendedReminder(name=el[0], period=el[1]))


class ReminderRecommendations:
    def __init__(self, bot: 'MyBot'):
        self.bot = bot
        
        self.add_handlers()
    
    def add_handlers(self):
        app = self.bot.app
        app.add_handler(CallbackQueryHandler(self.show_info_name, pattern="^show_info_name_"))
        app.add_handler(CallbackQueryHandler(self.show_info_period, pattern="^show_info_period_"))
        
        

    async def reminder_recommendations(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        keyboard = []
        for i in range(len(recommended_reminders)):
            recom = recommended_reminders[i]
            keyboard.append([InlineKeyboardButton(recom.name,
                                                  callback_data=f"show_info_name_{i}")])
            keyboard.append([InlineKeyboardButton(f"⏳ {recom.period.capitalize()}",
                                                  callback_data=f"show_info_period_{i}"),
                             InlineKeyboardButton("✚ Добавить",
                                                  callback_data=f"add_recommended_reminder_{i}")])  # triggers ConversationHandler in ReminderAdd
            keyboard.append([InlineKeyboardButton("•   ━━━━━   •   ━━━━━   •   ━━━━━   •   ━━━━━   •", callback_data="dummy")])

        
        keyboard.append([InlineKeyboardButton("↩️ Назад", callback_data=TO_REMINDER_MENU)])
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text("Рекомендуемые напоминания:", reply_markup=reply_markup)
    
    async def show_info_name(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        
        recom_id = int(query.data.split("_")[-1])
        
        if recom_id < len(recommended_reminders):
            await query.answer(text=recommended_reminders[recom_id].name, show_alert=True)
    
    async def show_info_period(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        
        recom_id = int(query.data.split("_")[-1])
        
        if recom_id < len(recommended_reminders):
            await query.answer(text="⏳ " + recommended_reminders[recom_id].period.capitalize(), show_alert=True)