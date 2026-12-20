from collections.abc import Sequence

from app.domain.dates import payment_date
from app.domain.models import (
    EarlyRepayment,
    EarlyRepaymentMode,
    LoanTerms,
    PaymentDateChange,
    ScheduleRow,
)
from app.domain.money import round_half_up

INTEREST_DENOMINATOR = 12 * 10_000


def interest_for(balance_minimal_units: int, rate_bp: int) -> int:
    return round_half_up(balance_minimal_units * rate_bp, INTEREST_DENOMINATOR)


def annuity_payment(
    loan_amount_minimal_units: int,
    rate_bp: int,
    term_months: int,
) -> int:
    if loan_amount_minimal_units <= 0:
        raise ValueError("loan amount must be positive")
    if rate_bp < 0:
        raise ValueError("rate_bp must not be negative")
    if term_months <= 0:
        raise ValueError("term_months must be positive")
    if rate_bp == 0:
        return round_half_up(loan_amount_minimal_units, term_months)

    scale = INTEREST_DENOMINATOR
    growth = (scale + rate_bp) ** term_months
    numerator = loan_amount_minimal_units * rate_bp * growth
    denominator = scale * (growth - scale**term_months)
    return round_half_up(numerator, denominator)


def build_schedule(
    loan: LoanTerms,
    early_repayments: Sequence[EarlyRepayment] = (),
    date_changes: Sequence[PaymentDateChange] = (),
) -> list[ScheduleRow]:
    _validate_loan(loan)
    repayments_by_number = _validate_early_repayments(loan, early_repayments)
    changes_by_number = _validate_date_changes(loan, date_changes)

    payment = annuity_payment(loan.loan_amount_minimal_units, loan.rate_bp, loan.term_months)
    balance = loan.loan_amount_minimal_units
    remaining_months = loan.term_months
    current_payment_day = loan.payment_day
    payment_number = 0
    schedule: list[ScheduleRow] = []

    while balance > 0 and payment_number < loan.term_months:
        payment_number += 1
        change = changes_by_number.get(payment_number)
        if change is not None:
            current_payment_day = change.payment_day

        interest = interest_for(balance, loan.rate_bp)
        regular_payment = payment
        if remaining_months == 1 or regular_payment >= balance + interest:
            regular_payment = balance + interest

        if regular_payment <= interest:
            raise ValueError("payment does not cover accrued interest")

        principal = regular_payment - interest
        balance_after_regular = balance - principal
        remaining_months -= 1

        repayment = repayments_by_number.get(payment_number)
        early_amount = 0
        if repayment is not None:
            early_amount = min(repayment.amount_minimal_units, balance_after_regular)
            balance = balance_after_regular - early_amount
            if balance > 0:
                if repayment.mode == EarlyRepaymentMode.REDUCE_TERM:
                    remaining_months = _payoff_months(
                        balance,
                        loan.rate_bp,
                        payment,
                        max_months=remaining_months,
                    )
                else:
                    payment = annuity_payment(balance, loan.rate_bp, remaining_months)
        else:
            balance = balance_after_regular

        schedule.append(
            ScheduleRow(
                payment_number=payment_number,
                payment_date=payment_date(loan.start_date, payment_number, current_payment_day),
                payment_minimal_units=regular_payment,
                interest_minimal_units=interest,
                principal_minimal_units=principal,
                early_repayment_minimal_units=early_amount,
                balance_minimal_units=balance,
            )
        )

    if balance != 0:
        raise ValueError("schedule did not close the loan balance")

    return schedule


def _payoff_months(
    balance: int,
    rate_bp: int,
    payment: int,
    max_months: int,
) -> int:
    months = 0
    while balance > 0:
        interest = interest_for(balance, rate_bp)
        if payment <= interest:
            raise ValueError("payment does not cover accrued interest")
        balance = max(0, balance - (payment - interest))
        months += 1
        if months > max_months:
            raise ValueError("early repayment does not shorten the term")
    return months


def _validate_loan(loan: LoanTerms) -> None:
    if loan.loan_amount_minimal_units <= 0:
        raise ValueError("loan amount must be positive")
    if loan.rate_bp < 0:
        raise ValueError("rate_bp must not be negative")
    if loan.term_months <= 0:
        raise ValueError("term_months must be positive")
    if not 1 <= loan.payment_day <= 31:
        raise ValueError("payment_day must be between 1 and 31")


def _validate_early_repayments(
    loan: LoanTerms,
    early_repayments: Sequence[EarlyRepayment],
) -> dict[int, EarlyRepayment]:
    result: dict[int, EarlyRepayment] = {}
    for repayment in early_repayments:
        if not 1 <= repayment.payment_number <= loan.term_months:
            raise ValueError("payment_number is out of range")
        if repayment.amount_minimal_units <= 0:
            raise ValueError("early repayment amount must be positive")
        if repayment.mode not in (
            EarlyRepaymentMode.REDUCE_TERM,
            EarlyRepaymentMode.REDUCE_PAYMENT,
        ):
            raise ValueError("unknown early repayment mode")
        if repayment.payment_number in result:
            raise ValueError("duplicate early repayment payment_number")
        result[repayment.payment_number] = repayment
    return result


def _validate_date_changes(
    loan: LoanTerms,
    date_changes: Sequence[PaymentDateChange],
) -> dict[int, PaymentDateChange]:
    result: dict[int, PaymentDateChange] = {}
    for change in date_changes:
        if not 1 <= change.payment_number <= loan.term_months:
            raise ValueError("payment_number is out of range")
        if not 1 <= change.payment_day <= 31:
            raise ValueError("payment_day must be between 1 and 31")
        if change.payment_number in result:
            raise ValueError("duplicate date change payment_number")
        result[change.payment_number] = change
    return result
