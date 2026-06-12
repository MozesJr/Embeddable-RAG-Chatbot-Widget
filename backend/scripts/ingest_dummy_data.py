"""
Script untuk ingest semua dokumen dummy "Toko Elektronik Maju Jaya"
ke ChromaDB.

Cara jalan (dari folder backend/):
    python -m scripts.ingest_dummy_data

Atau di dalam container:
    docker compose exec backend python -m scripts.ingest_dummy_data
"""
import sys
from pathlib import Path

# Pastikan 'app' module bisa di-import saat script dijalankan langsung
sys.path.append(str(Path(__file__).resolve().parent.parent))

from app.core.config import get_settings  # noqa: E402
from app.services.ingestion_service import ingest_directory  # noqa: E402

settings = get_settings()

DUMMY_DOCS_DIR = Path(__file__).resolve().parent.parent / "data" / "dummy_docs"


def main() -> None:
    print(f"📂 Membaca dokumen dari: {DUMMY_DOCS_DIR}")
    print(f"🏷️  Tenant ID         : {settings.DEFAULT_TENANT_ID}")
    print(f"🧩 Embedding provider : {settings.EMBEDDING_PROVIDER}")
    print(f"📦 ChromaDB path      : {settings.CHROMA_PERSIST_DIR}")
    print(f"📚 Collection         : {settings.CHROMA_COLLECTION_NAME}")
    print("-" * 50)

    results = ingest_directory(
        dir_path=str(DUMMY_DOCS_DIR),
        tenant_id=settings.DEFAULT_TENANT_ID,
    )

    if not results:
        print("⚠️  Tidak ada dokumen yang ditemukan/di-ingest.")
        return

    total_chunks = 0
    for r in results:
        total_chunks += r["chunk_count"]
        print(
            f"✅ {r['source']:<35} -> document_id='{r['document_id']}', "
            f"judul='{r['doc_title']}', chunks={r['chunk_count']}"
        )

    print("-" * 50)
    print(f"🎉 Selesai! {len(results)} dokumen, total {total_chunks} chunks tersimpan di ChromaDB.")


if __name__ == "__main__":
    main()
