import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
from chromadb.config import Settings as ChromaSettings
import logging
import re
from typing import List, Dict, Any, Literal
import hashlib
import numpy as np

logger = logging.getLogger(__name__)

# Global ChromaDB client
_client = None
_collection = None
Space = Literal["cosine", "l2", "ip"]


class LocalHashEmbeddingFunction(EmbeddingFunction[Documents]):
    """Offline deterministic dense embedding function (384-dim) requiring no model downloads."""

    def __init__(self, dim: int = 384):
        self.dim = dim

    @staticmethod
    def name() -> str:
        return "local_hash_embedding"

    def default_space(self) -> Space:
        return "cosine"

    def supported_spaces(self) -> List[Space]:
        return ["cosine", "l2", "ip"]

    @staticmethod
    def build_from_config(config: Dict[str, Any]) -> "LocalHashEmbeddingFunction":
        return LocalHashEmbeddingFunction(dim=int(config.get("dim", 384)))

    def get_config(self) -> Dict[str, Any]:
        return {"dim": self.dim}

    def __call__(self, input: Documents) -> Embeddings:
        vectors: List[List[float]] = []
        for text in input:
            vec = np.zeros(self.dim, dtype=np.float32)
            tokens = re.findall(r"[a-z0-9]+", (text or "").lower())
            features = list(tokens)
            for tok in tokens:
                if len(tok) >= 3:
                    features.extend(tok[i : i + 3] for i in range(len(tok) - 2))
            for feat in features:
                digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
                val = int.from_bytes(digest, "little")
                idx = val % self.dim
                sign = 1.0 if ((val >> 63) & 1) == 0 else -1.0
                vec[idx] += sign
            norm = float(np.linalg.norm(vec))
            if norm > 0.0:
                vec /= norm
            else:
                vec[0] = 1.0
            vectors.append(vec.tolist())
        return vectors


async def init_vector_store():
    global _client, _collection
    try:
        # Use persistent local ChromaDB (no server needed for dev)
        _client = chromadb.PersistentClient(
            path="./chroma_data",
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        _collection = _client.get_or_create_collection(
            name="helpdesk_kb",
            metadata={"hnsw:space": "cosine"},
            embedding_function=LocalHashEmbeddingFunction(),
        )
        logger.info(f"ChromaDB ready. Documents in collection: {_collection.count()}")
    except Exception as e:
        logger.error(f"ChromaDB init failed: {e}")
        raise


def get_collection():
    return _collection


async def add_documents(texts: List[str], metadatas: List[Dict], ids: List[str] = None):
    """Add documents to ChromaDB using built-in embedding."""
    collection = get_collection()
    if not ids:
        ids = [hashlib.md5(t.encode()).hexdigest()[:16] for t in texts]

    # ChromaDB handles embedding via default embedding function
    collection.upsert(documents=texts, metadatas=metadatas, ids=ids)
    logger.info(f"Added {len(texts)} documents to vector store")


async def similarity_search(query: str, n_results: int = 5, where: Dict = None) -> List[Dict[str, Any]]:
    """Search for similar documents."""
    collection = get_collection()
    kwargs = {"query_texts": [query], "n_results": min(n_results, max(1, collection.count()))}
    if where:
        kwargs["where"] = where

    results = collection.query(**kwargs)

    docs = []
    if results["documents"] and results["documents"][0]:
        for i, doc in enumerate(results["documents"][0]):
            docs.append(
                {
                    "content": doc,
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                    "distance": results["distances"][0][i] if results["distances"] else 1.0,
                    "id": results["ids"][0][i] if results["ids"] else "",
                }
            )
    return docs


def get_doc_count() -> int:
    collection = get_collection()
    return collection.count() if collection else 0
