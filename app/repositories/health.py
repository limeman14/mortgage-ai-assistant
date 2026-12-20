from psycopg import Connection


def ping(conn: Connection) -> bool:
    row = conn.execute("SELECT 1").fetchone()
    return row is not None and row[0] == 1


def loans_table_exists(conn: Connection) -> bool:
    row = conn.execute("SELECT to_regclass('public.loans') IS NOT NULL").fetchone()
    return bool(row and row[0])
