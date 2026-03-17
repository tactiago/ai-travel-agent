from __future__ import annotations

import json
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

import structlog
from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.redis.aio import AsyncRedisSaver
from langgraph.graph.state import CompiledStateGraph
from sse_starlette.sse import EventSourceResponse

from app.agents.graph import build_graph
from app.config import settings
from app.core.deps import get_graph, set_graph
from app.core.logging import configure_logging
from app.models.schemas import ChatRequest, ChatResponse, HealthResponse
from app.rag.vector_store import get_embeddings, get_pg_engine, init_vector_store

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    configure_logging()
    log = structlog.get_logger()
    log.info("starting_lifespan")

    async with AsyncRedisSaver.from_conn_string(settings.redis_url) as checkpointer:
        await checkpointer.asetup()

        engine = get_pg_engine(settings.postgres_url)
        embeddings = get_embeddings()
        vector_store = await init_vector_store(engine, embeddings)

        graph = build_graph(checkpointer, vector_store)
        set_graph(graph)

        log.info("lifespan_ready")
        yield


app = FastAPI(
    title="Blis AI Travel Assistant",
    version="0.1.0",
    lifespan=lifespan,
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error("unhandled_exception", exc_info=exc, path=request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    graph: CompiledStateGraph = Depends(get_graph),
) -> ChatResponse:
    config: dict[str, Any] = {"configurable": {"thread_id": request.session_id}}

    result = await graph.ainvoke(
        {"messages": [HumanMessage(content=request.message)]},
        config=config,
    )

    last_message = result["messages"][-1]
    route = result.get("route", "unknown")

    return ChatResponse(
        session_id=request.session_id,
        message=last_message.content,
        agent_used=route,
    )


async def _stream_events(
    graph: CompiledStateGraph,
    request: ChatRequest,
) -> AsyncGenerator[dict[str, str], None]:
    config: dict[str, Any] = {"configurable": {"thread_id": request.session_id}}

    try:
        async for chunk in graph.astream(
            {"messages": [HumanMessage(content=request.message)]},
            config=config,
            stream_mode="messages",
        ):
            if not isinstance(chunk, tuple) or len(chunk) != 2:
                continue
            message_chunk, metadata = chunk
            if hasattr(message_chunk, "content") and message_chunk.content:
                node = metadata.get("langgraph_node", "")
                yield {
                    "event": "message",
                    "data": json.dumps(
                        {"token": message_chunk.content, "agent": node},
                        ensure_ascii=False,
                    ),
                }

        yield {"event": "done", "data": json.dumps({"status": "complete"})}
    except Exception as exc:
        logger.error("stream_error", exc_info=exc)
        yield {"event": "error", "data": json.dumps({"detail": str(exc)})}


@app.post("/chat/stream")
async def chat_stream(
    request: ChatRequest,
    graph: CompiledStateGraph = Depends(get_graph),
) -> EventSourceResponse:
    return EventSourceResponse(_stream_events(graph, request))


async def _check_redis() -> str:
    import redis.asyncio as aioredis

    r = aioredis.from_url(settings.redis_url)
    try:
        await r.ping()
        return "ok"
    finally:
        await r.aclose()


async def _check_postgres() -> str:
    import psycopg

    dsn = settings.postgres_url.replace("postgresql+psycopg://", "postgresql://")
    async with await psycopg.AsyncConnection.connect(dsn, autocommit=True) as conn:
        await conn.execute("SELECT 1")
    return "ok"


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    redis_status = "unavailable"
    postgres_status = "unavailable"

    try:
        redis_status = await _check_redis()
    except Exception:
        logger.warning("health_redis_failed", exc_info=True)

    try:
        postgres_status = await _check_postgres()
    except Exception:
        logger.warning("health_postgres_failed", exc_info=True)

    overall = "healthy" if redis_status == "ok" and postgres_status == "ok" else "degraded"
    return HealthResponse(status=overall, redis=redis_status, postgres=postgres_status)
