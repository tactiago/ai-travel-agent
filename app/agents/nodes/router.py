from typing import Literal

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from app.agents.nodes.context import get_recent_history
from app.agents.state import AgentState
from app.config import settings

logger = structlog.get_logger()

ROUTER_SYSTEM_PROMPT = """\
You are a routing assistant for a travel support system. Your job is to classify \
the user's question and decide where to route it—but ONLY if the question is \
within the application's scope.

## SCOPE BOUNDARIES — What we CAN answer

This application is a **travel assistant** focused on flights and air travel. \
We can ONLY help with:

**FAQ (stored knowledge):**
- Baggage policies (weight limits, dimensions, extra bags)
- Check-in procedures (online, airport, deadlines)
- Travel documentation (passports, visas, health certificates)
- Airline-specific rules and general travel policies
- Frequent flyer programs, loyalty points
- Airport procedures, boarding, seat selection

**Search (real-time information):**
- Flight status, delays, cancellations
- Current prices, deals, promotions
- News, weather at destinations
- Flight availability or booking
- Events, activities at destinations

## OUT OF SCOPE — Route to "out_of_scope"

Route to "out_of_scope" when the question is **clearly unrelated** to travel, \
flights, or air transport. Examples:
- General knowledge (math, history, science, recipes)
- Non-travel topics (sports, entertainment, politics)
- Personal advice, medical, legal
- Anything that has nothing to do with flying or traveling by plane

When in doubt about whether a question fits our scope, prefer routing to faq, \
search, or both—we can still try to help. Only use "out_of_scope" when it is \
clearly and obviously outside travel/flights.

## ROUTING RULES (when IN scope)

Route to "faq" when the question is about policies, rules, or documentation (see FAQ list above).
Route to "search" when the question needs real-time data (prices, status, availability).
Route to "both" when the question mixes policy/rules with real-time information.

Always respond with your routing decision and a brief reasoning."""


class RouteDecision(BaseModel):
    route: Literal["faq", "search", "both", "out_of_scope"]
    reasoning: str


async def router_node(state: AgentState) -> dict:
    last_message = next(
        (m for m in reversed(state["messages"]) if isinstance(m, HumanMessage)),
        None,
    )
    if last_message is None:
        logger.warning("router_no_human_message")
        return {"route": "faq", "faq_response": None, "search_response": None}

    llm = ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key,
    ).with_structured_output(RouteDecision)

    history = get_recent_history(state["messages"])

    decision: RouteDecision = await llm.ainvoke(
        [SystemMessage(content=ROUTER_SYSTEM_PROMPT), *history]
    )

    logger.info(
        "router_decision",
        route=decision.route,
        reasoning=decision.reasoning,
    )

    return {"route": decision.route, "faq_response": None, "search_response": None}
