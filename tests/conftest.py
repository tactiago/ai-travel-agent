import os

os.environ["OPENAI_API_KEY"] = "test-key"
os.environ["TAVILY_API_KEY"] = "test-key"

from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient
from langchain_core.documents import Document
from langgraph.checkpoint.memory import MemorySaver

from app.agents.graph import build_graph
from app.core.deps import set_graph
from app.main import app


@pytest.fixture()
def mock_vector_store():
    store = MagicMock()
    store.asimilarity_search = AsyncMock(
        return_value=[
            Document(page_content="Bagagem de mão: 10kg", metadata={"source": "faq.txt"}),
            Document(page_content="Bagagem despachada: 23kg", metadata={"source": "faq.txt"}),
        ]
    )
    return store


@pytest.fixture()
def mock_checkpointer():
    return MemorySaver()


@pytest.fixture()
def compiled_graph(mock_checkpointer, mock_vector_store):
    return build_graph(mock_checkpointer, mock_vector_store)


@pytest.fixture()
async def async_client(mock_checkpointer, mock_vector_store):
    graph = build_graph(mock_checkpointer, mock_vector_store)
    set_graph(graph)
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client
