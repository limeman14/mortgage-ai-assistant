from datetime import date

import pytest

from app.domain.calculator import annuity_payment, build_schedule
from app.domain.models import (
    EarlyRepayment,
    EarlyRepaymentMode,
    LoanTerms,
    PaymentDateChange,
)


def make_loan(
    amount: int = 100_000,
    rate_bp: int = 1200,
    term_months: int = 12,
    start_date: date = date(2026, 1, 15),
    payment_day: int = 15,
) -> LoanTerms:
    return LoanTerms(
        loan_amount_minimal_units=amount,
        rate_bp=rate_bp,
        term_months=term_months,
        start_date=start_date,
        payment_day=payment_day,
    )


def test_annuity_payment_uses_integer_rounding() -> None:
    payment = annuity_payment(100_000, 1200, 12)

    assert payment == 8_885
    assert type(payment) is int


def test_annuity_payment_for_zero_rate() -> None:
    assert annuity_payment(200_000_000, 0, 24) == 8_333_333


def test_build_schedule_returns_annuity_schedule() -> None:
    loan = make_loan()

    schedule = build_schedule(loan)

    assert len(schedule) == 12
    assert schedule[0].payment_number == 1
    assert schedule[0].payment_date == date(2026, 2, 15)
    assert schedule[0].payment_minimal_units == 8_885
    assert schedule[0].interest_minimal_units == 1_000
    assert schedule[0].principal_minimal_units == 7_885
    assert schedule[0].early_repayment_minimal_units == 0
    assert schedule[0].balance_minimal_units == 92_115
    assert schedule[-1].balance_minimal_units == 0
    assert sum(row.principal_minimal_units for row in schedule) == loan.loan_amount_minimal_units
    assert all(
        row.payment_minimal_units
        == row.interest_minimal_units + row.principal_minimal_units
        for row in schedule
    )
    assert all(
        type(value) is int
        for row in schedule
        for value in (
            row.payment_minimal_units,
            row.interest_minimal_units,
            row.principal_minimal_units,
            row.early_repayment_minimal_units,
            row.balance_minimal_units,
        )
    )


def test_build_schedule_with_zero_rate_closes_exactly_on_last_payment() -> None:
    loan = make_loan(amount=200_000_000, rate_bp=0, term_months=24, payment_day=5)

    schedule = build_schedule(loan)

    assert len(schedule) == 24
    assert schedule[0].payment_minimal_units == 8_333_333
    assert schedule[0].interest_minimal_units == 0
    assert all(row.interest_minimal_units == 0 for row in schedule)
    assert schedule[-1].balance_minimal_units == 0
    assert sum(row.principal_minimal_units for row in schedule) == loan.loan_amount_minimal_units


def test_early_repayment_reduces_term() -> None:
    loan = make_loan(amount=300_000_000, rate_bp=1200, term_months=120)
    base_schedule = build_schedule(loan)
    base_payment = base_schedule[0].payment_minimal_units
    early = EarlyRepayment(
        payment_number=12,
        amount_minimal_units=50_000_000,
        mode=EarlyRepaymentMode.REDUCE_TERM,
    )

    schedule = build_schedule(loan, early_repayments=[early])

    assert len(schedule) < len(base_schedule)
    assert schedule[11].payment_minimal_units == base_payment
    assert schedule[11].early_repayment_minimal_units == 50_000_000
    assert schedule[11].balance_minimal_units < base_schedule[11].balance_minimal_units
    assert schedule[-1].balance_minimal_units == 0
    assert all(row.payment_minimal_units == base_payment for row in schedule[12:-1])
    assert (
        sum(row.principal_minimal_units for row in schedule)
        + sum(row.early_repayment_minimal_units for row in schedule)
        == loan.loan_amount_minimal_units
    )


def test_early_repayment_reduces_payment_and_keeps_term() -> None:
    loan = make_loan(amount=300_000_000, rate_bp=1200, term_months=120)
    base_schedule = build_schedule(loan)
    base_payment = base_schedule[0].payment_minimal_units
    early = EarlyRepayment(
        payment_number=12,
        amount_minimal_units=50_000_000,
        mode=EarlyRepaymentMode.REDUCE_PAYMENT,
    )

    schedule = build_schedule(loan, early_repayments=[early])

    assert len(schedule) == len(base_schedule)
    assert schedule[11].payment_minimal_units == base_payment
    assert schedule[11].early_repayment_minimal_units == 50_000_000
    assert schedule[12].payment_minimal_units < base_payment
    assert schedule[-1].balance_minimal_units == 0
    assert (
        sum(row.principal_minimal_units for row in schedule)
        + sum(row.early_repayment_minimal_units for row in schedule)
        == loan.loan_amount_minimal_units
    )


