from datetime import date

from app.seeds.test_loans import TEST_LOANS, seed_test_loans


def test_seed_test_loans_is_idempotent(app_conn) -> None:
    seed_test_loans()
    seed_test_loans()

    rows = app_conn.execute(
        """
        SELECT code, loan_amount_minimal_units, rate_bp, term_months, start_date, payment_day
        FROM loans
        WHERE code LIKE 'TEST-%'
        ORDER BY code
        """
    ).fetchall()

    assert len(rows) == 5
    assert [row[0] for row in rows] == [loan.code for loan in TEST_LOANS]
    assert rows[0] == ("TEST-001", 300_000_000, 1200, 120, date(2026, 1, 15), 15)
    assert rows[4] == ("TEST-005", 200_000_000, 0, 24, date(2026, 5, 5), 5)


def test_seed_data_has_five_distinct_codes() -> None:
    codes = [loan.code for loan in TEST_LOANS]

    assert len(codes) == 5
    assert len(set(codes)) == 5
