from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    CallbackQueryHandler,
    ContextTypes
)

from reminders.navigation import TO_REMINDER_MENU
from reminders.reminder_holder import (
    get_reminders_once, get_reminders_repeat_weekdays, get_reminders_repeat_month_days, get_ordered_list_by_key )
from reminders.reminder_handler import ReminderHandler
from reminders.reminder import Reminder, ReminderOnce, ReminderRepeatWeekdays, ReminderRepeatMonthDays
from reminders.reminder_set_timezone import get_formatted_user_timezone_str
from reminders.utils import escape_markdown_v2

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from main import MyBot


class ReminderList:
    MAX_REMINDERS_ON_PAGE = 5
    
    def __init__(self, bot: 'MyBot', reminder_handler: ReminderHandler):
        self.bot = bot
        self.reminder_handler = reminder_handler
        self.add_handlers()
    
    def add_handlers(self):
        app = self.bot.app
        
        self.reminder_handler.reminder_scheduler.add_on_reminder_once_completed_handler(self._update_reminders_list)
        
        app.add_handler(CallbackQueryHandler(self.toggle_reminder_once, pattern="^toggle_once_"))
        app.add_handler(CallbackQueryHandler(self.toggle_reminder_repeat_weekdays, pattern="^toggle_repeat_weekdays_"))
        app.add_handler(CallbackQueryHandler(self.toggle_reminder_repeat_month_days, pattern="^toggle_repeat_month_days_"))
        app.add_handler(CallbackQueryHandler(self.delete_reminder_once, pattern="^delete_once_"))
        app.add_handler(CallbackQueryHandler(self.delete_reminder_repeat_weekdays, pattern="^delete_repeat_weekdays_"))
        app.add_handler(CallbackQueryHandler(self.delete_reminder_repeat_month_days, pattern="^delete_repeat_month_days_"))
        app.add_handler(CallbackQueryHandler(self.switch_display_once, pattern="^display_once_"))
        app.add_handler(CallbackQueryHandler(self.switch_display_repeat_weekdays, pattern="^display_repeat_weekdays_"))
        app.add_handler(CallbackQueryHandler(self.switch_display_repeat_month_days, pattern="^display_repeat_month_days_"))
        
        app.add_handler(CallbackQueryHandler(self.show_info_once, pattern="^show_info_once_"))
        app.add_handler(CallbackQueryHandler(self.show_info_repeat_weekdays, pattern="^show_info_repeat_weekdays_"))
        app.add_handler(CallbackQueryHandler(self.show_info_repeat_month_days, pattern="^show_info_repeat_month_days_"))
        app.add_handler(CallbackQueryHandler(self.delete_show_info_message, pattern="^delete_show_info_message$"))
        
        app.add_handler(CallbackQueryHandler(self.turn_prev_page, pattern="^reminder_list_prev_page$"))
        app.add_handler(CallbackQueryHandler(self.turn_next_page, pattern="^reminder_list_next_page$"))
    
    async def _update_reminders_list(self, chat_id: int):
        if self.bot.app.user_data[chat_id].get("list_reminders_open", False):
            await self.list_reminders(chat_id=chat_id)
    
    async def list_reminders(self, update: Update = None, context: ContextTypes.DEFAULT_TYPE = None, chat_id: int = -1):
        if update:
            query = update.callback_query
            await query.answer()
        
        user_data = None
        if update:
            user_data = self.bot.app.user_data[update.effective_chat.id]
        else:
            user_data = self.bot.app.user_data[chat_id]
        
        user_data["list_reminders_open"] = True
        
        display_once = bool(user_data.get("display_once", True))
        display_repeat_weekdays = bool(user_data.get("display_repeat_weekdays", True))
        display_repeat_month_days = bool(user_data.get("display_repeat_month_days", True))
        
        current_page = user_data.get("reminder_list_page", 0)
        prior_reminders_total = 0
        total_num_of_reminders = 0
        if update:
            chat_id = update.effective_chat.id
        keyboard = []
        if display_once:
            prior_reminders_total += self.populate_keyboard_reminder_once(keyboard, current_page, prior_reminders_total, chat_id)
            total_num_of_reminders += len(get_reminders_once(chat_id))
        
        if display_repeat_weekdays:
            prior_reminders_total += self.populate_keyboard_reminder_repeat_weekdays(keyboard, current_page, prior_reminders_total, chat_id)
            total_num_of_reminders += len(get_reminders_repeat_weekdays(chat_id))
        
        if display_repeat_month_days:
            prior_reminders_total += self.populate_keyboard_reminder_repeat_month_days(keyboard, current_page, prior_reminders_total, chat_id)
            total_num_of_reminders += len(get_reminders_repeat_month_days(chat_id))
        
        if total_num_of_reminders != 0 and current_page * self.MAX_REMINDERS_ON_PAGE >= total_num_of_reminders:
            user_data["reminder_list_page"] = max(0, (total_num_of_reminders - 1) // self.MAX_REMINDERS_ON_PAGE)
            if update:
                await self.list_reminders(update, context)
            else:
                await self.list_reminders(chat_id=chat_id)
            return
        
        enabled_str = '✅' if display_once else '❌'
        keyboard.append([InlineKeyboardButton(f"{enabled_str} Разовые", callback_data="display_once_"
                                              + str(int(display_once)))])
        
        enabled_str = '✅' if display_repeat_weekdays else '❌'
        keyboard.append([InlineKeyboardButton(f"{enabled_str} Повторяющиеся(дни недели)", callback_data="display_repeat_weekdays_"
                                              + str(int(display_repeat_weekdays)))])
        
        enabled_str = '✅' if display_repeat_month_days else '❌'
        keyboard.append([InlineKeyboardButton(f"{enabled_str} Повторяющиеся(числа месяца)", callback_data="display_repeat_month_days_"
                                              + str(int(display_repeat_month_days)))])
        
        buttons = []
        if current_page > 0:
            buttons.append(InlineKeyboardButton("◀️", callback_data="reminder_list_prev_page"))
            
        buttons.append(InlineKeyboardButton(f"📖 Страница {current_page + 1}", callback_data="dummy"))
        
        if prior_reminders_total < total_num_of_reminders:
            buttons.append(InlineKeyboardButton("▶️", callback_data="reminder_list_next_page"))
        
        keyboard.append(buttons)
        keyboard.append([InlineKeyboardButton("↩️ Назад", callback_data=TO_REMINDER_MENU)])

        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update:
            await query.edit_message_text("Ваши напоминания:", reply_markup=reply_markup)
        else:
            active_message_id = user_data.get("active_message_id")
            try:
                await self.bot.app.bot.edit_message_text(
                        chat_id=chat_id,
                        message_id=active_message_id,
                        text="Ваши напоминания:",
                        reply_markup=reply_markup,
                    )
            except BadRequest as e:
                if not "Message to edit not found" in str(e):
                    raise
    
    def populate_keyboard_reminder_once(self, keyboard: list, page: int, prior_reminders_total: int, chat_id: int):
        reminders_once = get_reminders_once(chat_id)
        start_index = page * self.MAX_REMINDERS_ON_PAGE - (prior_reminders_total // self.MAX_REMINDERS_ON_PAGE) * self.MAX_REMINDERS_ON_PAGE
        num_of_allowed_entries = self.MAX_REMINDERS_ON_PAGE - (prior_reminders_total - page * self.MAX_REMINDERS_ON_PAGE)
        num_of_available_entries = max(0, len(reminders_once) - abs(start_index))
        num_of_shown_reminders = min(num_of_allowed_entries, num_of_available_entries)
        
        if num_of_shown_reminders > 0:
            keyboard.append([InlineKeyboardButton("🕑 Разовые напоминания:", callback_data="dummy")])
            
        ordered_list = get_ordered_list_by_key(reminders_once)
        for i in range(start_index, start_index + num_of_shown_reminders):
            reminder_id, reminder = ordered_list[i], reminders_once[ordered_list[i]]
            status = "🔕 Отключить" if reminder.enabled else "🔔 Включить"
            keyboard.append([
                    InlineKeyboardButton(f"{'🟢' if reminder.enabled else '🔴'} {reminder.name} ({', '.join(reminder.get_times_and_dates())})",
                                         callback_data=f"show_info_once_{reminder_id}",)
                ])
            keyboard.append([
                    InlineKeyboardButton(status, callback_data=f"toggle_once_{reminder_id}"),
                    InlineKeyboardButton("🗑️ Удалить", callback_data=f"delete_once_{reminder_id}"),
                ])
            
            if i == start_index + num_of_shown_reminders - 1:
                keyboard.append([InlineKeyboardButton("•   ━━━━━   •   ━━━━━   •   ━━━━━   •   ━━━━━   •", callback_data="dummy")])
            else:
                keyboard.append([InlineKeyboardButton("•   ━━━━━   •   ━━━━━   •", callback_data="dummy")])
            # keyboard.append([InlineKeyboardButton("📌📌📌📌📌", callback_data="noop")])
        
        return min(max(0, start_index), len(reminders_once)) + num_of_shown_reminders
    
    def populate_keyboard_reminder_repeat_weekdays(self, keyboard: list, page: int, prior_reminders_total: int, chat_id: int):
        reminders_repeat_weekdays = get_reminders_repeat_weekdays(chat_id)
        start_index = page * self.MAX_REMINDERS_ON_PAGE - (prior_reminders_total // self.MAX_REMINDERS_ON_PAGE) * self.MAX_REMINDERS_ON_PAGE
        num_of_allowed_entries = self.MAX_REMINDERS_ON_PAGE - (prior_reminders_total - page * self.MAX_REMINDERS_ON_PAGE)
        num_of_available_entries = max(0, len(reminders_repeat_weekdays) - abs(start_index))
        num_of_shown_reminders = min(num_of_allowed_entries, num_of_available_entries)
        
        if num_of_shown_reminders > 0:
            keyboard.append([InlineKeyboardButton("🔄 Повторяющиеся напоминания(дни недели):", callback_data="dummy")])
        
        ordered_list = get_ordered_list_by_key(reminders_repeat_weekdays)
        for i in range(start_index, start_index + num_of_shown_reminders):
            reminder_id, reminder = ordered_list[i], reminders_repeat_weekdays[ordered_list[i]]
            status = "🔕 Отключить" if reminder.enabled else "🔔 Включить"
            keyboard.append([
                    InlineKeyboardButton(f"{'🟢' if reminder.enabled else '🔴'} {reminder.name} ({', '.join(reminder.times)}; {', '.join(reminder.get_enabled_weekdays_short())}) ",
                                         callback_data=f"show_info_repeat_weekdays_{reminder_id}  ")
                ])
            keyboard.append([
                    InlineKeyboardButton(status, callback_data=f"toggle_repeat_weekdays_{reminder_id}"),
                    InlineKeyboardButton("🗑️ Удалить", callback_data=f"delete_repeat_weekdays_{reminder_id}"),
                ])
            
            if i == start_index + num_of_shown_reminders - 1:
                keyboard.append([InlineKeyboardButton("•   ━━━━━   •   ━━━━━   •   ━━━━━   •   ━━━━━   •", callback_data="dummy")])
            else:
                keyboard.append([InlineKeyboardButton("•   ━━━━━   •   ━━━━━   •", callback_data="dummy")])
            # keyboard.append([InlineKeyboardButton("📌📌📌📌📌", callback_data="noop")])
        
        return min(max(0, start_index), len(reminders_repeat_weekdays)) + num_of_shown_reminders
    
    def populate_keyboard_reminder_repeat_month_days(self, keyboard: list, page: int, prior_reminders_total: int, chat_id: int):
        reminders_repeat_month_days = get_reminders_repeat_month_days(chat_id)
        start_index = page * self.MAX_REMINDERS_ON_PAGE - (prior_reminders_total // self.MAX_REMINDERS_ON_PAGE) * self.MAX_REMINDERS_ON_PAGE
        num_of_allowed_entries = self.MAX_REMINDERS_ON_PAGE - (prior_reminders_total - page * self.MAX_REMINDERS_ON_PAGE)
        num_of_available_entries = max(0, len(reminders_repeat_month_days) - abs(start_index))
        num_of_shown_reminders = min(num_of_allowed_entries, num_of_available_entries)
        
        # print('---------------')
        # print("num_of_allowed_entries", num_of_allowed_entries)
        # print("num_of_available_entries", num_of_available_entries)
        # print("num_of_shown_reminders", num_of_shown_reminders)
        # print("start_index", start_index)
        # print("prior_reminders_total", prior_reminders_total)
        # print('===============')
        
        if num_of_shown_reminders > 0:
            keyboard.append([InlineKeyboardButton("🔁 Повторяющиеся напоминания(числа месяца):", callback_data="dummy")])
        
        ordered_list = get_ordered_list_by_key(reminders_repeat_month_days)
        for i in range(start_index, start_index + num_of_shown_reminders):
            reminder_id, reminder = ordered_list[i], reminders_repeat_month_days[ordered_list[i]]
            status = "🔕 Отключить" if reminder.enabled else "🔔 Включить"
            keyboard.append([
                    InlineKeyboardButton(f"{'🟢' if reminder.enabled else '🔴'} {reminder.name} ({', '.join(reminder.times)}; " +
                                         f"{', '.join(map(str, reminder.get_enabled_month_days()))}; " +
                                         f"{', '.join(reminder.get_enabled_months_short())})",
                                         callback_data=f"show_info_repeat_month_days_{reminder_id}")
                ])
            keyboard.append([
                    InlineKeyboardButton(status, callback_data=f"toggle_repeat_month_days_{reminder_id}"),
                    InlineKeyboardButton("🗑️ Удалить", callback_data=f"delete_repeat_month_days_{reminder_id}"),
                ])
            
            if i == start_index + num_of_shown_reminders - 1:
                keyboard.append([InlineKeyboardButton("•   ━━━━━   •   ━━━━━   •   ━━━━━   •   ━━━━━   •", callback_data="dummy")])
            else:
                keyboard.append([InlineKeyboardButton("•   ━━━━━   •   ━━━━━   •", callback_data="dummy")])
                
            # keyboard.append([InlineKeyboardButton("📌📌📌📌📌", callback_data="noop")])
            
        return min(max(0, start_index), len(reminders_repeat_month_days)) + num_of_shown_reminders
    
    async def show_info_once(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await self.show_info(update, context, get_reminders_once(update.effective_chat.id))
    
    async def show_info_repeat_weekdays(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await self.show_info(update, context, get_reminders_repeat_weekdays(update.effective_chat.id))

    async def show_info_repeat_month_days(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await self.show_info(update, context, get_reminders_repeat_month_days(update.effective_chat.id))

    async def show_info(self, update: Update, context: ContextTypes.DEFAULT_TYPE, reminder_dict: dict[int, Reminder]):
        query = update.callback_query
        await query.answer()
        
        reminder_id = int(query.data.split("_")[-1])
        
        tz = get_formatted_user_timezone_str(update, context)
        
        if reminder_id in reminder_dict:
            keyboard = []
            keyboard.append([InlineKeyboardButton("🔒 Закрыть", callback_data=f"delete_show_info_message"),])
            reply_markup = InlineKeyboardMarkup(keyboard)
        
            await query.message.reply_text(f"📋 *Полная информация о напоминании*\n\n{reminder_dict[reminder_id].__str__()}\n\n" +
                                           f"🌍 {escape_markdown_v2(tz)}",
                                           reply_markup=reply_markup,
                                           parse_mode="MarkdownV2")
            
    async def delete_show_info_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        query = update.callback_query
        await query.answer()

        await query.message.delete()
    
    async def switch_display_once(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await self.switch_display(update, context, "display_once")
    
    async def switch_display_repeat_weekdays(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await self.switch_display(update, context, "display_repeat_weekdays")
    
    async def switch_display_repeat_month_days(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await self.switch_display(update, context, "display_repeat_month_days")
        
    
    async def switch_display(self, update: Update, context: ContextTypes.DEFAULT_TYPE, key):
        user_data = self.bot.app.user_data[update.effective_chat.id]
        if key in user_data:
            user_data[key] = not user_data[key]
        else:
            user_data[key] = False
        await self.list_reminders(update, context)
        
    
    async def toggle_reminder_once(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        reminder_id = int(query.data.split("_")[-1])

        self.reminder_handler.toggle_reminder_once(update.effective_chat.id, reminder_id)

        await self.list_reminders(update, context)
    
    async def toggle_reminder_repeat_weekdays(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        reminder_id = int(query.data.split("_")[-1])

        self.reminder_handler.toggle_reminder_repeat_weekdays(update.effective_chat.id, reminder_id)

        await self.list_reminders(update, context)
    
    async def toggle_reminder_repeat_month_days(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        reminder_id = int(query.data.split("_")[-1])

        self.reminder_handler.toggle_reminder_repeat_month_days(update.effective_chat.id, reminder_id)

        await self.list_reminders(update, context)
    
    
    async def delete_reminder_once(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        reminder_id = int(query.data.split("_")[-1])
        
        self.reminder_handler.delete_reminder_once(update.effective_chat.id, reminder_id)

        await self.list_reminders(update, context)
        
    async def delete_reminder_repeat_weekdays(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        reminder_id = int(query.data.split("_")[-1])
        
        self.reminder_handler.delete_reminder_repeat_weekdays(update.effective_chat.id, reminder_id)

        await self.list_reminders(update, context)
    
    async def delete_reminder_repeat_month_days(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        reminder_id = int(query.data.split("_")[-1])
        
        self.reminder_handler.delete_reminder_repeat_month_days(update.effective_chat.id, reminder_id)

        await self.list_reminders(update, context) 


    async def turn_next_page(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await self.turn_page(update, context, 1)
    
    async def turn_prev_page(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await self.turn_page(update, context, -1)
    
    async def turn_page(self, update: Update, context: ContextTypes.DEFAULT_TYPE, delta: int):
        query = update.callback_query
        await query.answer()
        user_data = self.bot.app.user_data[update.effective_chat.id]
        current_page = user_data.get("reminder_list_page", 0)
        user_data["reminder_list_page"] = current_page + delta
        
        await self.list_reminders(update, context)