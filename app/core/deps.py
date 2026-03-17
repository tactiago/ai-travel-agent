from langgraph.graph.state import CompiledStateGraph

_graph: CompiledStateGraph | None = None


def set_graph(graph: CompiledStateGraph) -> None:
    global _graph  # noqa: PLW0603
    _graph = graph


def get_graph() -> CompiledStateGraph:
    if _graph is None:
        raise RuntimeError("Graph not initialized")
    return _graph
