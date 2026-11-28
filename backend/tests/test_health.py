import pytest
from sqlalchemy.exc import OperationalError

import app.main as main_module


@pytest.mark.asyncio
async def test_health_database_disconnected(client):
    class DisconnectedEngine:
        def connect(self):
            class FailedConnection:
                async def __aenter__(self):
                    raise OperationalError("SELECT 1", {}, Exception("database unavailable"))

                async def __aexit__(self, exc_type, exc, tb):
                    return False

            return FailedConnection()

    original_engine = main_module.engine
    main_module.engine = DisconnectedEngine()
    try:
        response = await client.get("/health")
        assert response.status_code == 503
        assert response.json()["database"] == "disconnected"
    finally:
        main_module.engine = original_engine


@pytest.mark.asyncio
async def test_health_database_connected(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["database"] == "connected"
