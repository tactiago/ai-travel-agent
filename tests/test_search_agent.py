from unittest.mock import AsyncMock, MagicMock, patch

from langchain_core.messages import AIMessage, HumanMessage

from app.agents.nodes.search import create_search_node


async def test_search_node_returns_response():
    search_node = create_search_node()

    state = {
        "messages": [HumanMessage(content="Preço de voos para Paris")],
        "route": "search",
        "faq_response": None,
        "search_response": None,
    }

    mock_tool = MagicMock()
    mock_tool.ainvoke = AsyncMock(
        return_value=[{"url": "https://example.com", "content": "Voos a partir de R$3000"}]
    )

    with (
        patch(
            "app.agents.nodes.search.rewrite_query_with_context",
            new_callable=AsyncMock,
            return_value="Preço de voos para Paris",
        ),
        patch("app.agents.nodes.search.get_tavily_tool", return_value=mock_tool),
        patch("app.agents.nodes.search.ChatOpenAI") as mock_llm_cls,
    ):
        mock_llm_cls.return_value.ainvoke = AsyncMock(
            return_value=AIMessage(content="Voos para Paris custam a partir de R$3000.")
        )
        result = await search_node(state)

    assert result == {"search_response": "Voos para Paris custam a partir de R$3000."}
    mock_tool.ainvoke.assert_awaited_once()


async def test_search_node_no_human_message():
    search_node = create_search_node()

    state = {
        "messages": [],
        "route": "search",
        "faq_response": None,
        "search_response": None,
    }

    result = await search_node(state)

    assert result == {"search_response": "Não foi possível identificar a pergunta."}
