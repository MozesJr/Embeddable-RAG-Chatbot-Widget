# Embeddable RAG Chatbot Widget

A white-label, embeddable AI customer service chatbot powered by Retrieval-Augmented Generation (RAG). Drop a single `<script>` tag into any website to give visitors an AI assistant that answers questions based on your business documents — product catalogs, FAQs, policies, store info, and more.

Built as a sellable product for local SMEs/UMKM: each client gets their own knowledge base, a customizable chat widget matching their branding, and an admin panel to manage documents and review conversations.

---

## Demo

> 📸 _Screenshot placeholder — replace with an actual screenshot of the widget embedded on the demo page (`frontend-widget/public/demo.html`), showing the chat bubble open with a sample conversation and source citations._

**Demo use case:** "Toko Elektronik Maju Jaya" — a fictional electronics store with dummy documents covering:

- Product catalog (TVs, ACs, refrigerators with prices & specs)
- FAQ (ordering, payment, shipping)
- Warranty & return policy
- Store info (address, hours, contact)

Try asking the demo bot:

- "Berapa harga AC 1 PK?"
- "Bagaimana cara klaim garansi?"
- "Jam operasional toko kapan?"

---

## Architecture Overview

┌─────────────────┐ ┌──────────────────┐ ┌─────────────────┐
│ Embeddable │ │ FastAPI │ │ ChromaDB │
│ Chat Widget │─────▶│ Backend │─────▶│ (Vector Store) │
│ (Vue 3, IIFE) │ HTTP │ /api/chat │ │ embedded/local │
└─────────────────┘ │ /api/admin/\* │ └─────────────────┘
│ │
┌─────────────────┐ │ │ ┌─────────────────┐
│ Admin Panel │─────▶│ │─────▶│ SQLite │
│ (Vue 3 SPA) │ HTTP │ │ │ (Chat History) │
└─────────────────┘ └─────────┬─────────┘ └─────────────────┘
│
▼
┌──────────────────┐
│ Pluggable LLM │
│ OpenAI / │
│ Anthropic / │
│ Ollama │
└──────────────────┘

### RAG Pipeline (`POST /api/chat`)

1. **Ingestion** (one-time / on document upload): documents (`.pdf`, `.txt`, `.md`) are loaded, split into overlapping chunks via `RecursiveCharacterTextSplitter`, and embedded into ChromaDB with metadata (`tenant_id`, `source`, `doc_title`, `chunk_index`).
2. **Retrieve**: the user's question is embedded and ChromaDB returns the top-K most similar chunks, filtered by `tenant_id`.
3. **Augment**: retrieved chunks are assembled into a context block, each labeled with its source document.
4. **Generate**: the question + context are sent to the configured LLM provider with a system prompt instructing it to answer _only_ from the provided context, in friendly Indonesian customer-service tone.
5. **Citation**: the response includes a deduplicated list of source documents (with snippets and relevance scores) used to generate the answer.
6. **History**: both the user message and assistant response (with citations) are persisted to SQLite, keyed by `session_id` and `tenant_id`.

---

## Project Structure

rag-chatbot-widget/
├── docker-compose.yml
├── .env.example
├── backend/ # FastAPI + RAG pipeline
│ ├── app/
│ │ ├── core/config.py # centralized settings (pluggable providers)
│ │ ├── db/ # ChromaDB client + SQLite chat history
│ │ ├── models/schemas.py # Pydantic request/response models
│ │ ├── services/ # ingestion, RAG pipeline, LLM service
│ │ └── routers/ # /api/chat, /api/admin/\*
│ ├── data/dummy_docs/ # demo documents for "Toko Maju Jaya"
│ └── scripts/ingest_dummy_data.py
├── frontend-widget/ # Embeddable chat widget (Vue 3 → widget.js)
└── frontend-admin/ # Admin panel SPA (Vue 3 + Pinia + Vue Router)

---

## Running with Docker Compose

### 1. Configure environment

```bash
cp .env.example .env
```

