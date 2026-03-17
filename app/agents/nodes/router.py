from typing import Literal

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from app.agents.state import AgentState
from app.config import settings

logger = structlog.get_logger()

ROUTER_SYSTEM_PROMPT = """\
You are a routing assistant for a travel support system. Analyze the user's question and decide where to route it.

Route to "faq" when the question is about:
- Baggage policies (weight limits, dimensions, extra bags)
- Check-in procedures (online, airport, deadlines)
- Travel documentation (passports, visas, health certificates)
- Airline-specific rules and general travel policies
- Frequent flyer programs, loyalty points
- Airport procedures, boarding, seat selection

Route to "search" when the question is about:
- Real-time information (flight status, delays, cancellations)
- Current prices, deals, promotions
- News, weather at destinations
- Specific flight availability or booking
- Events, activities at destinations

Route to "both" when:
- The question mixes policy/rules with real-time information
- The user asks about a topic that benefits from both stored knowledge and live data
- You are unsure and both sources could help

Always respond with your routing decision and a brief reasoning."""


class RouteDecision(BaseModel):
    route: Literal["faq", "search", "both"]
    reasoning: str


async def router_node(state: AgentState) -> dict:
    llm = ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key,
    ).with_structured_output(RouteDecision)

    last_message = next(
        (m for m in reversed(state["messages"]) if isinstance(m, HumanMessage)),
        None,
    )
    if last_message is None:
        logger.warning("router_no_human_message")
        return {"route": "faq"}

    decision: RouteDecision = await llm.ainvoke(
        [SystemMessage(content=ROUTER_SYSTEM_PROMPT), last_message]
    )

    logger.info(
        "router_decision",
        route=decision.route,
        reasoning=decision.reasoning,
    )

    return {"route": decision.route}
