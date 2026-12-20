from datetime import date

import pytest

from app.domain.dates import payment_date


def test_payment_date_uses_month_after_start_and_clamps_day() -> None:
    assert payment_date(date(2026, 1, 10), 1, 15) == date(2026, 2, 15)
    assert payment_date(date(2026, 1, 31), 1, 31) == date(2026, 2, 28)
    assert payment_date(date(2024, 1, 31), 1, 31) == date(2024, 2, 29)
    assert payment_date(date(2026, 1, 31), 2, 31) == date(2026, 3, 31)


def test_payment_date_rolls_over_year() -> None:
    assert payment_date(date(2026, 11, 15), 2, 15) == date(2027, 1, 15)


@pytest.mark.parametrize("day", [0, 32])
def test_payment_date_rejects_invalid_day(day: int) -> None:
    with pytest.raises(ValueError):
        payment_date(date(2026, 1, 1), 1, day)
