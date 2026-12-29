from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app import main

client = TestClient(main.app)


def test_health_when_database_is_running():
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"backend": "ok", "database": "ok"}


def test_health_when_database_is_down(monkeypatch):
    def fail():
        raise OperationalError("SELECT 1", None, Exception("no connection"))

    monkeypatch.setattr(main.engine, "connect", fail)

    assert client.get("/api/health").json() == {"backend": "ok", "database": "down"}
