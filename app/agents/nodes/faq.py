import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langchain_postgres import PGVectorStore

from app.agents.state import AgentState
from app.config import settings

logger = structlog.get_logger()

FAQ_SYSTEM_PROMPT = """\
You are a travel FAQ specialist. Answer based ONLY on the provided context. \
If the context doesn't contain the answer, say you don't have that information. \
Always respond in Portuguese."""


def create_faq_node(vector_store: PGVectorStore):
    async def faq_node(state: AgentState) -> dict:
        last_message = next(
            (m for m in reversed(state["messages"]) if isinstance(m, HumanMessage)),
            None,
        )
        if last_message is None:
            return {"faq_response": "Não foi possível identificar a pergunta."}

        query = last_message.content
        docs = await vector_store.asimilarity_search(query, k=settings.rag_top_k)

        logger.info("faq_retrieval", query=query, docs_found=len(docs))

        context = "\n\n---\n\n".join(doc.page_content for doc in docs)

        llm = ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
        )

        response = await llm.ainvoke(
            [
                SystemMessage(content=FAQ_SYSTEM_PROMPT),
                HumanMessage(
                    content=f"Context:\n{context}\n\nQuestion: {query}"
                ),
            ]
        )

        logger.info("faq_response_generated", chars=len(response.content))
        return {"faq_response": response.content}

    return faq_node
