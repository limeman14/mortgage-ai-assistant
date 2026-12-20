from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def test_live_and_ready_return_ok(settings: Settings) -> None:
    with TestClient(create_app(settings)) as client:
        live = client.get("/health/live")
        ready = client.get("/health/ready")

    assert live.status_code == 200
    assert live.json() == {"status": "live"}
    assert ready.status_code == 200
    assert ready.json() == {"status": "ready"}


def test_live_is_ok_and_ready_is_503_when_database_is_unavailable() -> None:
    unavailable = Settings(
        admin_database_url="postgresql://mortgage_app:mortgage_app@127.0.0.1:1/mortgage",
        database_url="postgresql://mortgage_app:mortgage_app@127.0.0.1:1/mortgage",
        db_pool_min_size=0,
        db_pool_max_size=1,
    )

    with TestClient(create_app(unavailable)) as client:
        live = client.get("/health/live")
        ready = client.get("/health/ready")

    assert live.status_code == 200
    assert live.json() == {"status": "live"}
    assert ready.status_code == 503
    assert ready.json() == {"status": "not_ready"}
