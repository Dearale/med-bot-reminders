from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger
from reminders.reminder import ReminderOnce, ReminderRepeatWeekdays, ReminderRepeatMonthDays
from reminders.reminder_holder import get_reminders_once, get_reminders_repeat_weekdays, get_reminders_repeat_month_days
from telegram import Update, Bot, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackQueryHandler
from reminders.utils import months_nums, month_days, weekdays_eng
from reminders.reminder_set_timezone import get_user_timezone
import pytz

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from main import MyBot
    from reminders.reminder_handler import ReminderHandler

class ReminderScheduler:
    def __init__(self, bot: 'MyBot', reminder_handler: 'ReminderHandler'):
        self.bot = bot
        self.reminder_handler = reminder_handler
        self._on_reminder_once_completed_handlers = []
        
        self.scheduler = AsyncIOScheduler()
        self.scheduler.start()
        bot.app.add_handler(CallbackQueryHandler(self.delete_reminder_message, pattern="^delete_reminder_message$"))
    
    def add_on_reminder_once_completed_handler(self, handler):
        self._on_reminder_once_completed_handlers.append(handler)
    
    async def delete_reminder_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        await query.message.delete()

    async def send_reminder_once(self, chat_id: int, reminder_id: int):
        reminders_once = get_reminders_once(chat_id)
        if reminders_once[reminder_id].enabled:
            keyboard = []
            keyboard.append([InlineKeyboardButton("🔒 Закрыть", callback_data=f"delete_reminder_message"),])
            reply_markup = InlineKeyboardMarkup(keyboard)
            await self.bot.app.bot.send_message(
                chat_id=chat_id,
                text=f"🔔 Напоминание:\n{reminders_once[reminder_id].name}",
                reply_markup=reply_markup
        )
        tz = get_user_timezone(self.bot, chat_id)
            
        if reminders_once[reminder_id].is_completed(tz):
            self.reminder_handler.delete_reminder_from_database(reminder_id, get_reminders_once(chat_id))
            for handler in self._on_reminder_once_completed_handlers:
                await handler(chat_id)

    def add_reminder_once_to_schedule(self, reminder: ReminderOnce, chat_id: int):
        tz = get_user_timezone(self.bot, chat_id)
        datetimes = reminder.get_datetimes_from_times_and_dates(tz)
        
        for i in range(len(datetimes)):
            datetime = datetimes[i]
            self.scheduler.add_job(
                self.send_reminder_once,
                DateTrigger(run_date=datetime),
                id=f"{str(chat_id)}_once_{str(reminder.id)}_{str(i)}",
                args=[chat_id, reminder.id]
            )
        

    def delete_reminder_once_from_schedule(self, reminder: ReminderOnce, chat_id: int):
        for i in range(len(reminder.times_and_dates)):
            job_id = f"{str(chat_id)}_once_{str(reminder.id)}_{str(i)}"
            if self.scheduler.get_job(job_id):
                self.scheduler.remove_job(job_id)

    def set_active_reminder_once_in_schedule(self, reminder: ReminderOnce, to_enable: bool, chat_id: int):
        # Не останавливаем, так как нужно знать, когда все даты разового напоминания пройдут
        return



    async def send_reminder_repeat_weekdays(self, chat_id: int, reminder_id: int):
        reminders_repeat_weekdays = get_reminders_repeat_weekdays(chat_id)
        keyboard = []
        keyboard.append([InlineKeyboardButton("🔒 Закрыть", callback_data=f"delete_reminder_message"),])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.bot.app.bot.send_message(
            chat_id=chat_id,
            text=f"🔔 Напоминание:\n{reminders_repeat_weekdays[reminder_id].name}",
            reply_markup=reply_markup
        )
        self.reminder_handler.delete_reminder_from_database(reminder_id, get_reminders_repeat_weekdays(chat_id))
        

    def add_reminder_repeat_weekdays_to_schedule(self, reminder: ReminderRepeatWeekdays, chat_id: int):
        tz = get_user_timezone(self.bot, chat_id)
        times = reminder.get_times()
        for i in range(len(times)):
            hour, minute = times[i].split(':')
            weekdays = ','.join(reminder.get_values_by_mask(weekdays_eng, reminder.weekdays_mask))
            self.scheduler.add_job(
                self.send_reminder_repeat_weekdays,
                trigger=CronTrigger(day_of_week=weekdays, hour=hour, minute=minute, timezone=pytz.timezone(tz)),
                id=f"{str(chat_id)}_repeat_weekdays_{str(reminder.id)}_{str(i)}",
                args=[chat_id, reminder.id]
            )

    def delete_reminder_repeat_weekdays_from_schedule(self, reminder: ReminderRepeatWeekdays, chat_id: int):
        times = reminder.get_times()
        for i in range(len(times)):
            self.scheduler.remove_job(f"{str(chat_id)}_repeat_weekdays_{str(reminder.id)}_{str(i)}")

    def set_active_reminder_repeat_weekdays_in_schedule(self, reminder: ReminderRepeatWeekdays, to_enable: bool, chat_id: int):
        times = reminder.get_times()
        if to_enable:
            for i in range(len(times)):
                self.scheduler.resume_job(f"{str(chat_id)}_repeat_weekdays_{str(reminder.id)}_{str(i)}")
        else:
            for i in range(len(times)):
                self.scheduler.pause_job(f"{str(chat_id)}_repeat_weekdays_{str(reminder.id)}_{str(i)}")



    async def send_reminder_repeat_month_days(self, chat_id: int, reminder_id: int):
        reminders_repeat_month_days = get_reminders_repeat_month_days(chat_id)
        keyboard = []
        keyboard.append([InlineKeyboardButton("🔒 Закрыть", callback_data=f"delete_reminder_message"),])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.bot.app.bot.send_message(
            chat_id=chat_id,
            text=f"🔔 Напоминание:\n{reminders_repeat_month_days[reminder_id].name}",
            reply_markup=reply_markup
        )
        self.reminder_handler.delete_reminder_from_database(reminder_id, get_reminders_repeat_month_days(chat_id))
        

    def add_reminder_repeat_month_days_to_schedule(self, reminder: ReminderRepeatMonthDays, chat_id: int):
        tz = get_user_timezone(self.bot, chat_id)
        times = reminder.get_times()
        for i in range(len(times)):
            hour, minute = times[i].split(':')
            days = ','.join(map(str, reminder.get_values_by_mask(month_days, reminder.month_days_mask))) + ',last'
            months = ','.join(map(str, reminder.get_values_by_mask(months_nums, reminder.months_mask)))
            self.scheduler.add_job(
                self.send_reminder_repeat_month_days,
                trigger=CronTrigger(month=months, day=days, hour=hour, minute=minute, timezone=pytz.timezone(tz)),
                id=f"{str(chat_id)}_repeat_month_days_{str(reminder.id)}_{str(i)}",
                args=[chat_id, reminder.id]
            )

    def delete_reminder_repeat_month_days_from_schedule(self, reminder: ReminderRepeatMonthDays, chat_id: int):
        times = reminder.get_times()
        for i in range(len(times)):
            self.scheduler.remove_job(f"{str(chat_id)}_repeat_month_days_{str(reminder.id)}_{str(i)}")

    def set_active_reminder_repeat_month_days_in_schedule(self, reminder: ReminderRepeatMonthDays, to_enable: bool, chat_id: int):
        times = reminder.get_times()
        if to_enable:
            for i in range(len(times)):
                self.scheduler.resume_job(f"{str(chat_id)}_repeat_month_days_{str(reminder.id)}_{str(i)}")
        else:
            for i in range(len(times)):
                self.scheduler.pause_job(f"{str(chat_id)}_repeat_month_days_{str(reminder.id)}_{str(i)}")
    
    def recreate_all_jobs_with_new_timezone(self, chat_id: int):
        reminders_once = get_reminders_once(chat_id)
        for el in reminders_once.values():
            self.delete_reminder_once_from_schedule(el, chat_id)
            self.add_reminder_once_to_schedule(el, chat_id)
        
        reminders_repeat_weekdays = get_reminders_repeat_weekdays(chat_id)
        for el in reminders_repeat_weekdays.values():
            self.delete_reminder_repeat_weekdays_from_schedule(el, chat_id)
            self.add_reminder_repeat_weekdays_to_schedule(el, chat_id)
        
        reminders_repeat_month_days = get_reminders_repeat_month_days(chat_id)
        for el in reminders_repeat_month_days.values():
            self.delete_reminder_repeat_month_days_from_schedule(el, chat_id)
            self.add_reminder_repeat_month_days_to_schedule(el, chat_id)
        




