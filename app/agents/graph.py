from langchain_postgres import PGVectorStore
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agents.nodes.faq import create_faq_node
from app.agents.nodes.out_of_scope import out_of_scope_node
from app.agents.nodes.router import router_node
from app.agents.nodes.search import create_search_node
from app.agents.nodes.synthesizer import synthesizer_node
from app.agents.state import AgentState


def _route_after_router(state: AgentState) -> str:
    route = state.get("route", "faq")
    if route == "out_of_scope":
        return "out_of_scope"
    if route == "search":
        return "search_agent"
    return "faq_agent"


def _route_after_faq(state: AgentState) -> str:
    if state.get("route") == "both":
        return "search_agent"
    return "synthesizer"


def build_graph(
    checkpointer: BaseCheckpointSaver,
    vector_store: PGVectorStore,
) -> CompiledStateGraph:
    graph = StateGraph(AgentState)

    graph.add_node("router", router_node)
    graph.add_node("out_of_scope", out_of_scope_node)
    graph.add_node("faq_agent", create_faq_node(vector_store))
    graph.add_node("search_agent", create_search_node())
    graph.add_node("synthesizer", synthesizer_node)

    graph.add_edge(START, "router")
    graph.add_conditional_edges(
        "router",
        _route_after_router,
        {
            "out_of_scope": "out_of_scope",
            "faq_agent": "faq_agent",
            "search_agent": "search_agent",
        },
    )
    graph.add_edge("out_of_scope", END)
    graph.add_conditional_edges(
        "faq_agent",
        _route_after_faq,
        {"search_agent": "search_agent", "synthesizer": "synthesizer"},
    )
    graph.add_edge("search_agent", "synthesizer")
    graph.add_edge("synthesizer", END)

    return graph.compile(checkpointer=checkpointer)
