from unittest.mock import AsyncMock, MagicMock, patch

from langchain_core.messages import AIMessage, HumanMessage

from app.agents.nodes.faq import create_faq_node


async def test_faq_node_returns_response(mock_vector_store):
    faq_node = create_faq_node(mock_vector_store)

    state = {
        "messages": [HumanMessage(content="Qual o limite de bagagem?")],
        "route": "faq",
        "faq_response": None,
        "search_response": None,
    }

    with (
        patch(
            "app.agents.nodes.faq.rewrite_query_with_context",
            new_callable=AsyncMock,
            return_value="Qual o limite de bagagem?",
        ),
        patch("app.agents.nodes.faq.ChatOpenAI") as mock_llm_cls,
    ):
        mock_llm_cls.return_value.ainvoke = AsyncMock(
            return_value=AIMessage(content="O limite de bagagem de mão é 10kg.")
        )
        result = await faq_node(state)

    assert result == {"faq_response": "O limite de bagagem de mão é 10kg."}
    mock_vector_store.asimilarity_search.assert_awaited_once()


async def test_faq_node_no_human_message():
    store = MagicMock()
    faq_node = create_faq_node(store)

    state = {
        "messages": [],
        "route": "faq",
        "faq_response": None,
        "search_response": None,
    }

    result = await faq_node(state)

    assert result == {"faq_response": "Não foi possível identificar a pergunta."}
