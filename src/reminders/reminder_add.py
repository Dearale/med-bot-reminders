from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    CallbackQueryHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    CommandHandler,
    filters
)

from reminders.reminder import ReminderOnce, ReminderRepeatWeekdays, ReminderRepeatMonthDays, Reminder
from reminders.reminder_handler import ReminderHandler
from reminders.reminder_recommendations import RecommendedReminder, recommended_reminders
from reminders.navigation import TO_REMINDER_MENU
from reminders.utils import weekdays, month_days, months, escape_markdown_v2
from reminders.reminder_set_timezone import get_formatted_user_timezone_str

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from main import MyBot


class ReminderAdd:
    (SAVE_NAME_AND_CHOOSE_PERIOD_TYPE,
     WRITE_PERIOD_TIMES,
     PERIOD_ONCE_VALIDATE_DATETIMES_CREATE_REMINDER,
     PERIOD_REPEAT_VALIDATE_TIMES_AND_CHOOSE_DAY_TYPE,
     PERIOD_REPEAT_CHOOSE_DAYS,
     PERIOD_REPEAT_VALIDATE_MONTH_DAYS_AND_CHOOSE_MONTHS,
     PERIOD_REPEAT_CREATE_REMINDER_WEEKDAYS,
     PERIOD_REPEAT_CREATE_REMINDER_MONTH_DAYS
    ) = range(8)
    
    MAX_INPUT_TEXT_LENGTH = 150
    MAX_NUMBER_OF_DATETIMES_REMINDER_ONCE = 15
    MAX_NUMBER_OF_TIMES_REMINDER_REPEAT = 15
    MAX_REMINDER_NAME_LENGTH = 40
    
    def __init__(self, bot: 'MyBot', reminder_handler: ReminderHandler):
        self.bot = bot
        self.reminder_handler = reminder_handler
        
        self.add_handlers()
    
    def add_handlers(self):
        app = self.bot.app
        
        add_reminder_handler = ConversationHandler(
            entry_points=[CallbackQueryHandler(self.write_name, "^add_reminder$"),
                          CallbackQueryHandler(self.add_recommended_reminder, "^add_recommended_reminder_")],
            states={
                self.SAVE_NAME_AND_CHOOSE_PERIOD_TYPE:
                    [MessageHandler(filters.TEXT & ~filters.COMMAND, self.save_name_and_choose_period_type)],
                self.WRITE_PERIOD_TIMES:
                    [CallbackQueryHandler(self.period_once_write_datetimes, pattern="^period_once$"),
                     CallbackQueryHandler(self.period_repeat_write_times, pattern="^period_repeat$"),
                    CallbackQueryHandler(self.go_to_previous_state, pattern="^go_back_from_")],
                self.PERIOD_ONCE_VALIDATE_DATETIMES_CREATE_REMINDER:
                    [MessageHandler(filters.TEXT & ~filters.COMMAND, self.period_once_validate_datetimes_create_reminder),
                    CallbackQueryHandler(self.go_to_previous_state, pattern="^go_back_from_")],
                self.PERIOD_REPEAT_VALIDATE_TIMES_AND_CHOOSE_DAY_TYPE:
                    [MessageHandler(filters.TEXT & ~filters.COMMAND, self.period_repeat_validate_times_and_choose_day_type),
                    CallbackQueryHandler(self.go_to_previous_state, pattern="^go_back_from_")],
                self.PERIOD_REPEAT_CHOOSE_DAYS:
                    [CallbackQueryHandler(self.period_repeat_choose_weekdays, pattern="^period_repeat_choose_weekdays$"),
                     CallbackQueryHandler(self.period_repeat_choose_month_days, pattern="^period_repeat_choose_month_days$"),
                     CallbackQueryHandler(self.go_to_previous_state, pattern="^go_back_from_")],
                self.PERIOD_REPEAT_VALIDATE_MONTH_DAYS_AND_CHOOSE_MONTHS:
                    [CallbackQueryHandler(self.period_repeat_validate_month_days_and_choose_months,
                                          pattern="^period_repeat_validate_month_days_and_choose_months$"),
                    CallbackQueryHandler(self.go_to_previous_state, pattern="^go_back_from_")],
                self.PERIOD_REPEAT_CREATE_REMINDER_WEEKDAYS:
                    [CallbackQueryHandler(self.period_repeat_create_reminder_weekdays, pattern="^period_repeat_create_reminder_weekdays$"),
                    CallbackQueryHandler(self.go_to_previous_state, pattern="^go_back_from_")],
                self.PERIOD_REPEAT_CREATE_REMINDER_MONTH_DAYS:
                    [CallbackQueryHandler(self.period_repeat_create_reminder_month_days, pattern="^period_repeat_create_reminder_month_days$"),
                    CallbackQueryHandler(self.go_to_previous_state, pattern="^go_back_from_")],
            },
            fallbacks=[CallbackQueryHandler(self.cancel_adding_reminder, "^cancel_adding_reminder$"),
                       CommandHandler("start", self.cancel_adding_reminder_through_start)]
        )
        
        app.add_handler(add_reminder_handler)
        app.add_handler(CallbackQueryHandler(self.period_repeat_switch_weekday, pattern="^period_repeat_switch_weekday_"))
        app.add_handler(CallbackQueryHandler(self.period_repeat_switch_all_weekdays, pattern="^period_repeat_all_weekdays_"))
        
        app.add_handler(CallbackQueryHandler(self.period_repeat_add_month_days_in_intervals, pattern="^period_repeat_month_days_in_days_"))
        app.add_handler(CallbackQueryHandler(self.period_repeat_switch_month_day, pattern="^period_repeat_switch_month_day_"))
        app.add_handler(CallbackQueryHandler(self.period_repeat_switch_all_month_days, pattern="^period_repeat_all_month_days_"))
        
        app.add_handler(CallbackQueryHandler(self.period_repeat_switch_month, pattern="^period_repeat_switch_month_"))
        app.add_handler(CallbackQueryHandler(self.period_repeat_switch_all_months, pattern="^period_repeat_all_months_"))
    
    async def write_name(self, update: Update, context: ContextTypes.DEFAULT_TYPE, error: str = ""):
        query = update.callback_query
        if query:
            await query.answer()
        
        keyboard = [
            [InlineKeyboardButton("🚫 Отменить", callback_data="cancel_adding_reminder")],
        ]
        
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        active_message_id = self.bot.app.user_data[update.effective_chat.id].get("active_message_id")
        await context.bot.edit_message_text(
                chat_id=update.effective_chat.id,
                message_id=active_message_id,
                text=f"{error}✍️ Введите название нового напоминания\:",
                reply_markup=reply_markup,
                parse_mode="MarkdownV2"
            )
        
        return self.SAVE_NAME_AND_CHOOSE_PERIOD_TYPE
    
    async def add_recommended_reminder(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        recom_id = int(query.data.split("_")[-1])

        context.user_data['reminder_name'] = recommended_reminders[recom_id].name
        
        await self.save_name_and_choose_period_type(update, context)
        
        return self.WRITE_PERIOD_TIMES
    
    async def save_name_and_choose_period_type(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        if update.message:
            await update.message.delete()
            
            if len(update.message.text) > self.MAX_REMINDER_NAME_LENGTH:
                return await self.write_name(update, context,
                                             f"⚠️ *Слишком длинное имя \(больше {self.MAX_REMINDER_NAME_LENGTH} символов\)\.*\n")
            
            context.user_data["reminder_name"] = update.message.text
        
        keyboard = [
            [InlineKeyboardButton("🕑 Один раз", callback_data="period_once")],
            [InlineKeyboardButton("🔄 С повторением", callback_data="period_repeat")],
            [InlineKeyboardButton("↩️ Назад", callback_data=f"go_back_from_{self.WRITE_PERIOD_TIMES}"),
            InlineKeyboardButton("🚫 Отменить", callback_data="cancel_adding_reminder")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        reminder_name = context.user_data['reminder_name']
        active_message_id = self.bot.app.user_data[update.effective_chat.id].get("active_message_id")
        await context.bot.edit_message_text(
                    chat_id=update.effective_chat.id,
                    message_id=active_message_id,
                    text=f"🔔 Напоминание *\'{escape_markdown_v2(reminder_name)}\'*\.\n📌 Выберите тип напоминаний\:",
                    reply_markup=reply_markup,
                    parse_mode="MarkdownV2"
                )

        return self.WRITE_PERIOD_TIMES
    
    async def period_once_write_datetimes(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        keyboard = []
        keyboard.append(
            [InlineKeyboardButton("↩️ Назад", callback_data=f"go_back_from_{self.PERIOD_ONCE_VALIDATE_DATETIMES_CREATE_REMINDER}"),
             InlineKeyboardButton("🚫 Отменить", callback_data="cancel_adding_reminder")],
        )
        reply_markup = InlineKeyboardMarkup(keyboard)

        reminder_name = context.user_data['reminder_name']
        
        tz = get_formatted_user_timezone_str(update, context)
        await query.edit_message_text(
            f"🔔 Напоминание *\'{escape_markdown_v2(reminder_name)}\'*\.\n✍️ Введите список " + 
            f"через запятую времен \(24\-часовой формат, {escape_markdown_v2(tz)}\) и дат напоминания в формате:\n" + 
            "*часы\:минуты день\.месяц\.год, часы\:минуты день\.месяц\.год, \.\.\.*\.\n" +
            "Например\:\n*20\:15 19\.10\.2025, 7\:05 7\.12\.2024*",
            reply_markup=reply_markup,
            parse_mode="MarkdownV2"
        )
        return self.PERIOD_ONCE_VALIDATE_DATETIMES_CREATE_REMINDER
    
    async def period_repeat_write_times(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        keyboard = []
        keyboard.append([InlineKeyboardButton("↩️ Назад",
                                              callback_data=f"go_back_from_{self.PERIOD_REPEAT_VALIDATE_TIMES_AND_CHOOSE_DAY_TYPE}"),
                         InlineKeyboardButton("🚫 Отменить", callback_data="cancel_adding_reminder")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        reminder_name = context.user_data['reminder_name']
        
        tz = get_formatted_user_timezone_str(update, context)
        
        await query.edit_message_text(
            f"🔔 Напоминание *\'{escape_markdown_v2(reminder_name)}\'*\.\n" +
            f"✍️ Введите время или список времен \(24\-часовой формат, {escape_markdown_v2(tz)}\) через пробел в формате\:\n" +
            "*\'часы\:минуты часы\:минуты\.\.\.\'*\.\nНапример\:\n*18\:15 20\:15 22\:15*",
            reply_markup=reply_markup,
            parse_mode="MarkdownV2"
        )
        return self.PERIOD_REPEAT_VALIDATE_TIMES_AND_CHOOSE_DAY_TYPE

    async def period_once_validate_datetimes_create_reminder(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        if update.message:
            await update.message.delete()
        
        if len(update.message.text) > self.MAX_INPUT_TEXT_LENGTH:
            return await self.period_once_return_invalid_datetimes_error(
                update, context, f"⚠️ Слишком длинный введенный текст \(больше {self.MAX_INPUT_TEXT_LENGTH} символов\)\.\n")
        
        times_and_dates = list(map(lambda x: x.strip(), update.message.text.split(',')))
        
        if len(times_and_dates) > self.MAX_NUMBER_OF_DATETIMES_REMINDER_ONCE:
            return await self.period_once_return_invalid_datetimes_error(
                update, context, f"⚠️ Слишком много введенных дат и времен \(больше {self.MAX_NUMBER_OF_DATETIMES_REMINDER_ONCE}\)\.\n")

        
        reminder_name = context.user_data["reminder_name"]
        for time_and_date in times_and_dates:
            error = Reminder.validate_time_and_date(time_and_date, self.bot.app.user_data[update.effective_chat.id]['timezone'])
            if len(error) > 0:
                return await self.period_once_return_invalid_datetimes_error(update, context, error)
        
        reminder = ReminderOnce(reminder_name, times_and_dates)
        self.reminder_handler.add_reminder_once(reminder, update.effective_chat.id)
        
        reply_markup = self.get_to_menu_reply_markup()
        
        tz = get_formatted_user_timezone_str(update, context)
        active_message_id = self.bot.app.user_data[update.effective_chat.id].get("active_message_id")
        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=active_message_id,
            text=f"🔔 Напоминание *\'{escape_markdown_v2(reminder_name)}'*\;\n\n📅 С временами и датами\: " +
            f"*{escape_markdown_v2(', '.join(reminder.get_times_and_dates()))}, {escape_markdown_v2(tz)}*\;" +
            f"\n\n✅ Успешно добавлено\!",
            reply_markup=reply_markup,
            parse_mode="MarkdownV2"
        )
        return ConversationHandler.END
    
    async def period_once_return_invalid_datetimes_error(self, update: Update, context: ContextTypes.DEFAULT_TYPE, error: str):
        active_message_id = self.bot.app.user_data[update.effective_chat.id].get("active_message_id")
        
        keyboard = []
        keyboard.append([InlineKeyboardButton("↩️ Назад", 
                                              callback_data=f"go_back_from_{self.PERIOD_ONCE_VALIDATE_DATETIMES_CREATE_REMINDER}"),
                         InlineKeyboardButton("🚫 Отменить", callback_data="cancel_adding_reminder")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        
        user_input = ""
        if len(update.message.text) <= self.MAX_INPUT_TEXT_LENGTH:
            user_input = update.message.text
        else:
            user_input = update.message.text[:self.MAX_INPUT_TEXT_LENGTH]
        
        reminder_name = context.user_data["reminder_name"]
        
        tz = get_formatted_user_timezone_str(update, context)
        
        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=active_message_id,
            text=f"{error}🔔 Напоминание *\'{escape_markdown_v2(reminder_name)}\'*\n" +
            f"✍️ Введите список через запятую времен \(24\-часовой формат, {escape_markdown_v2(tz)}\) " +
            " и дат напоминания в формате:\n" +
            "*часы\:минуты день\.месяц\.год, часы\:минуты день\.месяц\.год, \.\.\.*\.\n" +
            "Например\:\n*20\:15 19\.10\.2025, 7\:05 7\.12\.2024*" +
            f"\n\nВаш предыдущий ввод \(нажмите на текст, чтобы скопировать\)\:\n`{escape_markdown_v2(user_input)}`",
            reply_markup=reply_markup,
            parse_mode="MarkdownV2"
        )   
        return self.PERIOD_ONCE_VALIDATE_DATETIMES_CREATE_REMINDER
    
    async def period_repeat_validate_times_and_choose_day_type(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        if update.message:
            await update.message.delete()
        
        if len(update.message.text) > self.MAX_INPUT_TEXT_LENGTH:
            return await self.period_repeat_return_invalid_times_error(update, context, "⚠️ Слишком длинный введенный текст\n")
        
        times = update.message.text.split()
        
        if len(times) > self.MAX_NUMBER_OF_TIMES_REMINDER_REPEAT:
            return await self.period_repeat_return_invalid_times_error(
                update, context, f"⚠️ Слишком много введенных времен\(больше {self.MAX_NUMBER_OF_TIMES_REMINDER_REPEAT}\)\n")
        
        for time in times:
            if not Reminder.validate_time(time):
                return await self.period_repeat_return_invalid_times_error(update, context, "⚠️ Некорректные введенные данные\n")
        
        context.user_data["reminder_times"] = times
        await self.period_repeat_choose_day_type(update, context)

        return self.PERIOD_REPEAT_CHOOSE_DAYS
    
    async def period_repeat_return_invalid_times_error(self, update: Update, context: ContextTypes.DEFAULT_TYPE, error: str):
        active_message_id = self.bot.app.user_data[update.effective_chat.id].get("active_message_id")
        
        keyboard = []
        keyboard.append([InlineKeyboardButton("↩️ Назад", callback_data=f"go_back_from_{self.PERIOD_REPEAT_VALIDATE_TIMES_AND_CHOOSE_DAY_TYPE}"),
                    InlineKeyboardButton("🚫 Отменить", callback_data="cancel_adding_reminder")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        reminder_name = context.user_data["reminder_name"]
        
        tz = get_formatted_user_timezone_str(update, context)
        
        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=active_message_id,
            text=f"{error}🔔 Напоминание *\'{escape_markdown_v2(reminder_name)}\'*\.\n" +
                f"✍️ Введите время или список времен \(24\-часовой формат, {escape_markdown_v2(tz)}\) через пробел в формате\:\n" +
                "*\'часы\:минуты часы\:минуты\.\.\.\'*\.\nНапример\:\n*18\:15 20\:15 22\:15*" +
                f"\n\nВаш предыдущий ввод \(нажмите на текст, чтобы скопировать\)\:\n`{update.message.text}`",
            reply_markup=reply_markup,
            parse_mode="MarkdownV2"
        )   
        return self.PERIOD_REPEAT_VALIDATE_TIMES_AND_CHOOSE_DAY_TYPE
    
    async def period_repeat_choose_day_type(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        if query:
            await query.answer()
        keyboard = []
        
        keyboard.append([InlineKeyboardButton("🌞 По дням недели", callback_data="period_repeat_choose_weekdays")])
        keyboard.append([InlineKeyboardButton("📅 По числам месяца", callback_data="period_repeat_choose_month_days")])
        
        keyboard.append([InlineKeyboardButton("↩️ Назад", callback_data=f"go_back_from_{self.PERIOD_REPEAT_CHOOSE_DAYS}"),
                         InlineKeyboardButton("🚫 Отменить", callback_data="cancel_adding_reminder")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        
        reminder_name = context.user_data["reminder_name"]
        
        active_message_id = self.bot.app.user_data[update.effective_chat.id].get("active_message_id")
        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=active_message_id,
            text=f"🔔 Напоминание *\'{escape_markdown_v2(reminder_name)}'*\.\n📝 Выберите тип повторяющихся напоминаний\:",
            reply_markup=reply_markup,
            parse_mode="MarkdownV2"
        )
        
        return self.PERIOD_REPEAT_CHOOSE_DAYS
    
    async def period_repeat_choose_weekdays(self, update: Update, context: ContextTypes.DEFAULT_TYPE, error: str = ""):
        query = update.callback_query
        await query.answer()
        
        keyboard = []
        for i in range(len(weekdays)):
            enabled = True
            if weekdays[i] in context.user_data:
                enabled = context.user_data[weekdays[i]]
            keyboard.append([
                InlineKeyboardButton(
                        f"{'✅' if enabled else '❌'} {weekdays[i]}",
                        callback_data=f"period_repeat_switch_weekday_{i}",
                    )
                ]
            )
        keyboard.append([InlineKeyboardButton("➕ Добавить все", callback_data="period_repeat_all_weekdays_add"),
                         InlineKeyboardButton("➖ Убрать все", callback_data="period_repeat_all_weekdays_remove")])
        keyboard.append([InlineKeyboardButton("👉 Далее", callback_data="period_repeat_create_reminder_weekdays")])
        keyboard.append([InlineKeyboardButton("↩️ Назад", callback_data=f"go_back_from_{self.PERIOD_REPEAT_CREATE_REMINDER_WEEKDAYS}"),
                         InlineKeyboardButton("🚫 Отменить", callback_data="cancel_adding_reminder")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        reminder_name = context.user_data["reminder_name"]
        
        active_message_id = self.bot.app.user_data[update.effective_chat.id].get("active_message_id")
        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=active_message_id,
            text=f"{error}🔔 Напоминание *\'{escape_markdown_v2(reminder_name)}\'*\.\n📝 Выберите дни недели напоминаний\:",
            reply_markup=reply_markup,
            parse_mode="MarkdownV2"
        )
        
        return self.PERIOD_REPEAT_CREATE_REMINDER_WEEKDAYS

    async def period_repeat_switch_weekday(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        query = update.callback_query
        await query.answer()

        day_index = int(query.data.split("_")[-1])
        weekday = weekdays[day_index]
        if weekday in context.user_data:
            context.user_data[weekday] = not context.user_data[weekday]
        else:
            context.user_data[weekday] = False

        await self.period_repeat_choose_weekdays(update, context)

    async def period_repeat_switch_all_weekdays(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        to_enable = query.data.split('_')[-1] == 'add'
        
        for i in range(len(weekdays)):
            context.user_data[weekdays[i]] = to_enable
            
        await self.period_repeat_choose_weekdays(update, context)
        
    async def period_repeat_create_reminder_weekdays(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        at_least_once_enabled = False
        for i in range(len(weekdays)):
            enabled = True
            if weekdays[i] in context.user_data:
                enabled = context.user_data[weekdays[i]]
            if enabled:
                at_least_once_enabled = True
                break
        
        if not at_least_once_enabled:
            return await self.period_repeat_choose_weekdays(update, context, f"⚠️ Нужно добавить хотя бы один день\.\n")
        
        
        reminder_name = context.user_data["reminder_name"]
        times = context.user_data["reminder_times"]
        weekdays_mask = []
        for i in range(len(weekdays)):
            enabled = True
            if weekdays[i] in context.user_data:
                enabled = context.user_data[weekdays[i]]
            weekdays_mask.append(enabled)
            context.user_data[weekdays[i]] = True
        
        
        
        reminder = ReminderRepeatWeekdays(reminder_name, times, weekdays_mask)
        
        self.reminder_handler.add_reminder_repeat_weekdays(reminder, update.effective_chat.id)
        reply_markup = self.get_to_menu_reply_markup()
        
        tz = get_formatted_user_timezone_str(update, context)
        
        enabled_weekdays = reminder.get_enabled_weekdays_short()
        await query.edit_message_text(
            f"🔔 Напоминание *\'{escape_markdown_v2(reminder_name)}\'*\;\n\n" +
            f"🕒 В *{escape_markdown_v2(', '.join(reminder.get_times()))}, {escape_markdown_v2(tz)}*\;\n\n" +
            f"🌞 Дни недели\: *{escape_markdown_v2(', '.join(enabled_weekdays))}*\; \n\n✅ Успешно добавлено\!",
            reply_markup=reply_markup,
            parse_mode="MarkdownV2"
        )

        return ConversationHandler.END
    
    async def period_repeat_choose_month_days(self, update: Update, context: ContextTypes.DEFAULT_TYPE, error: str = ""):
        query = update.callback_query
        await query.answer()
        
        row_len = 6
        keyboard: list[list] = list()
        for i in range(len(month_days) // row_len + 1):
            buttons = []
            for j in range(row_len * i, row_len * (i + 1)):
                if j >= len(month_days):
                    break
                
                enabled = False
                if month_days[j] in context.user_data:
                    enabled = context.user_data[month_days[j]]
                
                buttons.append(InlineKeyboardButton(f"{'✅' if enabled else '❌'} {month_days[j]}",
                                         callback_data=f"period_repeat_switch_month_day_{j}"))
            keyboard.append(buttons)
        keyboard[len(keyboard) - 1].append(InlineKeyboardButton("📅 Через день", callback_data="period_repeat_month_days_in_days_1"))
        keyboard.append([InlineKeyboardButton("📅 Через два дня", callback_data="period_repeat_month_days_in_days_2"),
                         InlineKeyboardButton("📅 Через три дня", callback_data="period_repeat_month_days_in_days_3")])
        keyboard.append([InlineKeyboardButton("➕ Добавить все", callback_data="period_repeat_all_month_days_add"),
                         InlineKeyboardButton("➖ Убрать все", callback_data="period_repeat_all_month_days_remove")])
        keyboard.append([InlineKeyboardButton("👉 Далее", callback_data="period_repeat_validate_month_days_and_choose_months")])
        keyboard.append([InlineKeyboardButton("↩️ Назад", callback_data=f"go_back_from_{self.PERIOD_REPEAT_VALIDATE_MONTH_DAYS_AND_CHOOSE_MONTHS}"),
                         InlineKeyboardButton("🚫 Отменить", callback_data="cancel_adding_reminder")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        reminder_name = context.user_data["reminder_name"]
        active_message_id = self.bot.app.user_data[update.effective_chat.id].get("active_message_id")
        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=active_message_id,
            text=f"{error}🔔 Напоминание *\'{escape_markdown_v2(reminder_name)}\'*\.\n📝 Выберите числа месяца напоминаний\:",
            reply_markup=reply_markup,
            parse_mode="MarkdownV2"
        )
        
        return self.PERIOD_REPEAT_VALIDATE_MONTH_DAYS_AND_CHOOSE_MONTHS
        
    async def period_repeat_add_month_days_in_intervals(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        interval = int(query.data.split("_")[-1]) + 1
        for i in range(len(month_days)):
            context.user_data[month_days[i]] = (i % interval == 0)

        await self.period_repeat_choose_month_days(update, context)
    
    async def period_repeat_switch_month_day(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        query = update.callback_query
        await query.answer()

        day_index = int(query.data.split("_")[-1])
        month_day = month_days[day_index]
        if month_day in context.user_data:
            context.user_data[month_day] = not context.user_data[month_day]
        else:
            context.user_data[month_day] = True

        await self.period_repeat_choose_month_days(update, context)

    async def period_repeat_switch_all_month_days(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        to_enable = query.data.split('_')[-1] == 'add'
        
        for i in range(len(month_days)):
            context.user_data[month_days[i]] = to_enable
            
        await self.period_repeat_choose_month_days(update, context)
    
    async def period_repeat_validate_month_days_and_choose_months(self, update: Update, context: ContextTypes.DEFAULT_TYPE, error: str = ""):
        query = update.callback_query
        await query.answer()
        
        at_least_once_enabled = False
        for i in range(len(month_days)):
            enabled = False
            if month_days[i] in context.user_data:
                enabled = context.user_data[month_days[i]]
            if enabled:
                at_least_once_enabled = True
                break
        
        if not at_least_once_enabled:
            return await self.period_repeat_choose_month_days(update, context, f"⚠️ Нужно добавить хотя бы один день\.\n")
            
        
        keyboard = []
        for i in range(len(months)):
            enabled = True
            if months[i] in context.user_data:
                enabled = context.user_data[months[i]]
            keyboard.append([
                InlineKeyboardButton(
                        f"{'✅' if enabled else '❌'} {months[i]}",
                        callback_data=f"period_repeat_switch_month_{i}",
                    )
                ]
            )
        keyboard.append([InlineKeyboardButton("➕ Добавить все", callback_data="period_repeat_all_months_add"),
                         InlineKeyboardButton("➖ Убрать все", callback_data="period_repeat_all_months_remove")])
        keyboard.append([InlineKeyboardButton("👉 Далее", callback_data="period_repeat_create_reminder_month_days")])
        keyboard.append([InlineKeyboardButton("↩️ Назад", callback_data=f"go_back_from_{self.PERIOD_REPEAT_CREATE_REMINDER_MONTH_DAYS}"),
                         InlineKeyboardButton("🚫 Отменить", callback_data="cancel_adding_reminder")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        
        reminder_name = context.user_data["reminder_name"]
        
        active_message_id = self.bot.app.user_data[update.effective_chat.id].get("active_message_id")
        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=active_message_id,
            text=f"{error}🔔 Напоминание *\'{escape_markdown_v2(reminder_name)}\'*\.\n📝 Выберите месяцы напоминаний\:",
            reply_markup=reply_markup,
            parse_mode="MarkdownV2"
        )
        
        return self.PERIOD_REPEAT_CREATE_REMINDER_MONTH_DAYS
    
    async def period_repeat_switch_month(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        query = update.callback_query
        await query.answer()

        month_index = int(query.data.split("_")[-1])
        month = months[month_index]
        if month in context.user_data:
            context.user_data[month] = not context.user_data[month]
        else:
            context.user_data[month] = False

        await self.period_repeat_validate_month_days_and_choose_months(update, context)

    async def period_repeat_switch_all_months(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        to_enable = query.data.split('_')[-1] == 'add'
        
        for i in range(len(months)):
            context.user_data[months[i]] = to_enable
            
        await self.period_repeat_validate_month_days_and_choose_months(update, context)
        
    async def period_repeat_create_reminder_month_days(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        at_least_once_enabled = False
        for i in range(len(months)):
            enabled = True
            if months[i] in context.user_data:
                enabled = context.user_data[months[i]]
            if enabled:
                at_least_once_enabled = True
                break
        
        if not at_least_once_enabled:
            return await self.period_repeat_validate_month_days_and_choose_months(update, context, f"⚠️ Нужно добавить хотя бы один месяц\.\n")
        
        
        reminder_name = context.user_data["reminder_name"]
        times = context.user_data["reminder_times"]
        month_days_mask = []
        for i in range(len(month_days)):
            enabled = False
            if month_days[i] in context.user_data:
                enabled = context.user_data[month_days[i]]
            month_days_mask.append(enabled)
            context.user_data[month_days[i]] = False
            
        months_mask = []
        for i in range(len(months)):
            enabled = True
            if months[i] in context.user_data:
                enabled = context.user_data[months[i]]
            months_mask.append(enabled)
            context.user_data[months[i]] = True
        
        reminder = ReminderRepeatMonthDays(reminder_name, times, month_days_mask, months_mask)
        
        self.reminder_handler.add_reminder_repeat_month_days(reminder, update.effective_chat.id)
        reply_markup = self.get_to_menu_reply_markup()
        
        tz = get_formatted_user_timezone_str(update, context)
        
        enabled_month_days = reminder.get_enabled_month_days()
        enabled_months = reminder.get_enabled_months()
        await query.edit_message_text(
            f"🔔 Напоминание *\'{escape_markdown_v2(reminder_name)}\'*\;" +
            f"\n\n🕒 В *{', '.join(reminder.get_times())}, {escape_markdown_v2(tz)}*\;\n\n" +
            f"📅 Числа\: *{', '.join(map(str, enabled_month_days))}*\;\n\n" +
            f"🌙 Месяцы\: *{', '.join(enabled_months)}*\;\n\n✅ Успешно добавлено\!",
            reply_markup=reply_markup,
            parse_mode="MarkdownV2"
        )

        return ConversationHandler.END
    
    async def go_to_previous_state(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        cur_state = int(query.data.split("_")[-1])
        match cur_state:
            case self.WRITE_PERIOD_TIMES:
                return await self.write_name(update, context)
            case self.PERIOD_ONCE_VALIDATE_DATETIMES_CREATE_REMINDER:
                return await self.save_name_and_choose_period_type(update, context)
            case self.PERIOD_REPEAT_VALIDATE_TIMES_AND_CHOOSE_DAY_TYPE:
                return await self.save_name_and_choose_period_type(update, context)
            case self.PERIOD_REPEAT_CHOOSE_DAYS:
                return await self.period_repeat_write_times(update, context)
            case self.PERIOD_REPEAT_VALIDATE_MONTH_DAYS_AND_CHOOSE_MONTHS:
                return await self.period_repeat_choose_day_type(update, context)
            case self.PERIOD_REPEAT_CREATE_REMINDER_WEEKDAYS:
                return await self.period_repeat_choose_day_type(update, context)
            case self.PERIOD_REPEAT_CREATE_REMINDER_MONTH_DAYS:
                return await self.period_repeat_choose_month_days(update, context)
    
    async def cancel_adding_reminder(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        query = update.callback_query
        await query.answer()

        reply_markup = self.get_to_menu_reply_markup()
        
        await query.edit_message_text(
            "🔕 Добавление напоминания отменено.", reply_markup=reply_markup
        )
        
        return ConversationHandler.END
    
    async def cancel_adding_reminder_through_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await self.bot.start(update, context)
        return ConversationHandler.END
    
    def get_to_menu_reply_markup(self):
        keyboard = []
        keyboard.append([InlineKeyboardButton("🏠 В меню", callback_data=TO_REMINDER_MENU)])
        return InlineKeyboardMarkup(keyboard)