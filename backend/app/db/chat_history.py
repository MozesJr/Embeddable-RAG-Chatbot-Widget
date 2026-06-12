"""
Database setup untuk chat history (SQLite, via SQLAlchemy).

Disimpan terpisah dari ChromaDB karena chat history adalah data terstruktur
(relational) yang berbeda kebutuhan query-nya dari vector store.
"""
from __future__ import annotations

import json
from datetime import datetime

from sqlalchemy import JSON, Column, DateTime, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DATABASE_URL = "sqlite:///./chat_history.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},  # diperlukan untuk SQLite + multi-thread (FastAPI)
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


class ChatMessage(Base):
    """Satu baris = satu pesan (dari user atau assistant) dalam sebuah session chat."""

    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True, nullable=False)
    tenant_id = Column(String, index=True, nullable=False)
    role = Column(String, nullable=False)  # "user" | "assistant"
    message = Column(Text, nullable=False)
    sources = Column(JSON, nullable=True)  # list[dict] SourceCitation, hanya untuk role="assistant"
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


def init_db() -> None:
    """Create semua tabel jika belum ada. Dipanggil saat startup app."""
    Base.metadata.create_all(bind=engine)


def get_db_session() -> Session:
    """Dependency-friendly DB session (dipakai via context manager di service layer)."""
    return SessionLocal()


def save_message(
    session_id: str,
    tenant_id: str,
    role: str,
    message: str,
    sources: list[dict] | None = None,
) -> ChatMessage:
    db = get_db_session()
    try:
        chat_message = ChatMessage(
            session_id=session_id,
            tenant_id=tenant_id,
            role=role,
            message=message,
            sources=sources or [],
        )
        db.add(chat_message)
        db.commit()
        db.refresh(chat_message)
        return chat_message
    finally:
        db.close()


def get_session_history(session_id: str, tenant_id: str) -> list[ChatMessage]:
    db = get_db_session()
    try:
        return (
            db.query(ChatMessage)
            .filter(
                ChatMessage.session_id == session_id,
                ChatMessage.tenant_id == tenant_id,
            )
            .order_by(ChatMessage.created_at.asc())
            .all()
        )
    finally:
        db.close()


def list_sessions(tenant_id: str, limit: int = 50) -> list[dict]:
    """
    List session_id unik beserta preview pesan pertama & terakhir,
    untuk ditampilkan di admin panel (chat history list).
    """
    db = get_db_session()
    try:
        messages = (
            db.query(ChatMessage)
            .filter(ChatMessage.tenant_id == tenant_id)
            .order_by(ChatMessage.created_at.desc())
            .all()
        )
    finally:
        db.close()

    sessions: dict[str, dict] = {}
    for msg in messages:
        sid = msg.session_id
        if sid not in sessions:
            sessions[sid] = {
                "session_id": sid,
                "tenant_id": tenant_id,
                "last_message": msg.message,
                "last_role": msg.role,
                "last_created_at": msg.created_at,
                "message_count": 0,
            }
        sessions[sid]["message_count"] += 1

    return list(sessions.values())[:limit]


def to_dict_sources(sources_json) -> list[dict]:
    """Helper: normalisasi kolom JSON sources menjadi list[dict]."""
    if not sources_json:
        return []
    if isinstance(sources_json, str):
        try:
            return json.loads(sources_json)
        except json.JSONDecodeError:
            return []
    return sources_json
