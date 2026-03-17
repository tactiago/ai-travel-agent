import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.agents.state import AgentState
from app.config import settings
from app.tools.web_search import get_tavily_tool

logger = structlog.get_logger()

SEARCH_SYSTEM_PROMPT = """\
You are a travel search assistant. Summarize the search results to answer \
the user's question. Always respond in Portuguese."""


def create_search_node():
    async def search_node(state: AgentState) -> dict:
        last_message = next(
            (m for m in reversed(state["messages"]) if isinstance(m, HumanMessage)),
            None,
        )
        if last_message is None:
            return {"search_response": "Não foi possível identificar a pergunta."}

        query = last_message.content
        tool = get_tavily_tool()
        results = await tool.ainvoke({"query": query})

        logger.info("search_results", query=query, results_count=len(results))

        results_text = "\n\n".join(
            f"Source: {r.get('url', 'N/A')}\n{r.get('content', '')}"
            for r in results
        )

        llm = ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
        )

        response = await llm.ainvoke(
            [
                SystemMessage(content=SEARCH_SYSTEM_PROMPT),
                HumanMessage(
                    content=f"Search results:\n{results_text}\n\nOriginal question: {query}"
                ),
            ]
        )

        logger.info("search_response_generated", chars=len(response.content))
        return {"search_response": response.content}

    return search_node
