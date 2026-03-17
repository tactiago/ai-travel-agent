from __future__ import annotations

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.config import settings

REWRITE_SYSTEM_PROMPT = """\
Given the conversation history below, rewrite the latest user message into a \
standalone, self-contained question that captures all necessary context from \
the conversation. The rewritten question must make sense without any prior \
conversation. If the latest message is already self-contained, return it as-is. \
Output ONLY the rewritten question in the same language as the user, nothing else."""

MAX_HISTORY_MESSAGES = 10


def get_recent_history(messages: list[BaseMessage]) -> list[BaseMessage]:
    if len(messages) <= MAX_HISTORY_MESSAGES:
        return list(messages)
    return list(messages[-MAX_HISTORY_MESSAGES:])


def format_history_for_prompt(messages: list[BaseMessage]) -> str:
    lines: list[str] = []
    for msg in messages:
        role = "User" if isinstance(msg, HumanMessage) else "Assistant"
        lines.append(f"{role}: {msg.content}")
    return "\n".join(lines)


async def rewrite_query_with_context(
    messages: list[BaseMessage],
    latest_query: str,
) -> str:
    if len(messages) <= 1:
        return latest_query

    history = get_recent_history(messages[:-1])

    llm = ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key,
        temperature=0,
    )

    history_text = format_history_for_prompt(history)

    response = await llm.ainvoke(
        [
            SystemMessage(content=REWRITE_SYSTEM_PROMPT),
            HumanMessage(
                content=(
                    f"Conversation history:\n{history_text}\n\n"
                    f"Latest user message: {latest_query}"
                )
            ),
        ]
    )

    return response.content.strip()
