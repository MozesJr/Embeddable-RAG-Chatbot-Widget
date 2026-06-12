"""
LLM Service - pluggable LLM provider.

Mendukung 3 provider melalui konfigurasi LLM_PROVIDER di .env:
- "openai"    -> OpenAI Chat Completions API
- "anthropic" -> Anthropic Messages API
- "ollama"    -> Ollama local LLM (REST API)

Semua provider diakses melalui satu fungsi `generate_answer()` dengan
interface yang sama, sehingga RAGService tidak perlu tahu detail provider.
"""
from __future__ import annotations

import httpx

from app.core.config import get_settings

settings = get_settings()


SYSTEM_PROMPT_TEMPLATE = """Kamu adalah customer service AI untuk "{app_name}".

Tugasmu adalah menjawab pertanyaan customer HANYA berdasarkan informasi yang \
diberikan pada bagian KONTEKS di bawah ini. Ikuti aturan berikut:

1. Jawab dengan bahasa Indonesia yang ramah, sopan, dan profesional, seperti customer service toko.
2. Gunakan HANYA informasi dari KONTEKS. Jangan mengarang informasi (harga, kebijakan, dll) yang tidak ada di KONTEKS.
3. Jika informasi yang ditanyakan tidak ditemukan di KONTEKS, katakan dengan jujur bahwa kamu belum memiliki informasi tersebut, dan sarankan customer menghubungi CS toko untuk informasi lebih lanjut.
4. Jawaban harus ringkas, jelas, dan langsung menjawab pertanyaan. Gunakan poin-poin jika relevan (misalnya untuk daftar produk/harga).
5. Jangan menyebutkan kata "konteks", "dokumen", "chunk", atau detail teknis lainnya kepada customer. Cukup jawab seolah kamu memang tahu informasi tersebut.

KONTEKS:
{context}
"""


def build_system_prompt(context: str) -> str:
    return SYSTEM_PROMPT_TEMPLATE.format(app_name=settings.APP_NAME, context=context)


def generate_answer(question: str, context: str) -> str:
    """
    Generate jawaban dari LLM berdasarkan pertanyaan & konteks (retrieved chunks).
    Provider ditentukan dari settings.LLM_PROVIDER.
    """
    system_prompt = build_system_prompt(context)

    if settings.LLM_PROVIDER == "openai":
        return _generate_openai(system_prompt, question)
    elif settings.LLM_PROVIDER == "anthropic":
        return _generate_anthropic(system_prompt, question)
    elif settings.LLM_PROVIDER == "ollama":
        return _generate_ollama(system_prompt, question)

    raise ValueError(f"LLM_PROVIDER '{settings.LLM_PROVIDER}' tidak dikenali.")


# ------------------------------------------------------------------
# Provider implementations
# ------------------------------------------------------------------
def _generate_openai(system_prompt: str, question: str) -> str:
    from openai import OpenAI

    if not settings.OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY belum di-set di .env, padahal LLM_PROVIDER=openai")

    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    response = client.chat.completions.create(
        model=settings.OPENAI_MODEL,
        temperature=settings.LLM_TEMPERATURE,
        max_tokens=settings.LLM_MAX_TOKENS,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
    )
    return (response.choices[0].message.content or "").strip()


def _generate_anthropic(system_prompt: str, question: str) -> str:
    from anthropic import Anthropic

    if not settings.ANTHROPIC_API_KEY:
        raise ValueError("ANTHROPIC_API_KEY belum di-set di .env, padahal LLM_PROVIDER=anthropic")

    client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    response = client.messages.create(
        model=settings.ANTHROPIC_MODEL,
        max_tokens=settings.LLM_MAX_TOKENS,
        temperature=settings.LLM_TEMPERATURE,
        system=system_prompt,
        messages=[{"role": "user", "content": question}],
    )

    text_blocks = [block.text for block in response.content if block.type == "text"]
    return "".join(text_blocks).strip()


def _generate_ollama(system_prompt: str, question: str) -> str:
    """Call Ollama local LLM via REST API (/api/chat)."""
    url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/chat"

    payload = {
        "model": settings.OLLAMA_MODEL,
        "stream": False,
        "options": {
            "temperature": settings.LLM_TEMPERATURE,
            "num_predict": settings.LLM_MAX_TOKENS,
        },
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
    }

    try:
        with httpx.Client(timeout=120.0) as client:
            response = client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
    except httpx.ConnectError as exc:
        raise ConnectionError(
            f"Tidak dapat terhubung ke Ollama di '{settings.OLLAMA_BASE_URL}'. "
            f"Pastikan Ollama sudah running dan model '{settings.OLLAMA_MODEL}' sudah di-pull."
        ) from exc

    return data.get("message", {}).get("content", "").strip()
