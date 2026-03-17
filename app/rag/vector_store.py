import structlog
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGEngine, PGVectorStore
from sqlalchemy.exc import ProgrammingError

from app.config import settings

logger = structlog.get_logger()

TABLE_NAME = "faq_documents"
VECTOR_SIZE = 1536


def get_embeddings() -> OpenAIEmbeddings:
    return OpenAIEmbeddings(
        model=settings.embedding_model,
        openai_api_key=settings.openai_api_key,
    )


def get_pg_engine(postgres_url: str) -> PGEngine:
    return PGEngine.from_connection_string(url=postgres_url)


async def init_vector_store(engine: PGEngine, embeddings: OpenAIEmbeddings) -> PGVectorStore:
    try:
        await engine.ainit_vectorstore_table(
            table_name=TABLE_NAME,
            vector_size=VECTOR_SIZE,
            overwrite_existing=False,
        )
    except ProgrammingError as e:
        if "already exists" not in str(e):
            raise
        logger.info("vector_store_table_exists", table=TABLE_NAME)
    else:
        logger.info("vector_store_table_ready", table=TABLE_NAME)
    return await PGVectorStore.create(
        engine=engine,
        table_name=TABLE_NAME,
        embedding_service=embeddings,
    )
