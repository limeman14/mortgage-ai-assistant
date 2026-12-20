import psycopg
import pytest
from psycopg_pool import ConnectionPool

from app.core.config import Settings, get_settings
from app.core.db import create_pool


@pytest.fixture(scope="session")
def settings() -> Settings:
    return get_settings()


@pytest.fixture
def admin_conn(settings: Settings):
    with psycopg.connect(settings.admin_database_url, autocommit=True) as conn:
        yield conn


@pytest.fixture
def app_conn(settings: Settings):
    with psycopg.connect(settings.database_url, autocommit=True) as conn:
        yield conn


@pytest.fixture
def app_pool(settings: Settings):
    pool: ConnectionPool = create_pool(settings)
    pool.open(wait=True)
    try:
        yield pool
    finally:
        pool.close()
