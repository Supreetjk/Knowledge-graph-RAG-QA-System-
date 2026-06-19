"""
Simple vector store — no chromadb / C compiler required.
Embeddings are stored as a numpy array on disk (pickle) alongside
a JSON file for document text and metadata.
Cosine similarity is used for nearest-neighbour search.
"""

import json
import logging
import os
import pickle
import uuid
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

from backend.config import settings
from backend.services.llm_service import get_embedding

logger = logging.getLogger(__name__)

_EMBEDDINGS_FILE = "embeddings.npy"
_DOCS_FILE = "documents.pkl"


class VectorService:
    def __init__(self):
        self.persist_dir = Path(settings.CHROMA_PERSIST_DIR)
        self.persist_dir.mkdir(parents=True, exist_ok=True)

        self._emb_path = self.persist_dir / _EMBEDDINGS_FILE
        self._doc_path = self.persist_dir / _DOCS_FILE

        self._embeddings: np.ndarray | None = None   # shape (N, D)
        self._documents: List[Dict[str, Any]] = []   # [{id, text, metadata}]

        self._load()
        logger.info(
            f"✅ VectorStore ready — {len(self._documents)} chunks "
            f"in '{self.persist_dir}'"
        )

    # ── Persistence ───────────────────────────────────────────────────────────

    def _load(self):
        if self._emb_path.exists() and self._doc_path.exists():
            try:
                self._embeddings = np.load(str(self._emb_path))
                with open(self._doc_path, "rb") as f:
                    self._documents = pickle.load(f)
            except Exception as e:
                logger.warning(f"Could not load vector store — starting fresh: {e}")
                self._embeddings = None
                self._documents = []

    def _save(self):
        if self._embeddings is not None:
            np.save(str(self._emb_path), self._embeddings)
        with open(self._doc_path, "wb") as f:
            pickle.dump(self._documents, f)

    # ── Write ─────────────────────────────────────────────────────────────────

    def add_documents(
        self,
        chunks: List[str],
        metadatas: List[Dict] | None = None,
    ) -> int:
        added = 0
        new_embeddings: List[List[float]] = []

        for i, chunk in enumerate(chunks):
            if not chunk.strip():
                continue
            try:
                emb = get_embedding(chunk)
                new_embeddings.append(emb)
                self._documents.append(
                    {
                        "id": str(uuid.uuid4()),
                        "text": chunk,
                        "metadata": (
                            metadatas[i]
                            if metadatas and i < len(metadatas)
                            else {"source": "unknown"}
                        ),
                    }
                )
                added += 1
            except Exception as e:
                logger.error(f"Embedding failed for chunk {i}: {e}")

        if new_embeddings:
            new_arr = np.array(new_embeddings, dtype=np.float32)
            if self._embeddings is None:
                self._embeddings = new_arr
            else:
                self._embeddings = np.vstack([self._embeddings, new_arr])
            self._save()

        return added

    # ── Read ──────────────────────────────────────────────────────────────────

    def search(self, query: str, n_results: int = 5) -> List[Dict[str, Any]]:
        if self._embeddings is None or len(self._documents) == 0:
            return []

        q_emb = np.array(get_embedding(query), dtype=np.float32)

        # Cosine similarity
        norms = np.linalg.norm(self._embeddings, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1e-9, norms)
        normed = self._embeddings / norms
        q_norm = q_emb / (np.linalg.norm(q_emb) + 1e-9)

        scores = normed @ q_norm          # (N,)
        top_k = min(n_results, len(scores))
        top_idx = np.argsort(scores)[::-1][:top_k]

        return [
            {
                "text": self._documents[i]["text"],
                "metadata": self._documents[i]["metadata"],
                "score": float(scores[i]),
            }
            for i in top_idx
        ]

    def get_stats(self) -> Dict[str, int]:
        return {"total_chunks": len(self._documents)}

    def clear(self):
        self._embeddings = None
        self._documents = []
        for p in [self._emb_path, self._doc_path]:
            if p.exists():
                p.unlink()
        logger.info("Vector store cleared.")


# ── Singleton ─────────────────────────────────────────────────────────────────

_instance: VectorService | None = None


def get_vector_service() -> VectorService:
    global _instance
    if _instance is None:
        _instance = VectorService()
    return _instance
