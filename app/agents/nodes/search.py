import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.agents.nodes.context import (
    format_history_for_prompt,
    get_recent_history,
    rewrite_query_with_context,
)
from app.agents.state import AgentState
from app.config import settings
from app.tools.web_search import get_tavily_tool

logger = structlog.get_logger()

SEARCH_SYSTEM_PROMPT = """\
You are a travel search assistant. Summarize the search results to answer \
the user's question. Consider the conversation history for understanding \
follow-up questions. Always respond in Portuguese. \
Never output JSON, reasoning, or internal metadata—only the user-facing answer.

When the answer is long or structured (lists, multiple items, prices by category), \
use Markdown for better readability: **bold** for emphasis, - or numbered lists, ## for subheadings, \
and tables when comparing options. Keep short single-sentence answers as plain text."""


def create_search_node():
    async def search_node(state: AgentState) -> dict:
        last_message = next(
            (m for m in reversed(state["messages"]) if isinstance(m, HumanMessage)),
            None,
        )
        if last_message is None:
            return {"search_response": "Não foi possível identificar a pergunta."}

        standalone_query = await rewrite_query_with_context(
            state["messages"], last_message.content
        )

        logger.info("search_query_rewrite", original=last_message.content, rewritten=standalone_query)

        tool = get_tavily_tool()
        results = await tool.ainvoke({"query": standalone_query})
        logger.info("search_results", query=standalone_query, results_count=len(results))

        results_text = "\n\n".join(
            f"Source: {r.get('url', 'N/A')}\n{r.get('content', '')}"
            for r in results
        )

        history = get_recent_history(state["messages"])
        history_text = format_history_for_prompt(history[:-1])

        llm = ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
        )

        response = await llm.ainvoke(
            [
                SystemMessage(content=SEARCH_SYSTEM_PROMPT),
                HumanMessage(
                    content=(
                        f"Conversation history:\n{history_text}\n\n"
                        f"Search results:\n{results_text}\n\n"
                        f"Current question: {standalone_query}"
                    )
                ),
            ]
        )

        logger.info("search_response_generated", chars=len(response.content))
        return {"search_response": response.content}

    return search_node
