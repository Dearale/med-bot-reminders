from datetime import datetime, timedelta
from reminders.utils import weekdays, short_weekdays, month_days, months, months_short, escape_markdown_v2
import pytz

class Reminder:
    id: int
    name: str
    enabled: bool
    
    MAX_ALLOWED_YEARS_FROM_NOW_FOR_DATE = 3
    
    datetime_pattern = "%H:%M %d.%m.%Y"
    time_pattern = "%H:%M"
    
    def __init__(self, name: str):
        self.name = name
        self.enabled = True
        
    @staticmethod
    def validate_time_and_date(time_and_date: str, tz: str):
        return Reminder._validate_datetime(time_and_date, Reminder.datetime_pattern, tz)
    
    @staticmethod
    def validate_time(time: str):
        try:
            datetime.strptime(time, Reminder.time_pattern)
            return True
        except ValueError:
            return False
    
    @staticmethod
    def _validate_datetime(datetime_str: str, pattern: str, tz: str) -> str:
        try:
            now_in_tz = datetime.now(pytz.timezone(tz))
            converted_datetime = datetime.strptime(datetime_str, pattern)
            converted_datetime = pytz.timezone(tz).localize(converted_datetime)
            max_allowed = now_in_tz + timedelta(days=365 * Reminder.MAX_ALLOWED_YEARS_FROM_NOW_FOR_DATE)
            if converted_datetime <= now_in_tz:
                return "⚠️ Одна из введенных Вами дат уже прошла\.\n"
            if converted_datetime > max_allowed:
                return (f"⚠️ Одна из введенных Вами дат находится слишком далеко в будущем \(позже, " + 
                        f"чем через {Reminder.MAX_ALLOWED_YEARS_FROM_NOW_FOR_DATE} года\)\.\n")
            return ""
        except ValueError:
            return "⚠️ Некорректные введенные данные\.\n"
    
    @staticmethod
    def format_valid_time(time_str: str):
        hours, minutes = time_str.split(":")
        formatted_time = f"{hours.zfill(2)}:{minutes.zfill(2)}"
        return formatted_time
    
    @staticmethod
    def format_valid_date_time(datetime_str: str):
        my_datetime = datetime.strptime(datetime_str, Reminder.datetime_pattern)
        return my_datetime.strftime(Reminder.datetime_pattern)
    
    def __str__(self):
        return f"🔔 Имя напоминания\: *\'{escape_markdown_v2(self.name)}\'*\;"

class ReminderOnce(Reminder):
    times_and_dates: list[str] = list()
    
    def __init__(self, name: str, times_and_dates: list[str]):
        super().__init__(name)
        
        for i in range(len(times_and_dates)):
            formatted_time_and_date = Reminder.format_valid_date_time(times_and_dates[i])
            times_and_dates[i] = formatted_time_and_date
        
        self.times_and_dates = times_and_dates
    
    def get_times_and_dates(self) -> list:
        return self.times_and_dates
    
    def get_datetimes_from_times_and_dates(self, tz: str) -> list[datetime]:
        output = []
        for el in self.times_and_dates:
            output.append(pytz.timezone(tz).localize(datetime.strptime(el, Reminder.datetime_pattern)))
        return output
    
    def __str__(self):
        return super().__str__() + f"\n\n🕒 Времена и даты\: *{escape_markdown_v2(', '.join(self.times_and_dates))}*\;"
    
    def is_completed(self, tz: str) -> bool:
        datetimes = self.get_datetimes_from_times_and_dates(tz)
        for el in datetimes:
            if el >= datetime.now(pytz.timezone(tz)):
                return False
        
        return True
        

class ReminderRepeat(Reminder):
    def __init__(self, name: str, times: list):
        super().__init__(name)
        self.times: list[str] = []
        for i in range(len(times)):
            times[i] = Reminder.format_valid_time(times[i])
        
        times_set = set()
        times_set.update(times)
        for el in sorted(times_set):
            self.times.append(el)
    
    def get_times(self) -> list[str]:
        return self.times
    
    def get_values_by_mask(self, src: list, mask: list):
        output = []
        for i in range(len(src)):
            if mask[i]:
                output.append(src[i])
        return output
    
    def __str__(self):
        return super().__str__() + f"\n\n🕒 Время\: {escape_markdown_v2(', '.join(self.times))}\;"

class ReminderRepeatWeekdays(ReminderRepeat):
    def __init__(self, name: str, times: list, weekdays_mask: list):
        super().__init__(name, times)
        self.weekdays_mask = weekdays_mask
    
    def get_enabled_weekdays(self):
        return self.get_weekdays_by_mask_from(weekdays)

    def get_enabled_weekdays_short(self):
        return self.get_weekdays_by_mask_from(short_weekdays)
    
    def get_weekdays_by_mask_from(self, weekdays: list):
        output = []
        for i in range(len(weekdays)):
            if self.weekdays_mask[i]:
                output.append(weekdays[i])
        return output
    
    def __str__(self):
        return super().__str__() + f"\n\n🌞 Дни недели\: {escape_markdown_v2(', '.join(self.get_enabled_weekdays()))}\;"
    
class ReminderRepeatMonthDays(ReminderRepeat):
    def __init__(self, name: str, times: list, month_days_mask: list, months_mask: list):
        super().__init__(name, times)
        self.month_days_mask = month_days_mask
        self.months_mask = months_mask
    
    def get_enabled_month_days(self):
        return self.get_values_by_mask(month_days, self.month_days_mask)
    
    def get_enabled_months(self):
        return self.get_values_by_mask(months, self.months_mask)
    
    def get_enabled_months_short(self):
        return self.get_values_by_mask(months_short, self.months_mask)
    
    def __str__(self):
        return (super().__str__() + 
                f"\n\n📅 Числа месяца\: {escape_markdown_v2(', '.join(map(str, self.get_enabled_month_days())))}\;" +
                f"\n\n🌙 Месяцы\: {escape_markdown_v2(', '.join(self.get_enabled_months()))}\;")
