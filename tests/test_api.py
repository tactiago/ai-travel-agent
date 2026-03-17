from unittest.mock import AsyncMock, MagicMock, patch

from langchain_core.messages import AIMessage, HumanMessage

from app.core.deps import get_graph
from app.main import app


async def test_chat_returns_200(async_client):
    mock_result = {
        "messages": [
            HumanMessage(content="Olá"),
            AIMessage(content="Olá! Como posso ajudar?"),
        ],
        "route": "faq",
    }

    mock_graph = MagicMock()
    mock_graph.ainvoke = AsyncMock(return_value=mock_result)
    app.dependency_overrides[get_graph] = lambda: mock_graph

    try:
        response = await async_client.post(
            "/chat",
            json={"session_id": "test-123", "message": "Olá"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == "test-123"
    assert data["message"] == "Olá! Como posso ajudar?"
    assert data["agent_used"] == "faq"


async def test_chat_empty_message_returns_422(async_client):
    response = await async_client.post(
        "/chat",
        json={"session_id": "test-123", "message": ""},
    )

    assert response.status_code == 422


async def test_health_returns_200(async_client):
    with (
        patch("app.main._check_redis", new_callable=AsyncMock, return_value="ok"),
        patch("app.main._check_postgres", new_callable=AsyncMock, return_value="ok"),
    ):
        response = await async_client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["redis"] == "ok"
    assert data["postgres"] == "ok"
