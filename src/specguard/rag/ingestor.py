from __future__ import annotations
# Override system sqlite3 with newer version required by chromadb
try:
    import pysqlite3 as sqlite3_override
    import sys
    sys.modules["sqlite3"] = sqlite3_override
except ImportError:
    pass

import chromadb
from sentence_transformers import SentenceTransformer
from langchain_text_splitters import RecursiveCharacterTextSplitter

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 128


class SpecIngestor:
    def __init__(self, persist_dir: str = ".chroma_store"):
        self._client = chromadb.PersistentClient(path=persist_dir)
        self._embedder: SentenceTransformer | None = None

    def _get_embedder(self) -> SentenceTransformer:
        if self._embedder is None:
            self._embedder = SentenceTransformer("all-MiniLM-L6-v2")
        return self._embedder

    def ingest(self, collection_name: str, text: str, metadata: dict | None = None) -> int:
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            separators=["\n\n", "\n", " ", ""],
        )
        chunks = splitter.split_text(text)
        if not chunks:
            return 0

        embedder = self._get_embedder()
        embeddings = embedder.encode(chunks, normalize_embeddings=True).tolist()
        col = self._client.get_or_create_collection(collection_name)
        ids = [f"{collection_name}_chunk_{i}" for i in range(len(chunks))]
        meta = {**(metadata or {}), "source": collection_name}
        col.upsert(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=[meta] * len(chunks),
        )
        return len(chunks)

    def delete_collection(self, collection_name: str) -> None:
        try:
            self._client.delete_collection(collection_name)
        except Exception:
            pass
