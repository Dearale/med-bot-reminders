from reminders.reminder import Reminder, ReminderOnce, ReminderRepeatWeekdays, ReminderRepeatMonthDays
from reminders.reminder_holder import *
from reminders.reminder_scheduler import ReminderScheduler

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from main import MyBot

class ReminderHandler:
    def __init__(self, bot: 'MyBot'):
        self.reminder_scheduler = ReminderScheduler(bot, self)
        
    def toggle_reminder_once(self, chat_id: int, reminder_id: int):
        reminders_once = get_reminders_once(chat_id)
        self.toggle_reminder(reminder_id, reminders_once)
        self.reminder_scheduler.set_active_reminder_once_in_schedule(reminders_once[reminder_id],
                                                                     reminders_once[reminder_id].enabled,
                                                                     chat_id)
        
    def toggle_reminder_repeat_weekdays(self, chat_id: int, reminder_id: int):
        reminders_repeat_weekdays = get_reminders_repeat_weekdays(chat_id)
        self.toggle_reminder(reminder_id, reminders_repeat_weekdays)
        self.reminder_scheduler.set_active_reminder_repeat_weekdays_in_schedule(reminders_repeat_weekdays[reminder_id],
                                                                                reminders_repeat_weekdays[reminder_id].enabled,
                                                                                chat_id)

    def toggle_reminder_repeat_month_days(self, chat_id: int, reminder_id: int):
        reminders_repeat_month_days = get_reminders_repeat_month_days(chat_id)
        self.toggle_reminder(reminder_id, get_reminders_repeat_month_days(chat_id))
        self.reminder_scheduler.set_active_reminder_repeat_month_days_in_schedule(reminders_repeat_month_days[reminder_id],
                                                                                  reminders_repeat_month_days[reminder_id].enabled,
                                                                                  chat_id)

    def toggle_reminder(self, reminder_id, reminder_dict: dict[int, Reminder]):
        if reminder_id in reminder_dict:
            reminder_dict[reminder_id].enabled = not reminder_dict[reminder_id].enabled
            
    

    def delete_reminder_once(self, chat_id: int, reminder_id: int):
        reminders_once = get_reminders_once(chat_id)
        self.reminder_scheduler.delete_reminder_once_from_schedule(reminders_once[reminder_id], chat_id)
        self.delete_reminder_from_database(reminder_id, reminders_once)
        
    def delete_reminder_repeat_weekdays(self, chat_id: int, reminder_id: int):
        reminders_repeat_weekdays = get_reminders_repeat_weekdays(chat_id)
        self.reminder_scheduler.delete_reminder_repeat_weekdays_from_schedule(reminders_repeat_weekdays[reminder_id], chat_id)
        self.delete_reminder_from_database(reminder_id, reminders_repeat_weekdays)
        
    def delete_reminder_repeat_month_days(self, chat_id: int, reminder_id: int):
        reminders_repeat_month_days = get_reminders_repeat_month_days(chat_id)
        self.reminder_scheduler.delete_reminder_repeat_month_days_from_schedule(reminders_repeat_month_days[reminder_id], chat_id)
        self.delete_reminder_from_database(reminder_id, reminders_repeat_month_days)
        

    def delete_reminder_from_database(self, reminder_id, reminder_dict: dict[int, Reminder]):
        if reminder_id in reminder_dict:
            del reminder_dict[reminder_id]



    def add_reminder_once(self, reminder: ReminderOnce, chat_id: int):
        self.add_reminder_to_dict(reminder, reminders_once_full, chat_id)
        self.reminder_scheduler.add_reminder_once_to_schedule(reminder, chat_id)

    def add_reminder_repeat_weekdays(self, reminder: ReminderRepeatWeekdays, chat_id: int):
        self.add_reminder_to_dict(reminder, reminders_repeat_weekdays_full, chat_id)
        self.reminder_scheduler.add_reminder_repeat_weekdays_to_schedule(reminder, chat_id)
        

    def add_reminder_repeat_month_days(self, reminder: ReminderRepeatMonthDays, chat_id: int):
        self.add_reminder_to_dict(reminder, reminders_repeat_month_days_full, chat_id)
        self.reminder_scheduler.add_reminder_repeat_month_days_to_schedule(reminder, chat_id)
        

    def add_reminder_to_dict(self, reminder: Reminder, d: dict, chat_id: int):
        if not chat_id in d:
            d[chat_id] = dict()
        d = d[chat_id]
        next_id = max(d) + 1 if len(d) > 0 else 0
        reminder.id = next_id
        d[next_id] = reminder