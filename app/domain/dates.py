import calendar
from datetime import date


def payment_date(start_date: date, payment_number: int, payment_day: int) -> date:
    if payment_number <= 0:
        raise ValueError("payment_number must be positive")
    if not 1 <= payment_day <= 31:
        raise ValueError("payment_day must be between 1 and 31")

    month_index = start_date.month - 1 + payment_number
    year = start_date.year + month_index // 12
    month = month_index % 12 + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(payment_day, last_day))
