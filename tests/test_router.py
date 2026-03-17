from unittest.mock import AsyncMock, MagicMock, patch

from langchain_core.messages import HumanMessage

from app.agents.nodes.router import RouteDecision, router_node


async def test_router_classifies_baggage_as_faq():
    state = {
        "messages": [HumanMessage(content="Qual o limite de bagagem de mão?")],
        "route": None,
        "faq_response": None,
        "search_response": None,
    }

    mock_chain = MagicMock()
    mock_chain.ainvoke = AsyncMock(
        return_value=RouteDecision(route="faq", reasoning="Baggage policy question")
    )

    with patch("app.agents.nodes.router.ChatOpenAI") as mock_llm_cls:
        mock_llm_cls.return_value.with_structured_output.return_value = mock_chain
        result = await router_node(state)

    assert result == {"route": "faq", "faq_response": None, "search_response": None}


async def test_router_classifies_price_as_search():
    state = {
        "messages": [HumanMessage(content="Qual o preço de passagens para Paris?")],
        "route": None,
        "faq_response": None,
        "search_response": None,
    }

    mock_chain = MagicMock()
    mock_chain.ainvoke = AsyncMock(
        return_value=RouteDecision(route="search", reasoning="Price inquiry")
    )

    with patch("app.agents.nodes.router.ChatOpenAI") as mock_llm_cls:
        mock_llm_cls.return_value.with_structured_output.return_value = mock_chain
        result = await router_node(state)

    assert result == {"route": "search", "faq_response": None, "search_response": None}


async def test_router_classifies_out_of_scope():
    state = {
        "messages": [HumanMessage(content="Quanto é 2 + 2?")],
        "route": None,
        "faq_response": None,
        "search_response": None,
    }

    mock_chain = MagicMock()
    mock_chain.ainvoke = AsyncMock(
        return_value=RouteDecision(
            route="out_of_scope",
            reasoning="Math question, not travel-related",
        )
    )

    with patch("app.agents.nodes.router.ChatOpenAI") as mock_llm_cls:
        mock_llm_cls.return_value.with_structured_output.return_value = mock_chain
        result = await router_node(state)

    assert result == {"route": "out_of_scope", "faq_response": None, "search_response": None}


async def test_router_defaults_to_faq_when_no_human_message():
    state = {
        "messages": [],
        "route": None,
        "faq_response": None,
        "search_response": None,
    }

    result = await router_node(state)

    assert result == {"route": "faq", "faq_response": None, "search_response": None}
