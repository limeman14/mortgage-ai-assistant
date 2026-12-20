from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from psycopg import Connection


@dataclass(frozen=True)
class LoanRecord:
    id: int
    code: str
    loan_amount_minimal_units: int
    rate_bp: int
    term_months: int
    start_date: date
    payment_day: int


@dataclass(frozen=True)
class LoanData:
    code: str
    loan_amount_minimal_units: int
    rate_bp: int
    term_months: int
    start_date: date
    payment_day: int


def list_loans(conn: Connection) -> list[LoanRecord]:
    rows = conn.execute(
        """
        SELECT id, code, loan_amount_minimal_units, rate_bp, term_months,
               start_date, payment_day
        FROM loans
        ORDER BY code
        """
    ).fetchall()
    return [LoanRecord(*row) for row in rows]


def get_loan_by_code(conn: Connection, code: str) -> LoanRecord | None:
    row = conn.execute(
        """
        SELECT id, code, loan_amount_minimal_units, rate_bp, term_months,
               start_date, payment_day
        FROM loans
        WHERE code = %s
        """,
        (code,),
    ).fetchone()
    return LoanRecord(*row) if row is not None else None


def upsert_loans(conn: Connection, loans: Sequence[LoanData]) -> None:
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO loans (
                code,
                loan_amount_minimal_units,
                rate_bp,
                term_months,
                start_date,
                payment_day
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (code) DO UPDATE SET
                loan_amount_minimal_units = EXCLUDED.loan_amount_minimal_units,
                rate_bp = EXCLUDED.rate_bp,
                term_months = EXCLUDED.term_months,
                start_date = EXCLUDED.start_date,
                payment_day = EXCLUDED.payment_day
            """,
            [
                (
                    loan.code,
                    loan.loan_amount_minimal_units,
                    loan.rate_bp,
                    loan.term_months,
                    loan.start_date,
                    loan.payment_day,
                )
                for loan in loans
            ],
        )