def test_two_early_repayments_can_combine_modes() -> None:
    loan = make_loan(amount=300_000_000, rate_bp=1200, term_months=120)
    base_schedule = build_schedule(loan)
    early = [
        EarlyRepayment(
            payment_number=12,
            amount_minimal_units=20_000_000,
            mode=EarlyRepaymentMode.REDUCE_TERM,
        ),
        EarlyRepayment(
            payment_number=24,
            amount_minimal_units=30_000_000,
            mode=EarlyRepaymentMode.REDUCE_PAYMENT,
        ),
    ]

    schedule = build_schedule(loan, early_repayments=early)

    assert len(schedule) < len(base_schedule)
    assert schedule[11].early_repayment_minimal_units == 20_000_000
    assert schedule[23].early_repayment_minimal_units == 30_000_000
    assert schedule[24].payment_minimal_units < schedule[23].payment_minimal_units
    assert schedule[-1].balance_minimal_units == 0
    assert (
        sum(row.principal_minimal_units for row in schedule)
        + sum(row.early_repayment_minimal_units for row in schedule)
        == loan.loan_amount_minimal_units
    )


def test_payment_date_change_shifts_current_and_following_dates() -> None:
    loan = make_loan(start_date=date(2026, 1, 10), payment_day=10)
    base_schedule = build_schedule(loan)
    change = PaymentDateChange(payment_number=3, payment_day=31)

    schedule = build_schedule(loan, date_changes=[change])

    assert schedule[0].payment_date == date(2026, 2, 10)
    assert schedule[1].payment_date == date(2026, 3, 10)
    assert schedule[2].payment_date == date(2026, 4, 30)
    assert schedule[3].payment_date == date(2026, 5, 31)
    assert schedule[4].payment_date == date(2026, 6, 30)
    assert len(schedule) == len(base_schedule)
    assert [
        (row.payment_minimal_units, row.interest_minimal_units, row.principal_minimal_units)
        for row in schedule
    ] == [
        (row.payment_minimal_units, row.interest_minimal_units, row.principal_minimal_units)
        for row in base_schedule
    ]


def test_combined_date_change_and_early_repayment() -> None:
    loan = make_loan(amount=300_000_000, rate_bp=1200, term_months=120, payment_day=10)
    early = EarlyRepayment(
        payment_number=12,
        amount_minimal_units=50_000_000,
        mode=EarlyRepaymentMode.REDUCE_TERM,
    )
    change = PaymentDateChange(payment_number=13, payment_day=20)

    schedule = build_schedule(loan, early_repayments=[early], date_changes=[change])

    assert schedule[11].payment_date == date(2027, 1, 10)
    assert schedule[12].payment_date == date(2027, 2, 20)
    assert schedule[12].payment_date.day == 20
    assert schedule[-1].balance_minimal_units == 0


@pytest.mark.parametrize(
    ("amount", "rate_bp", "term_months", "payment_day"),
    [
        (0, 1200, 12, 15),
        (100_000, -1, 12, 15),
        (100_000, 1200, 0, 15),
        (100_000, 1200, 12, 0),
        (100_000, 1200, 12, 32),
    ],
)
def test_build_schedule_rejects_invalid_loan(
    amount: int,
    rate_bp: int,
    term_months: int,
    payment_day: int,
) -> None:
    loan = make_loan(
        amount=amount,
        rate_bp=rate_bp,
        term_months=term_months,
        payment_day=payment_day,
    )

    with pytest.raises(ValueError):
        build_schedule(loan)


@pytest.mark.parametrize(
    "early",
    [
        EarlyRepayment(0, 1, EarlyRepaymentMode.REDUCE_TERM),
        EarlyRepayment(13, 1, EarlyRepaymentMode.REDUCE_TERM),
        EarlyRepayment(1, 0, EarlyRepaymentMode.REDUCE_TERM),
    ],
)
def test_build_schedule_rejects_invalid_early_repayment(early: EarlyRepayment) -> None:
    with pytest.raises(ValueError):
        build_schedule(make_loan(), early_repayments=[early])


def test_build_schedule_rejects_duplicate_early_repayments() -> None:
    early = [
        EarlyRepayment(2, 1_000, EarlyRepaymentMode.REDUCE_TERM),
        EarlyRepayment(2, 1_000, EarlyRepaymentMode.REDUCE_PAYMENT),
    ]

    with pytest.raises(ValueError):
        build_schedule(make_loan(), early_repayments=early)


def test_build_schedule_rejects_unknown_early_repayment_mode() -> None:
    early = EarlyRepayment(2, 1_000, "unknown")  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        build_schedule(make_loan(), early_repayments=[early])


@pytest.mark.parametrize(
    "change",
    [
        PaymentDateChange(0, 10),
        PaymentDateChange(13, 10),
        PaymentDateChange(1, 0),
        PaymentDateChange(1, 32),
    ],
)
def test_build_schedule_rejects_invalid_date_change(change: PaymentDateChange) -> None:
    with pytest.raises(ValueError):
        build_schedule(make_loan(), date_changes=[change])


def test_build_schedule_rejects_payment_that_does_not_cover_interest() -> None:
    loan = make_loan(amount=100, rate_bp=1_200_000, term_months=100, payment_day=1)

    with pytest.raises(ValueError):
        build_schedule(loan)
