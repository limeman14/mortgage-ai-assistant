from dataclasses import dataclass
from datetime import date
from enum import StrEnum


class EarlyRepaymentMode(StrEnum):
    REDUCE_TERM = "reduce_term"
    REDUCE_PAYMENT = "reduce_payment"


@dataclass(frozen=True)
class LoanTerms:
    loan_amount_minimal_units: int
    rate_bp: int
    term_months: int
    start_date: date
    payment_day: int


@dataclass(frozen=True)
class EarlyRepayment:
    payment_number: int
    amount_minimal_units: int
    mode: EarlyRepaymentMode


@dataclass(frozen=True)
class PaymentDateChange:
    payment_number: int
    payment_day: int


@dataclass(frozen=True)
class ScheduleRow:
    payment_number: int
    payment_date: date
    payment_minimal_units: int
    interest_minimal_units: int
    principal_minimal_units: int
    early_repayment_minimal_units: int
    balance_minimal_units: int
