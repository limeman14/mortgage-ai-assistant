from psycopg_pool import ConnectionPool

from app.core.config import Settings, get_settings


def create_pool(settings: Settings | None = None) -> ConnectionPool:
    resolved = settings or get_settings()
    return ConnectionPool(
        conninfo=resolved.database_url,
        min_size=resolved.db_pool_min_size,
        max_size=resolved.db_pool_max_size,
        timeout=2.0,
        open=False,
        kwargs={"autocommit": True},
    )
