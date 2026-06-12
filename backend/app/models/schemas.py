"""
Pydantic models / schemas untuk request & response API.
"""
from datetime import datetime

from pydantic import BaseModel, Field


# ------------------------------------------------------------------
# Chat
# ------------------------------------------------------------------
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="Pertanyaan dari user/customer")
    tenant_id: str | None = Field(
        default=None, description="ID tenant (default: DEFAULT_TENANT_ID dari config)"
    )
    session_id: str | None = Field(
        default=None,
        description="ID sesi chat, digunakan untuk grouping history. "
        "Jika tidak diisi, akan digenerate otomatis.",
    )


class SourceCitation(BaseModel):
    source: str = Field(..., description="Nama file/dokumen sumber, mis. 'faq.md'")
    doc_title: str | None = Field(default=None, description="Judul dokumen sumber")
    chunk_index: int | None = Field(default=None, description="Index chunk dalam dokumen")
    snippet: str = Field(..., description="Potongan teks relevan yang dipakai sebagai konteks")
    score: float | None = Field(default=None, description="Skor relevansi (semakin kecil = lebih relevan, cosine distance)")


class ChatResponse(BaseModel):
    answer: str = Field(..., description="Jawaban dari chatbot")
    sources: list[SourceCitation] = Field(
        default_factory=list, description="Daftar sumber dokumen yang dipakai sebagai referensi jawaban"
    )
    session_id: str = Field(..., description="ID sesi chat (digenerate jika belum ada)")
    tenant_id: str = Field(..., description="ID tenant yang menangani chat ini")


# ------------------------------------------------------------------
# Chat History
# ------------------------------------------------------------------
class ChatHistoryItem(BaseModel):
    id: int
    session_id: str
    tenant_id: str
    role: str  # "user" | "assistant"
    message: str
    sources: list[SourceCitation] = Field(default_factory=list)
    created_at: datetime


class ChatHistoryResponse(BaseModel):
    session_id: str
    tenant_id: str
    items: list[ChatHistoryItem]


# ------------------------------------------------------------------
# Document Management (Admin)
# ------------------------------------------------------------------
class DocumentInfo(BaseModel):
    document_id: str
    source: str
    doc_title: str | None = None
    tenant_id: str
    total_chunks: int | None = None


class DocumentUploadResponse(BaseModel):
    document_id: str
    source: str
    doc_title: str | None = None
    tenant_id: str
    chunk_count: int
    message: str = "Dokumen berhasil di-ingest."


class DocumentListResponse(BaseModel):
    tenant_id: str
    documents: list[DocumentInfo]


class DocumentDeleteResponse(BaseModel):
    document_id: str
    message: str = "Dokumen berhasil dihapus."


# ------------------------------------------------------------------
# Health
# ------------------------------------------------------------------
class HealthResponse(BaseModel):
    status: str = "ok"
    app_name: str
    llm_provider: str
    embedding_provider: str
