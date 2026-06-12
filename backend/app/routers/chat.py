"""
Chat router.

Endpoints:
- POST /api/chat              -> kirim pertanyaan, dapatkan jawaban RAG + citation
- GET  /api/chat/history/{id} -> ambil history percakapan untuk sebuah session
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException

from app.core.config import get_settings
from app.db.chat_history import get_session_history, save_message, to_dict_sources
from app.models.schemas import ChatHistoryItem, ChatHistoryResponse, ChatRequest, ChatResponse
from app.services.rag_service import answer_question

settings = get_settings()

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    """
    Terima pertanyaan dari customer, jalankan RAG pipeline
    (retrieve + generate + citation), simpan ke history, lalu kembalikan jawaban.
    """
    tenant_id = request.tenant_id or settings.DEFAULT_TENANT_ID
    session_id = request.session_id or str(uuid.uuid4())

    # Simpan pesan user ke history
    save_message(
        session_id=session_id,
        tenant_id=tenant_id,
        role="user",
        message=request.message,
    )

    try:
        response = answer_question(
            message=request.message,
            tenant_id=tenant_id,
            session_id=session_id,
        )
    except ConnectionError as exc:
        # Misal: Ollama tidak running
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        # Misal: API key LLM provider belum di-set
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    # Simpan jawaban assistant + sources ke history
    save_message(
        session_id=session_id,
        tenant_id=tenant_id,
        role="assistant",
        message=response.answer,
        sources=[s.model_dump() for s in response.sources],
    )

    return response


@router.get("/history/{session_id}", response_model=ChatHistoryResponse)
def get_chat_history(session_id: str, tenant_id: str | None = None) -> ChatHistoryResponse:
    """Ambil seluruh history percakapan untuk sebuah session_id."""
    resolved_tenant_id = tenant_id or settings.DEFAULT_TENANT_ID

    messages = get_session_history(session_id=session_id, tenant_id=resolved_tenant_id)

    items = [
        ChatHistoryItem(
            id=msg.id,
            session_id=msg.session_id,
            tenant_id=msg.tenant_id,
            role=msg.role,
            message=msg.message,
            sources=to_dict_sources(msg.sources),
            created_at=msg.created_at,
        )
        for msg in messages
    ]

    return ChatHistoryResponse(
        session_id=session_id,
        tenant_id=resolved_tenant_id,
        items=items,
    )
