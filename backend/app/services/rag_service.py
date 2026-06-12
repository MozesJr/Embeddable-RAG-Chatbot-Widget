"""
RAG Service.

Pipeline:
1. Retrieve: query ChromaDB untuk mendapatkan chunk paling relevan
   (difilter berdasarkan tenant_id).
2. Augment: susun konteks dari chunk-chunk tersebut.
3. Generate: kirim pertanyaan + konteks ke LLM (via llm_service, pluggable).
4. Citation: kembalikan jawaban beserta daftar sumber dokumen yang dipakai.
"""
from __future__ import annotations

from app.core.config import get_settings
from app.db.chroma_client import get_collection
from app.models.schemas import ChatResponse, SourceCitation
from app.services.llm_service import generate_answer

settings = get_settings()


def retrieve_relevant_chunks(
    query: str,
    tenant_id: str,
    top_k: int | None = None,
) -> list[dict]:
    """
    Query ChromaDB untuk chunk paling relevan dengan `query`,
    difilter hanya untuk dokumen milik `tenant_id`.

    Returns:
        List of dict: {document, metadata, distance}
    """
    top_k = top_k or settings.RETRIEVAL_TOP_K
    collection = get_collection()

    # Jika collection masih kosong, query akan error/return kosong -> handle aman
    if collection.count() == 0:
        return []

    results = collection.query(
        query_texts=[query],
        n_results=top_k,
        where={"tenant_id": tenant_id},
    )

    documents = (results.get("documents") or [[]])[0]
    metadatas = (results.get("metadatas") or [[]])[0]
    distances = (results.get("distances") or [[]])[0]

    chunks = []
    for doc, meta, dist in zip(documents, metadatas, distances):
        chunks.append({"document": doc, "metadata": meta or {}, "distance": dist})

    return chunks


def build_context(chunks: list[dict]) -> str:
    """
    Susun konteks yang akan dikirim ke LLM dari hasil retrieval.
    Setiap chunk diberi label sumber agar LLM bisa "tahu" asal informasi
    (meski tidak diminta menyebutkannya langsung ke user).
    """
    if not chunks:
        return "(Tidak ada informasi relevan ditemukan di basis data dokumen.)"

    parts = []
    for chunk in chunks:
        meta = chunk["metadata"]
        source = meta.get("source", "unknown")
        doc_title = meta.get("doc_title", "")
        parts.append(f"[Sumber: {source} - {doc_title}]\n{chunk['document']}")

    return "\n\n---\n\n".join(parts)


def build_citations(chunks: list[dict], snippet_length: int = 200) -> list[SourceCitation]:
    """
    Susun daftar SourceCitation unik dari hasil retrieval untuk ditampilkan
    sebagai referensi jawaban (mis. "Sumber: faq.md").

    Deduplikasi dilakukan berdasarkan kombinasi (source, chunk_index) agar
    tidak menampilkan citation duplikat jika ada chunk overlap.
    """
    citations: list[SourceCitation] = []
    seen: set[tuple] = set()

    for chunk in chunks:
        meta = chunk["metadata"]
        source = meta.get("source", "unknown")
        chunk_index = meta.get("chunk_index")
        key = (source, chunk_index)

        if key in seen:
            continue
        seen.add(key)

        snippet = chunk["document"]
        if len(snippet) > snippet_length:
            snippet = snippet[:snippet_length].rsplit(" ", 1)[0] + "..."

        citations.append(
            SourceCitation(
                source=source,
                doc_title=meta.get("doc_title"),
                chunk_index=chunk_index,
                snippet=snippet,
                score=round(chunk["distance"], 4) if chunk["distance"] is not None else None,
            )
        )

    return citations


def answer_question(
    message: str,
    tenant_id: str,
    session_id: str,
) -> ChatResponse:
    """
    Pipeline utama RAG: retrieve -> build context -> generate -> citation.
    """
    chunks = retrieve_relevant_chunks(query=message, tenant_id=tenant_id)
    context = build_context(chunks)

    answer_text = generate_answer(question=message, context=context)

    if not answer_text:
        answer_text = (
            "Maaf, saat ini saya belum bisa memproses pertanyaan Anda. "
            "Silakan coba lagi beberapa saat, atau hubungi CS kami untuk bantuan lebih lanjut."
        )

    citations = build_citations(chunks) if chunks else []

    return ChatResponse(
        answer=answer_text,
        sources=citations,
        session_id=session_id,
        tenant_id=tenant_id,
    )
