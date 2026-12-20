import structlog
from psycopg_pool import ConnectionPool

from app.repositories.health import loans_table_exists, ping

logger = structlog.get_logger()


def check_ready(pool: ConnectionPool) -> bool:
    try:
        with pool.connection(timeout=1.0) as conn:
            return ping(conn) and loans_table_exists(conn)
    except Exception as exc:
        logger.warning("database_not_ready", error=str(exc))
        return False
