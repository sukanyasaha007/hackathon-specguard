from __future__ import annotations
try:
    import pysqlite3 as sqlite3_override
    import sys
    sys.modules["sqlite3"] = sqlite3_override
except ImportError:
    pass

import chromadb
from sentence_transformers import SentenceTransformer


class SpecRetriever:
    def __init__(self, persist_dir: str = ".chroma_store"):
        self._client = chromadb.PersistentClient(path=persist_dir)
        self._embedder: SentenceTransformer | None = None

    def _get_embedder(self) -> SentenceTransformer:
        if self._embedder is None:
            self._embedder = SentenceTransformer("all-MiniLM-L6-v2")
        return self._embedder

    def query(self, collection_name: str, query: str, k: int = 5) -> list[str]:
        try:
            col = self._client.get_or_create_collection(collection_name)
            embedder = self._get_embedder()
            q_emb = embedder.encode(
                [query], normalize_embeddings=True
            ).tolist()
            n = min(k, col.count())
            results = col.query(query_embeddings=q_emb, n_results=n)
            return results["documents"][0] if results["documents"] else []
        except Exception:
            return []
