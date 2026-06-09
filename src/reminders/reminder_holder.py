from reminders.reminder import ReminderOnce, ReminderRepeatWeekdays, ReminderRepeatMonthDays

reminders_once_full: dict[int, dict[int, ReminderOnce]] = dict()
reminders_repeat_weekdays_full: dict[int, dict[int, ReminderOnce]] = dict()
reminders_repeat_month_days_full: dict[int, dict[int, ReminderOnce]] = dict()


def get_reminders_once(chat_id: int) -> dict[int, ReminderOnce]:
    if not chat_id in reminders_once_full:
        return {}
    else:
        return reminders_once_full[chat_id]


def get_reminders_repeat_weekdays(chat_id: int) -> dict[int, ReminderRepeatWeekdays]:
    if not chat_id in reminders_repeat_weekdays_full:
        return {}
    else:
        return reminders_repeat_weekdays_full[chat_id]


def get_reminders_repeat_month_days(chat_id: int) -> dict[int, ReminderRepeatMonthDays]:
    if not chat_id in reminders_repeat_month_days_full:
        return {}
    else:
        return reminders_repeat_month_days_full[chat_id]


def get_ordered_list_by_key(d: dict[int, ReminderOnce]):
    return sorted(list(d.keys()))