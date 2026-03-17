from unittest.mock import MagicMock

from langchain_core.documents import Document

from app.rag.ingest import ingest_documents, load_documents, split_documents


async def test_load_documents(tmp_path):
    (tmp_path / "doc1.txt").write_text("Documento um", encoding="utf-8")
    (tmp_path / "doc2.txt").write_text("Documento dois", encoding="utf-8")
    (tmp_path / "ignore.pdf").write_text("Não carregar", encoding="utf-8")

    docs = load_documents(str(tmp_path))

    assert len(docs) == 2
    assert docs[0].page_content == "Documento dois" or docs[0].page_content == "Documento um"
    assert all(doc.metadata["source"].endswith(".txt") for doc in docs)


async def test_split_documents():
    docs = [Document(page_content="palavra " * 500, metadata={"source": "test.txt"})]

    chunks = split_documents(docs, chunk_size=100, chunk_overlap=20)

    assert len(chunks) > 1
    assert all(len(chunk.page_content) <= 200 for chunk in chunks)


async def test_ingest_documents():
    store = MagicMock()
    docs = [
        Document(page_content="Doc 1", metadata={"source": "a.txt"}),
        Document(page_content="Doc 2", metadata={"source": "b.txt"}),
    ]

    count = ingest_documents(store, docs)

    assert count == 2
    store.add_documents.assert_called_once_with(docs)
