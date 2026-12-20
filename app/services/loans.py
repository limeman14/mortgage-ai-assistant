from collections.abc import Sequence

from psycopg_pool import ConnectionPool

from app.domain.calculator import build_schedule
from app.domain.models import EarlyRepayment, LoanTerms, PaymentDateChange, ScheduleRow
from app.repositories import loans as loans_repository
from app.repositories.loans import LoanRecord


def list_loans(pool: ConnectionPool) -> list[LoanRecord]:
    with pool.connection() as conn:
        return loans_repository.list_loans(conn)


def get_loan_by_code(pool: ConnectionPool, code: str) -> LoanRecord | None:
    with pool.connection() as conn:
        return loans_repository.get_loan_by_code(conn, code)


def build_loan_schedule(
    pool: ConnectionPool,
    code: str,
    early_repayments: Sequence[EarlyRepayment] = (),
    date_changes: Sequence[PaymentDateChange] = (),
) -> list[ScheduleRow]:
    record = get_loan_by_code(pool, code)
    if record is None:
        raise LookupError(f"loan {code!r} not found")

    loan = LoanTerms(
        loan_amount_minimal_units=record.loan_amount_minimal_units,
        rate_bp=record.rate_bp,
        term_months=record.term_months,
        start_date=record.start_date,
        payment_day=record.payment_day,
    )
    return build_schedule(
        loan,
        early_repayments=early_repayments,
        date_changes=date_changes,
    )
