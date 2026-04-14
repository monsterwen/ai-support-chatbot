"""Knowledge base management: document ingestion, chunking, and retrieval."""

from pathlib import Path
from typing import Optional

import chromadb
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader, TextLoader

from app.config import settings


class KnowledgeBase:
    """Manages document storage and similarity search via ChromaDB."""

    def __init__(self) -> None:
        self._client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
        self._collection = self._client.get_or_create_collection(
            name=settings.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
        )

    # ------------------------------------------------------------------
    # Ingestion
    # ------------------------------------------------------------------

    def add_document(self, file_path: str, source_name: Optional[str] = None) -> int:
        """Load a PDF or TXT file, split it into chunks, and store in ChromaDB.

        Returns the number of chunks added.
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Document not found: {file_path}")

        loader = self._get_loader(path)
        pages = loader.load()
        chunks = self._splitter.split_documents(pages)

        if not chunks:
            return 0

        source = source_name or path.name
        ids = [f"{source}_{i}" for i in range(len(chunks))]
        documents = [chunk.page_content for chunk in chunks]
        metadatas = [{"source": source, "chunk_index": i} for i in range(len(chunks))]

        self._collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
        return len(chunks)

    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------

    def search(self, query: str, top_k: int = 3) -> list[dict]:
        """Return the top-k most relevant chunks for a query."""
        if self._collection.count() == 0:
            return []

        results = self._collection.query(query_texts=[query], n_results=top_k)

        hits: list[dict] = []
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            hits.append({
                "content": doc,
                "source": meta.get("source", "unknown"),
                "score": round(1 - dist, 4),  # cosine distance -> similarity
            })
        return hits

    def get_stats(self) -> dict:
        """Return basic stats about the knowledge base."""
        return {
            "total_chunks": self._collection.count(),
            "collection_name": settings.COLLECTION_NAME,
        }

    def clear(self) -> None:
        """Delete all documents from the collection."""
        self._client.delete_collection(settings.COLLECTION_NAME)
        self._collection = self._client.get_or_create_collection(
            name=settings.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _get_loader(path: Path):
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            return PyPDFLoader(str(path))
        if suffix == ".txt":
            return TextLoader(str(path))
        raise ValueError(f"Unsupported file type: {suffix}. Use PDF or TXT.")
