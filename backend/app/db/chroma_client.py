"""
ChromaDB client setup + embedding function factory.

- Embedding bisa "local" (sentence-transformers, jalan di CPU/GPU, gratis)
  atau "openai" (text-embedding-3-small via OpenAI API).
- Collection di-create dengan embedding_function yang sesuai konfigurasi,
  jadi ChromaDB otomatis handle embed saat add() & query().
"""
import chromadb
from chromadb.api.models.Collection import Collection
from chromadb.utils import embedding_functions

from app.core.config import get_settings

settings = get_settings()

_client: chromadb.ClientAPI | None = None


def get_chroma_client() -> chromadb.ClientAPI:
    """Singleton persistent ChromaDB client (embedded, local file storage)."""
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
    return _client


def get_embedding_function():
    """
    Factory embedding function sesuai EMBEDDING_PROVIDER di .env.

    - "local"  -> sentence-transformers (default, gratis, CPU/GPU)
    - "openai" -> OpenAI embeddings API (butuh OPENAI_API_KEY)
    """
    if settings.EMBEDDING_PROVIDER == "openai":
        if not settings.OPENAI_API_KEY:
            raise ValueError(
                "EMBEDDING_PROVIDER=openai tapi OPENAI_API_KEY belum di-set di .env"
            )
        return embedding_functions.OpenAIEmbeddingFunction(
            api_key=settings.OPENAI_API_KEY,
            model_name=settings.EMBEDDING_MODEL_OPENAI,
        )

    # default: local sentence-transformers
    return embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=settings.EMBEDDING_MODEL_LOCAL
    )


def get_collection(collection_name: str | None = None) -> Collection:
    """
    Get (atau create) ChromaDB collection dengan embedding function yang
    sudah dikonfigurasi. Satu collection dipakai bersama untuk semua tenant,
    isolasi antar tenant dilakukan via metadata filter `tenant_id`.
    """
    client = get_chroma_client()
    name = collection_name or settings.CHROMA_COLLECTION_NAME
    return client.get_or_create_collection(
        name=name,
        embedding_function=get_embedding_function(),
        metadata={"hnsw:space": "cosine"},
    )
