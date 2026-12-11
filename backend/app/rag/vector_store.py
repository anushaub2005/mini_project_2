"""Persistent FAISS vector store with ID mapping for add/delete/search."""

import threading
from pathlib import Path
from typing import List, Tuple

import faiss
import numpy as np

from app.config import get_settings


class FaissVectorStore:
    def __init__(self, store_dir: Path, dimension: int = 384) -> None:
        self.store_dir = store_dir
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.index_path = self.store_dir / "faiss.index"
        self.counter_path = self.store_dir / "next_id.txt"
        self.dimension = dimension
        self._lock = threading.Lock()
        self._index = self._load_or_create_index()
        self._next_id = self._load_next_id()

    def _load_or_create_index(self) -> faiss.IndexIDMap2:
        if self.index_path.exists():
            loaded = faiss.read_index(str(self.index_path))
            if isinstance(loaded, faiss.IndexIDMap2):
                return loaded
            if isinstance(loaded, faiss.IndexIDMap):
                return loaded
        base_index = faiss.IndexFlatIP(self.dimension)
        return faiss.IndexIDMap2(base_index)

    def _load_next_id(self) -> int:
        if self.counter_path.exists():
            try:
                return max(1, int(self.counter_path.read_text(encoding="utf-8").strip()))
            except ValueError:
                pass
        return 1

    def _persist(self) -> None:
        faiss.write_index(self._index, str(self.index_path))
        self.counter_path.write_text(str(self._next_id), encoding="utf-8")

    @property
    def total_vectors(self) -> int:
        with self._lock:
            return int(self._index.ntotal)

    def add_embeddings(self, embeddings: np.ndarray) -> List[int]:
        if embeddings.size == 0:
            return []
        if embeddings.ndim == 1:
            embeddings = embeddings.reshape(1, -1)

        embeddings = np.ascontiguousarray(embeddings, dtype=np.float32)

        with self._lock:
            count = embeddings.shape[0]
            if self._index.d != embeddings.shape[1]:
                # Rebuild empty index with matching dimension if needed
                base_index = faiss.IndexFlatIP(embeddings.shape[1])
                self._index = faiss.IndexIDMap2(base_index)
                self.dimension = embeddings.shape[1]

            ids = list(range(self._next_id, self._next_id + count))
            self._next_id += count
            id_array = np.asarray(ids, dtype=np.int64)
            self._index.add_with_ids(embeddings, id_array)
            self._persist()
            return ids

    def remove_ids(self, embedding_ids: List[int]) -> None:
        if not embedding_ids:
            return
        with self._lock:
            if self._index.ntotal == 0:
                return
            id_array = np.asarray(embedding_ids, dtype=np.int64)
            self._index.remove_ids(id_array)
            self._persist()

    def search(self, query_embedding: np.ndarray, top_k: int = 5) -> List[Tuple[int, float]]:
        if query_embedding.ndim == 1:
            query_embedding = query_embedding.reshape(1, -1)
        query_embedding = np.ascontiguousarray(query_embedding, dtype=np.float32)

        with self._lock:
            if self._index.ntotal == 0:
                return []
            k = min(top_k, int(self._index.ntotal))
            scores, ids = self._index.search(query_embedding, k)

        results: List[Tuple[int, float]] = []
        for emb_id, score in zip(ids[0].tolist(), scores[0].tolist()):
            if emb_id != -1:
                results.append((int(emb_id), float(score)))
        return results


_store_instance: FaissVectorStore | None = None
_store_lock = threading.Lock()


def get_vector_store() -> FaissVectorStore:
    global _store_instance
    with _store_lock:
        if _store_instance is None:
            settings = get_settings()
            _store_instance = FaissVectorStore(settings.resolved_vector_store_dir)
        return _store_instance
