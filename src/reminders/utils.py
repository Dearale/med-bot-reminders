import calendar
from datetime import datetime, timedelta
from config import configure_locale
import re

configure_locale()
weekdays = list(calendar.day_name)
short_weekdays = [(datetime(2023, 1, 2) + timedelta(days=i)).strftime("%a") for i in range(7)]
weekdays_nums = list(range(7))
weekdays_eng = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
month_days = list(range(1, 32))
months = [
    "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"
]
months_short = ["Янв", "Фев", "Мар", "Апр", "Май", "Июн", "Июл", "Авг", "Сен", "Окт", "Ноя", "Дек"]
months_nums = list(range(1, 13))

def escape_markdown_v2(text):
    # Экранируем все специальные символы для MarkdownV2
    return re.sub(r'([_*\[\]()~`>#+\-=|{}.!])', r'\\\1', text)