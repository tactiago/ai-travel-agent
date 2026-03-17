import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import structlog

from app.config import settings
from app.core.logging import configure_logging
from app.rag.ingest import ingest_documents, load_documents, split_documents
from app.rag.vector_store import get_embeddings, get_pg_engine, init_vector_store

logger = structlog.get_logger()

DOCUMENTS_DIR = str(Path(__file__).resolve().parent.parent / "knowledge_base" / "documents")


async def main() -> None:
    configure_logging()
    logger.info("starting_ingestion", documents_dir=DOCUMENTS_DIR)

    engine = get_pg_engine(settings.postgres_url)
    embeddings = get_embeddings()
    store = await init_vector_store(engine, embeddings)

    docs = load_documents(DOCUMENTS_DIR)
    if not docs:
        logger.warning("no_documents_found", directory=DOCUMENTS_DIR)
        return

    chunks = split_documents(
        docs,
        chunk_size=settings.rag_chunk_size,
        chunk_overlap=settings.rag_chunk_overlap,
    )

    total = ingest_documents(store, chunks)
    logger.info("ingestion_complete", total_chunks=total)


if __name__ == "__main__":
    asyncio.run(main())
