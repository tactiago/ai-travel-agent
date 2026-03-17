from langchain_core.messages import HumanMessage

from app.agents.nodes.out_of_scope import out_of_scope_node


async def test_out_of_scope_returns_helpful_message():
    state = {
        "messages": [HumanMessage(content="Quanto é 2 + 2?")],
        "route": "out_of_scope",
        "faq_response": None,
        "search_response": None,
    }

    result = await out_of_scope_node(state)

    assert "messages" in result
    assert len(result["messages"]) == 1
    content = result["messages"][0].content
    assert "viagens" in content.lower() or "bagagem" in content.lower()
    assert "Desculpe" in content or "fora" in content.lower()
