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
