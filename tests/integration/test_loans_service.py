import pytest

from app.domain.models import EarlyRepayment, EarlyRepaymentMode, PaymentDateChange
from app.services.loans import build_loan_schedule, get_loan_by_code, list_loans


def test_repository_lists_seeded_loans(app_pool) -> None:
    loans = list_loans(app_pool)
    test_loans = [loan for loan in loans if loan.code.startswith("TEST-")]

    assert len(test_loans) == 5
    assert test_loans[0].code == "TEST-001"
    assert test_loans[0].loan_amount_minimal_units == 300_000_000


def test_get_loan_by_code_and_build_schedule(app_pool) -> None:
    loan = get_loan_by_code(app_pool, "TEST-001")

    assert loan is not None
    assert loan.rate_bp == 1200

    schedule = build_loan_schedule(
        app_pool,
        "TEST-001",
        early_repayments=[
            EarlyRepayment(
                payment_number=12,
                amount_minimal_units=50_000_000,
                mode=EarlyRepaymentMode.REDUCE_TERM,
            ),
            EarlyRepayment(
                payment_number=24,
                amount_minimal_units=30_000_000,
                mode=EarlyRepaymentMode.REDUCE_PAYMENT,
            ),
        ],
        date_changes=[PaymentDateChange(payment_number=13, payment_day=20)],
    )

    assert len(schedule) < 120
    assert schedule[11].early_repayment_minimal_units == 50_000_000
    assert schedule[12].payment_date.day == 20
    assert schedule[-1].balance_minimal_units == 0
    assert (
        sum(row.principal_minimal_units for row in schedule)
        + sum(row.early_repayment_minimal_units for row in schedule)
        == loan.loan_amount_minimal_units
    )


def test_build_loan_schedule_raises_for_unknown_code(app_pool) -> None:
    with pytest.raises(LookupError):
        build_loan_schedule(app_pool, "UNKNOWN")
