"""
Admin router.

Endpoints:
- POST   /api/admin/documents          -> upload dokumen baru (PDF/TXT/MD), trigger ingestion
- GET    /api/admin/documents          -> list dokumen yang sudah di-index
- DELETE /api/admin/documents/{doc_id} -> hapus dokumen (semua chunks) dari ChromaDB
- GET    /api/admin/chat-sessions      -> list sesi chat (untuk dilihat history-nya)
- GET    /api/admin/chat-history/{id} -> detail history sebuah sesi (reuse dari chat router)
"""
from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, Query, UploadFile

from app.core.config import get_settings
from app.db.chat_history import list_sessions
from app.models.schemas import (
    ChatHistoryResponse,
    DocumentDeleteResponse,
    DocumentInfo,
    DocumentListResponse,
    DocumentUploadResponse,
)
from app.routers.chat import get_chat_history
from app.services.ingestion_service import (
    SUPPORTED_EXTENSIONS,
    delete_document,
    ingest_document,
    list_documents,
)

settings = get_settings()

router = APIRouter(prefix="/api/admin", tags=["admin"])

# Folder untuk menyimpan file dokumen yang di-upload via admin panel
UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "uploaded_docs"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# ------------------------------------------------------------------
# Document management
# ------------------------------------------------------------------
@router.post("/documents", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(..., description="File dokumen (.pdf, .txt, .md)"),
    tenant_id: str | None = Query(default=None, description="ID tenant pemilik dokumen"),
) -> DocumentUploadResponse:
    """
    Upload dokumen baru (PDF/TXT/Markdown), simpan ke disk, lalu jalankan
    ingestion (chunking + embedding) ke ChromaDB.

    Jika file dengan nama yang sama sudah pernah di-upload sebelumnya,
    dokumen lama akan di-replace (chunk lama dihapus, lalu di-ingest ulang).
    """
    resolved_tenant_id = tenant_id or settings.DEFAULT_TENANT_ID

    ext = Path(file.filename or "").suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Format file '{ext}' tidak didukung. "
                f"Format yang didukung: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
            ),
        )

    # document_id deterministik dari nama file -> upload ulang akan replace dokumen lama
    safe_filename = Path(file.filename or "document").name
    document_id = Path(safe_filename).stem.lower().replace(" ", "_")

    dest_path = UPLOAD_DIR / safe_filename
    try:
        with dest_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    finally:
        await file.close()

    # Hapus chunk lama (jika ada) sebelum re-ingest, supaya tidak ada duplikat
    delete_document(document_id)

    try:
        result = ingest_document(
            file_path=str(dest_path),
            tenant_id=resolved_tenant_id,
            source_name=safe_filename,
            document_id=document_id,
        )
    except ValueError as exc:
        # Dokumen kosong / gagal di-parse -> hapus file yang sudah ke-copy
        dest_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return DocumentUploadResponse(
        document_id=result["document_id"],
        source=result["source"],
        doc_title=result["doc_title"],
        tenant_id=result["tenant_id"],
        chunk_count=result["chunk_count"],
    )


@router.get("/documents", response_model=DocumentListResponse)
def get_documents(
    tenant_id: str | None = Query(default=None, description="Filter berdasarkan tenant_id"),
) -> DocumentListResponse:
    """List semua dokumen yang sudah di-index di ChromaDB (group by document_id)."""
    resolved_tenant_id = tenant_id or settings.DEFAULT_TENANT_ID

    docs = list_documents(tenant_id=resolved_tenant_id)

    return DocumentListResponse(
        tenant_id=resolved_tenant_id,
        documents=[DocumentInfo(**doc) for doc in docs],
    )


@router.delete("/documents/{document_id}", response_model=DocumentDeleteResponse)
def remove_document(document_id: str) -> DocumentDeleteResponse:
    """
    Hapus dokumen (semua chunks-nya) dari ChromaDB berdasarkan document_id.
    File asli di disk (jika ada, dari hasil upload) juga akan dihapus.
    """
    # Cek dulu apakah document_id memang ada
    existing = list_documents()
    matching = [d for d in existing if d["document_id"] == document_id]

    if not matching:
        raise HTTPException(status_code=404, detail=f"Dokumen dengan ID '{document_id}' tidak ditemukan.")

    delete_document(document_id)

    # Hapus file fisik di UPLOAD_DIR jika ada (best-effort, cocokkan berdasarkan stem nama)
    for f in UPLOAD_DIR.iterdir():
        if f.stem.lower().replace(" ", "_") == document_id:
            f.unlink(missing_ok=True)

    return DocumentDeleteResponse(document_id=document_id)


# ------------------------------------------------------------------
# Chat history
# ------------------------------------------------------------------
@router.get("/chat-sessions")
def get_chat_sessions(
    tenant_id: str | None = Query(default=None, description="Filter berdasarkan tenant_id"),
    limit: int = Query(default=50, ge=1, le=200, description="Jumlah maksimal sesi yang ditampilkan"),
) -> dict:
    """
    List sesi chat (session_id) beserta preview pesan terakhir,
    untuk ditampilkan sebagai daftar percakapan di admin panel.
    """
    resolved_tenant_id = tenant_id or settings.DEFAULT_TENANT_ID
    sessions = list_sessions(tenant_id=resolved_tenant_id, limit=limit)

    return {"tenant_id": resolved_tenant_id, "sessions": sessions}


@router.get("/chat-history/{session_id}", response_model=ChatHistoryResponse)
def get_admin_chat_history(session_id: str, tenant_id: str | None = None) -> ChatHistoryResponse:
    """Detail history sebuah sesi chat (reuse logic dari chat router)."""
    return get_chat_history(session_id=session_id, tenant_id=tenant_id)
