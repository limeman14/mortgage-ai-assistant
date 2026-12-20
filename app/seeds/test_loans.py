from datetime import date

import psycopg

from app.core.config import Settings, get_settings
from app.repositories.loans import LoanData, upsert_loans

TEST_LOANS: tuple[LoanData, ...] = (
    LoanData(
        code="TEST-001",
        loan_amount_minimal_units=300_000_000,
        rate_bp=1200,
        term_months=120,
        start_date=date(2026, 1, 15),
        payment_day=15,
    ),
    LoanData(
        code="TEST-002",
        loan_amount_minimal_units=500_000_000,
        rate_bp=1000,
        term_months=180,
        start_date=date(2026, 2, 1),
        payment_day=1,
    ),
    LoanData(
        code="TEST-003",
        loan_amount_minimal_units=150_000_000,
        rate_bp=1500,
        term_months=60,
        start_date=date(2026, 3, 10),
        payment_day=31,
    ),
    LoanData(
        code="TEST-004",
        loan_amount_minimal_units=800_000_000,
        rate_bp=850,
        term_months=240,
        start_date=date(2026, 4, 20),
        payment_day=20,
    ),
    LoanData(
        code="TEST-005",
        loan_amount_minimal_units=200_000_000,
        rate_bp=0,
        term_months=24,
        start_date=date(2026, 5, 5),
        payment_day=5,
    ),
)


def seed_test_loans(settings: Settings | None = None) -> None:
    resolved = settings or get_settings()
    with psycopg.connect(resolved.database_url, autocommit=True) as conn:
        upsert_loans(conn, TEST_LOANS)


def main() -> None:
    seed_test_loans()


if __name__ == "__main__":
    main()
