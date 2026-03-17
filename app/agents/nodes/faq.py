import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langchain_postgres import PGVectorStore

from app.agents.nodes.context import (
    format_history_for_prompt,
    get_recent_history,
    rewrite_query_with_context,
)
from app.agents.state import AgentState
from app.config import settings

logger = structlog.get_logger()

FAQ_SYSTEM_PROMPT = """\
You are a travel FAQ specialist. Answer based ONLY on the provided context. \
If the context doesn't contain the answer, respond briefly in Portuguese that \
you don't have that specific information and suggest the user rephrase or ask \
about related topics. Consider the conversation history for understanding \
follow-up questions. Always respond in Portuguese. \
Never output JSON, reasoning, or internal metadata—only the user-facing answer.

When the answer is long or structured (lists, multiple items, steps, policies by category), \
use Markdown for better readability: **bold** for emphasis, - or numbered lists, ## for subheadings, \
and tables when comparing options. Keep short single-sentence answers as plain text."""


def create_faq_node(vector_store: PGVectorStore):
    async def faq_node(state: AgentState) -> dict:
        last_message = next(
            (m for m in reversed(state["messages"]) if isinstance(m, HumanMessage)),
            None,
        )
        if last_message is None:
            return {"faq_response": "Não foi possível identificar a pergunta."}

        standalone_query = await rewrite_query_with_context(
            state["messages"], last_message.content
        )

        logger.info("faq_query_rewrite", original=last_message.content, rewritten=standalone_query)

        docs = await vector_store.asimilarity_search(standalone_query, k=settings.rag_top_k)
        logger.info("faq_retrieval", query=standalone_query, docs_found=len(docs))

        context = "\n\n---\n\n".join(doc.page_content for doc in docs)
        history = get_recent_history(state["messages"])
        history_text = format_history_for_prompt(history[:-1])

        llm = ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
        )

        response = await llm.ainvoke(
            [
                SystemMessage(content=FAQ_SYSTEM_PROMPT),
                HumanMessage(
                    content=(
                        f"Conversation history:\n{history_text}\n\n"
                        f"Retrieved context:\n{context}\n\n"
                        f"Current question: {standalone_query}"
                    )
                ),
            ]
        )

        logger.info("faq_response_generated", chars=len(response.content))
        return {"faq_response": response.content}

    return faq_node
