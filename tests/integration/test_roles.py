from datetime import date

import psycopg
import pytest

from app.core.config import Settings
from app.scripts.bootstrap_db import bootstrap_database


def test_bootstrap_database_is_idempotent(admin_conn, settings: Settings) -> None:
    bootstrap_database(settings)
    bootstrap_database(settings)

    row = admin_conn.execute(
        """
        SELECT rolcanlogin, rolsuper, rolcreatedb, rolcreaterole
        FROM pg_roles
        WHERE rolname = 'mortgage_app'
        """
    ).fetchone()

    assert row == (True, False, False, False)


def test_app_role_can_read_and_write_data(settings: Settings) -> None:
    with psycopg.connect(settings.database_url) as conn:
        conn.execute(
            """
            INSERT INTO loans (
                code,
                loan_amount_minimal_units,
                rate_bp,
                term_months,
                start_date,
                payment_day
            )
            VALUES ('ROLE-TEST', 100000, 1200, 12, %s, 15)
            """,
            (date(2026, 1, 15),),
        )
        row = conn.execute(
            "SELECT loan_amount_minimal_units FROM loans WHERE code = 'ROLE-TEST'"
        ).fetchone()
        assert row == (100_000,)

        conn.execute(
            "UPDATE loans SET rate_bp = 1300 WHERE code = 'ROLE-TEST'"
        )
        row = conn.execute(
            "SELECT rate_bp FROM loans WHERE code = 'ROLE-TEST'"
        ).fetchone()
        assert row == (1300,)

        conn.execute("DELETE FROM loans WHERE code = 'ROLE-TEST'")
        row = conn.execute(
            "SELECT 1 FROM loans WHERE code = 'ROLE-TEST'"
        ).fetchone()
        assert row is None
        conn.rollback()


def test_app_role_cannot_change_schema(settings: Settings) -> None:
    with psycopg.connect(settings.database_url, autocommit=True) as conn:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("CREATE TABLE app_should_not_create (id integer)")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("ALTER TABLE loans ADD COLUMN extra integer")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("DROP TABLE loans")


def test_app_connection_uses_limited_role(app_conn) -> None:
    row = app_conn.execute("SELECT current_user").fetchone()

    assert row == ("mortgage_app",)
