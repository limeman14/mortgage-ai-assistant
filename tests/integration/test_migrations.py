from alembic import command
from alembic.config import Config


def test_alembic_upgrade_is_idempotent(admin_conn) -> None:
    config = Config("alembic.ini")

    command.upgrade(config, "head")
    command.upgrade(config, "head")

    revisions = admin_conn.execute("SELECT version_num FROM alembic_version").fetchall()
    assert revisions == [("0001_create_loans",)]


def test_loans_table_is_owned_by_admin_and_uses_bigint(admin_conn) -> None:
    owner = admin_conn.execute(
        "SELECT tableowner FROM pg_tables WHERE schemaname = 'public' AND tablename = 'loans'"
    ).fetchone()
    column_types = dict(
        admin_conn.execute(
            """
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = 'loans'
            """
        ).fetchall()
    )

    assert owner == ("mortgage_admin",)
    assert column_types["loan_amount_minimal_units"] == "bigint"
    assert column_types["rate_bp"] == "integer"
    assert column_types["term_months"] == "integer"
    assert column_types["payment_day"] == "smallint"
