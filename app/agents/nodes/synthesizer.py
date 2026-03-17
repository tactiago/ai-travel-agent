import structlog
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.agents.nodes.context import format_history_for_prompt, get_recent_history
from app.agents.state import AgentState
from app.config import settings

logger = structlog.get_logger()

SYNTHESIZER_SYSTEM_PROMPT = """\
You are a travel assistant synthesizer. You have received answers from one or two sources: \
a FAQ knowledge base and/or a web search. Consolidate into a single, coherent, \
and helpful answer. Remove redundancies and present the information clearly. \
Consider the conversation history to ensure your answer is contextually relevant \
to any follow-up questions. Always respond in Portuguese. \
Output only the final answer—no JSON, reasoning, or metadata.

When the answer is long or structured (lists, multiple items, steps, prices by category), \
use Markdown for better readability: **bold** for emphasis, - or numbered lists, ## for subheadings, \
and tables when comparing options. Keep short single-sentence answers as plain text."""


async def synthesizer_node(state: AgentState) -> dict:
    faq = state.get("faq_response")
    search = state.get("search_response")

    if faq and search:
        llm = ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
        )

        history = get_recent_history(state["messages"])
        history_text = format_history_for_prompt(history)

        response = await llm.ainvoke(
            [
                SystemMessage(content=SYNTHESIZER_SYSTEM_PROMPT),
                HumanMessage(
                    content=(
                        f"Conversation history:\n{history_text}\n\n"
                        f"FAQ response:\n{faq}\n\n"
                        f"Search response:\n{search}\n\n"
                        "Please consolidate these into a single answer."
                    )
                ),
            ]
        )
        final_answer = response.content
    elif faq:
        final_answer = faq
    elif search:
        final_answer = search
    else:
        final_answer = "Desculpe, não consegui encontrar uma resposta para sua pergunta."

    logger.info("synthesizer_output", source="both" if (faq and search) else "single", chars=len(final_answer))
    return {"messages": [AIMessage(content=final_answer)]}
