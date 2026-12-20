import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict

from app.core.config import Settings, get_settings


def bootstrap_database(settings: Settings | None = None) -> None:
    resolved = settings or get_settings()
    admin = conninfo_to_dict(resolved.admin_database_url)
    app = conninfo_to_dict(resolved.database_url)

    app_user = app.get("user")
    app_password = app.get("password")
    admin_user = admin.get("user")
    dbname = admin.get("dbname")

    if not app_user:
        raise ValueError("DATABASE_URL must contain a user")
    if not app_password:
        raise ValueError("DATABASE_URL must contain a password")
    if not dbname:
        raise ValueError("ADMIN_DATABASE_URL must contain a database name")
    if app_user == admin_user:
        raise ValueError("application role must be different from admin role")

    with psycopg.connect(resolved.admin_database_url, autocommit=True) as conn:
        exists = conn.execute(
            "SELECT 1 FROM pg_roles WHERE rolname = %s",
            (app_user,),
        ).fetchone()
        role_attributes = sql.SQL(
            "LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE "
            "NOINHERIT NOREPLICATION NOBYPASSRLS"
        ).format(sql.Literal(app_password))
        if exists:
            conn.execute(
                sql.SQL("ALTER ROLE {} WITH ").format(sql.Identifier(app_user))
                + role_attributes
            )
        else:
            conn.execute(
                sql.SQL("CREATE ROLE {} ").format(sql.Identifier(app_user))
                + role_attributes
            )
        conn.execute(
            sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
                sql.Identifier(dbname),
                sql.Identifier(app_user),
            )
        )
        conn.execute(
            sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(
                sql.Identifier(app_user)
            )
        )
        conn.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")


def main() -> None:
    bootstrap_database()


if __name__ == "__main__":
    main()
