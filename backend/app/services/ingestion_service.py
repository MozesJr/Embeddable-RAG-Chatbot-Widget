"""
Ingestion service.

Bertugas:
1. Load dokumen (txt/markdown/pdf) dari path.
2. Chunking menggunakan RecursiveCharacterTextSplitter (LangChain).
3. Simpan setiap chunk ke ChromaDB dengan metadata:
   - source: nama file asal dokumen (untuk citation)
   - tenant_id: isolasi data antar tenant (multi-tenant ready)
   - chunk_index: urutan chunk dalam dokumen
   - doc_title: judul dokumen (heading pertama, jika ada)

Reusable untuk:
- Script ingestion dummy data (scripts/ingest_dummy_data.py)
- Admin endpoint upload dokumen (routers/admin.py)
"""
from __future__ import annotations

import os
import uuid
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from app.core.config import get_settings
from app.db.chroma_client import get_collection

settings = get_settings()

SUPPORTED_EXTENSIONS = {".txt", ".md", ".markdown", ".pdf"}


def _read_text_file(file_path: str) -> str:
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()


def _read_pdf_file(file_path: str) -> str:
    reader = PdfReader(file_path)
    pages_text = []
    for page in reader.pages:
        text = page.extract_text() or ""
        pages_text.append(text)
    return "\n\n".join(pages_text)


def load_document_text(file_path: str) -> str:
    """Load isi dokumen sebagai plain text berdasarkan ekstensi file."""
    ext = Path(file_path).suffix.lower()

    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Format file '{ext}' tidak didukung. "
            f"Format yang didukung: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    if ext == ".pdf":
        return _read_pdf_file(file_path)

    return _read_text_file(file_path)


def extract_doc_title(text: str, fallback: str) -> str:
    """Ambil judul dokumen dari heading markdown pertama (# Judul), atau fallback ke nama file."""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            return stripped.lstrip("#").strip()
    return fallback


def chunk_text(text: str) -> list[str]:
    """Split text menjadi chunks menggunakan RecursiveCharacterTextSplitter."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        separators=["\n## ", "\n### ", "\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_text(text)
    # buang chunk kosong/whitespace-only
    return [c.strip() for c in chunks if c.strip()]


def ingest_document(
    file_path: str,
    tenant_id: str | None = None,
    source_name: str | None = None,
    document_id: str | None = None,
) -> dict:
    """
    Ingest satu dokumen: load -> chunk -> simpan ke ChromaDB.

    Args:
        file_path: path ke file dokumen di disk.
        tenant_id: ID tenant pemilik dokumen (default: DEFAULT_TENANT_ID dari config).
        source_name: nama sumber yang ditampilkan untuk citation
                      (default: nama file).
        document_id: ID unik dokumen, dipakai sebagai prefix chunk id
                      (default: generate uuid4). Berguna untuk re-ingest/replace.

    Returns:
        dict berisi ringkasan hasil ingestion (document_id, jumlah chunk, dll).
    """
    tenant_id = tenant_id or settings.DEFAULT_TENANT_ID
    source_name = source_name or Path(file_path).name
    document_id = document_id or str(uuid.uuid4())

    raw_text = load_document_text(file_path)
    if not raw_text.strip():
        raise ValueError(f"Dokumen '{source_name}' kosong atau gagal dibaca.")

    doc_title = extract_doc_title(raw_text, fallback=Path(source_name).stem)
    chunks = chunk_text(raw_text)

    if not chunks:
        raise ValueError(f"Dokumen '{source_name}' tidak menghasilkan chunk apapun.")

    collection = get_collection()

    ids = [f"{document_id}_chunk_{i}" for i in range(len(chunks))]
    metadatas = [
        {
            "tenant_id": tenant_id,
            "source": source_name,
            "doc_title": doc_title,
            "document_id": document_id,
            "chunk_index": i,
            "total_chunks": len(chunks),
        }
        for i in range(len(chunks))
    ]

    collection.add(
        ids=ids,
        documents=chunks,
        metadatas=metadatas,
    )

    return {
        "document_id": document_id,
        "source": source_name,
        "doc_title": doc_title,
        "tenant_id": tenant_id,
        "chunk_count": len(chunks),
    }


def ingest_directory(
    dir_path: str,
    tenant_id: str | None = None,
) -> list[dict]:
    """
    Ingest semua dokumen yang didukung di dalam sebuah folder.
    Setiap file diberi document_id deterministik berdasarkan nama file,
    sehingga re-run script ingestion akan menghasilkan id yang sama
    (memudahkan replace/upsert saat re-ingest).
    """
    results = []
    dir_path_obj = Path(dir_path)

    if not dir_path_obj.exists():
        raise FileNotFoundError(f"Folder '{dir_path}' tidak ditemukan.")

    for file_path in sorted(dir_path_obj.iterdir()):
        if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        # document_id deterministik dari nama file -> memudahkan re-ingest
        document_id = file_path.stem.lower().replace(" ", "_")

        # Hapus chunk lama dengan document_id yang sama (jika re-ingest)
        delete_document(document_id)

        result = ingest_document(
            file_path=str(file_path),
            tenant_id=tenant_id,
            source_name=file_path.name,
            document_id=document_id,
        )
        results.append(result)

    return results


def delete_document(document_id: str) -> None:
    """Hapus semua chunk milik sebuah document_id dari ChromaDB (untuk re-ingest/replace)."""
    collection = get_collection()
    try:
        collection.delete(where={"document_id": document_id})
    except Exception:
        # collection mungkin masih kosong / document_id belum ada, aman diabaikan
        pass


def list_documents(tenant_id: str | None = None) -> list[dict]:
    """
    List dokumen unik yang sudah di-ingest (group by document_id),
    untuk ditampilkan di admin panel.
    """
    collection = get_collection()
    where = {"tenant_id": tenant_id} if tenant_id else None

    data = collection.get(where=where, include=["metadatas"])
    metadatas = data.get("metadatas", []) or []

    seen: dict[str, dict] = {}
    for meta in metadatas:
        doc_id = meta.get("document_id")
        if doc_id and doc_id not in seen:
            seen[doc_id] = {
                "document_id": doc_id,
                "source": meta.get("source"),
                "doc_title": meta.get("doc_title"),
                "tenant_id": meta.get("tenant_id"),
                "total_chunks": meta.get("total_chunks"),
            }

    return list(seen.values())