Edit `.env` to set your LLM provider and credentials (see [Environment Variables](#environment-variables) below). By default it's configured for **Ollama** (local LLM, no API key needed).

### 2. Start all services

```bash
docker compose up --build
```

This starts:
| Service | Description | Default URL |
|----------|-------------------------------|---------------------------|
| `backend`| FastAPI RAG API | http://localhost:8000 |
| `widget` | Embeddable widget + demo page | http://localhost:8080 |
| `admin` | Admin panel SPA | http://localhost:8081 |

### 3. Ingest demo documents

The first time you run the project, ingest the dummy "Toko Maju Jaya" documents into ChromaDB:

```bash
docker compose exec backend python -m scripts.ingest_dummy_data
```

### 4. Try it out

- Open **http://localhost:8080/demo.html** to see the widget embedded in a sample storefront page.
- Open **http://localhost:8081** for the admin panel (upload documents, view chat history).
- API docs available at **http://localhost:8000/docs** (Swagger UI).

---

## Embedding the Widget on a Client's Website

Add this single script tag before `</body>` on any website:

```html
<script
  src="https://your-domain.com/widget.js"
  data-api-base="https://api.your-domain.com"
  data-tenant-id="toko-maju-jaya"
  data-title="Toko Elektronik Maju Jaya"
  data-subtitle="Biasanya membalas dalam beberapa detik"
  data-greeting="Halo! Ada yang bisa saya bantu?"
  data-primary-color="#2563eb"
  data-powered-by="Maju Jaya AI Assistant"
  defer
></script>
```

### Available `data-*` attributes

| Attribute            | Required | Description                                           |
| -------------------- | -------- | ----------------------------------------------------- |
| `data-api-base`      | Yes      | Base URL of the FastAPI backend                       |
| `data-tenant-id`     | Yes      | Tenant identifier — isolates documents & chat history |
| `data-title`         | No       | Widget header title                                   |
| `data-subtitle`      | No       | Widget header subtitle                                |
| `data-greeting`      | No       | First message shown when chat opens                   |
| `data-placeholder`   | No       | Input field placeholder text                          |
| `data-primary-color` | No       | Hex color for bubble, header, and send button         |
| `data-powered-by`    | No       | Footer branding text                                  |

No build step is required for clients — the widget is a single self-contained `widget.js` file (~120KB, CSS inlined) that auto-mounts on load.

---

## Environment Variables

All variables are documented in `.env.example`. Key ones:

### LLM Provider (pluggable)

```env
LLM_PROVIDER=ollama          # "openai" | "anthropic" | "ollama"

# OpenAI
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini

# Anthropic
ANTHROPIC_API_KEY=
ANTHROPIC_MODEL=claude-3-5-haiku-latest

# Ollama (local LLM, free)
OLLAMA_BASE_URL=http://host.docker.internal:11434
OLLAMA_MODEL=llama3.1:8b
```

### Embedding Provider

```env
EMBEDDING_PROVIDER=local      # "local" (sentence-transformers, free) | "openai"
EMBEDDING_MODEL_LOCAL=sentence-transformers/all-MiniLM-L6-v2
EMBEDDING_MODEL_OPENAI=text-embedding-3-small
```

### RAG Tuning

```env
CHUNK_SIZE=500
CHUNK_OVERLAP=80
RETRIEVAL_TOP_K=4
LLM_TEMPERATURE=0.2
LLM_MAX_TOKENS=512
```

### Multi-tenancy & CORS

```env
DEFAULT_TENANT_ID=toko-maju-jaya
CORS_ALLOW_ORIGINS=*           # restrict to client domains in production
```

---

## Admin Panel

Available at the `admin` service URL (default `http://localhost:8081`).

- **Kelola Dokumen** (Documents): drag-and-drop upload of `.pdf`, `.txt`, `.md` files. Re-uploading a file with the same name replaces the existing version (chunks are re-indexed). Documents can be deleted, which removes all associated chunks from ChromaDB.
- **Riwayat Chat** (Chat History): browse all chat sessions for the current tenant, with a preview of the last message. Click a session to view the full conversation, including which source documents were cited in each answer.
- The **Tenant ID** field in the sidebar switches the active tenant context for both views.

---

## How to Customize for a New Client

To onboard a new business/client onto this platform:

1. **Pick a `tenant_id`** — a short slug, e.g. `toko-elektronik-jaya`, `klinik-sehat`, `resto-padang-enak`.

2. **Prepare client documents** — replace the dummy docs with the client's actual catalog, FAQ, policies, etc. (PDF, TXT, or Markdown). Upload them via the Admin Panel's Documents page with the client's `tenant_id` selected, or run a custom ingestion script pointing to their files.

3. **Configure the widget** — generate a client-specific embed snippet:

```html
<script
  src="https://your-domain.com/widget.js"
  data-api-base="https://api.your-domain.com"
  data-tenant-id="klinik-sehat"
  data-title="Klinik Sehat Bersama"
  data-primary-color="#16a34a"
  data-greeting="Halo! Selamat datang di Klinik Sehat Bersama..."
  defer
></script>
```

Adjust `data-primary-color`, `data-title`, `data-greeting`, and `data-powered-by` to match the client's branding and tone.

4. **Set up an LLM provider** — decide per-deployment whether to use:
   - **Ollama** (free, self-hosted, good for cost-sensitive clients, slightly lower quality)
   - **OpenAI / Anthropic** (better quality, pay-per-use, requires API key — can be billed to the client or bundled into your service fee)

5. **Embed the script tag** on the client's website (WordPress, Wix, custom HTML, etc.) — no other code changes needed on their end.

6. **Monitor via Admin Panel** — periodically check chat history to spot unanswered questions ("I don't have that information...") and add missing documents to improve coverage.

7. **CORS** — in production, set `CORS_ALLOW_ORIGINS` to the specific client domain(s) rather than `*`.

---

## Tech Stack

| Layer       | Technology                                                 |
| ----------- | ---------------------------------------------------------- |
| Backend     | Python, FastAPI, Pydantic, SQLAlchemy (SQLite)             |
| RAG         | LangChain text splitters, ChromaDB (embedded vector store) |
| Embeddings  | sentence-transformers (local) or OpenAI                    |
| LLM         | Pluggable: OpenAI, Anthropic, or Ollama                    |
| Widget      | Vue 3 (Composition API), Vite (IIFE library build)         |
| Admin Panel | Vue 3, Vue Router, Pinia, Vite                             |
| Infra       | Docker, Docker Compose, Nginx                              |

---

## License

This is a starter/demo project intended as a foundation for a commercial product. Adapt licensing terms as appropriate for your business.
