from pathlib import Path

import structlog
from langchain_core.documents import Document
from langchain_postgres import PGVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter

logger = structlog.get_logger()


def load_documents(directory: str) -> list[Document]:
    docs: list[Document] = []
    dir_path = Path(directory)

    for txt_file in sorted(dir_path.glob("*.txt")):
        content = txt_file.read_text(encoding="utf-8")
        docs.append(Document(page_content=content, metadata={"source": txt_file.name}))
        logger.info("loaded_document", source=txt_file.name, chars=len(content))

    return docs


def split_documents(
    docs: list[Document],
    chunk_size: int,
    chunk_overlap: int,
) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    chunks = splitter.split_documents(docs)
    logger.info("split_documents", original=len(docs), chunks=len(chunks))
    return chunks


def ingest_documents(store: PGVectorStore, docs: list[Document]) -> int:
    store.add_documents(docs)
    logger.info("ingested_documents", count=len(docs))
    return len(docs)


async def get_ingested_sources(postgres_url: str, table_name: str = "faq_documents") -> set[str]:
    import psycopg

    dsn = postgres_url.replace("postgresql+psycopg://", "postgresql://")
    async with await psycopg.AsyncConnection.connect(dsn) as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                f"SELECT DISTINCT langchain_metadata->>'source' FROM {table_name}"  # noqa: S608
            )
            rows = await cur.fetchall()
            return {row[0] for row in rows if row[0]}


async def auto_ingest_if_needed(
    store: PGVectorStore,
    documents_dir: str,
    postgres_url: str,
    chunk_size: int,
    chunk_overlap: int,
) -> None:
    existing = await get_ingested_sources(postgres_url)

    all_docs = load_documents(documents_dir)
    new_docs = [d for d in all_docs if d.metadata["source"] not in existing]

    if not new_docs:
        logger.info(
            "auto_ingest_skipped",
            reason="all_documents_already_ingested",
            existing_sources=len(existing),
        )
        return

    logger.info(
        "auto_ingest_starting",
        new=len(new_docs),
        skipped=len(all_docs) - len(new_docs),
    )

    chunks = split_documents(new_docs, chunk_size, chunk_overlap)
    ingest_documents(store, chunks)
    logger.info("auto_ingest_complete", new_sources=len(new_docs), total_chunks=len(chunks))
