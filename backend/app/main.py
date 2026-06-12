"""
FastAPI application entrypoint.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.db.chat_history import init_db
from app.models.schemas import HealthResponse
from app.routers import admin, chat

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    description="Embeddable RAG Chatbot Widget API",
    version="1.0.0",
)

# --- CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


# --- Routers ---
app.include_router(chat.router)
app.include_router(admin.router)


@app.get("/health", response_model=HealthResponse, tags=["health"])
def health_check() -> HealthResponse:
    return HealthResponse(
        app_name=settings.APP_NAME,
        llm_provider=settings.LLM_PROVIDER,
        embedding_provider=settings.EMBEDDING_PROVIDER,
    )


@app.get("/", tags=["health"])
def root() -> dict:
    return {"message": f"{settings.APP_NAME} API is running.", "docs": "/docs"}
