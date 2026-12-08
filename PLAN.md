# Production-Ready RAG Bot — Master Plan & Development Guide

A complete blueprint for building, evaluating, securing, and deploying a **100% free**, production-ready RAG (Retrieval-Augmented Generation) chatbot that supports PDFs, Excel spreadsheets, Word documents, and text/Markdown files, with a clean Upload + Chat UI.

---

## 1. Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         Frontend (Next.js / Streamlit)                  │
│                  [ File Upload Section ]   [ Chat Interface ]           │
└───────────────────────────────────┬─────────────────────────────────────┘
                                    │ HTTPS / REST + SSE (Streaming)
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      API Gateway & Backend (FastAPI)                    │
│  • Rate Limiting & Caching (Redis / Upstash)                            │
│  • Input/Output Guardrails (Prompt Injection, PII, Hallucination check) │
│  • LLM Gateway / Router (LiteLLM: Groq -> Gemini Free -> Ollama)        │
│  • Observability & Tracing (Langfuse Open-Source / Cloud Free Tier)     │
└──────────────┬───────────────────────────────────────────┬──────────────┘
               │                                           │
               ▼                                           ▼
┌──────────────────────────────┐            ┌─────────────────────────────┐
│   Document Ingestion Engine  │            │   Retrieval & Generation    │
│  • Unstructured / PyMuPDF    │            │  • Hybrid Search (Dense +   │
│  • Pandas / OpenPyXL (Excel) │            │    BM25 Sparse)             │
│  • python-docx (Word)        │            │  • Reranker (FlashRank /    │
│  • Chunking + Metadata       │            │    BGE-Reranker-Base)       │
└──────────────┬───────────────┘            └──────────────┬──────────────┘
               │                                           │
               └───────────────────┬───────────────────────┘
                                   ▼
                    ┌─────────────────────────────┐
                    │   Vector Database (Qdrant)  │
                    │  (Docker / Qdrant Cloud)    │
                    └─────────────────────────────┘
```

---

## 2. 100% Free Production Tech Stack

| Layer | Technology | Why It's Production-Ready & Free |
| :--- | :--- | :--- |
| **Backend API** | **FastAPI** (Python 3.11+) | Async, fast, auto-generated OpenAPI docs, Pydantic validation. |
| **Frontend UI** | **Streamlit** (or **Next.js** on Vercel) | Streamlit is fastest for Upload + Chat; Next.js gives full control. *(Plan uses Streamlit first, with optional Next.js swap).* |
| **LLM Gateway** | **LiteLLM** | Unified interface with automatic fallbacks & retries across providers. |
| **LLM Providers (Free)** | **Groq** (Llama 3.3 70B) + **Google Gemini** (2.5 Flash) | Both have generous free tiers; LiteLLM falls back if one hits rate limits. |
| **Embeddings (Free)** | **FastEmbed** (`BAAI/bge-small-en-v1.5`) or **Gemini Embedding** | FastEmbed runs locally on CPU with zero API cost and high accuracy. |
| **Vector Database** | **Qdrant** (Cloud Free Tier 1GB or Docker) | Supports hybrid search (dense + sparse), metadata filtering, and payloads. |
| **Cache & Rate Limit** | **Redis** (Upstash Free Tier or Docker) | Caches frequent queries, stores chat history/sessions, and enforces rate limits. |
| **Document Parsing** | **PyMuPDF (`fitz`)**, **python-docx**, **openpyxl / pandas** | Fast, reliable, local parsing for PDF, Word, Excel, CSV, TXT, MD. |
| **Reranking** | **FlashRank** (local) | Ultra-lightweight CPU reranker that boosts retrieval precision significantly. |
| **Guardrails** | **LLM-Guard** / Custom Regex + LLM-as-Judge | Detects prompt injection, PII, toxic inputs, and off-topic queries. |
| **Observability** | **Langfuse** (Cloud Free Tier or Self-Hosted) | Tracks latency, token usage, traces, and user feedback. |
| **Evaluations (Evals)** | **Ragas** (with Groq/Gemini free) + **Pytest** | Measures Faithfulness, Answer Relevancy, and Context Precision in CI/CD. |
| **Deployment** | **Docker + Render / Railway / HuggingFace Spaces** | Free container hosting; Upstash Redis + Qdrant Cloud keep state external. |

---

## 3. Project Folder Structure

```text
rag-production-bot/
├── .env.example                  # Template for API keys & config
├── .gitignore
├── Dockerfile                    # Production container for FastAPI
├── docker-compose.yml            # Local stack: FastAPI + Redis + Qdrant + UI
├── requirements.txt              # Python dependencies
├── pyproject.toml                # Linting/formatting (ruff, pytest)
│
├── app/
│   ├── __init__.py
│   ├── main.py                   # FastAPI entrypoint, CORS, lifespan, healthcheck
│   ├── core/
│   │   ├── config.py             # Pydantic Settings (env vars)
│   │   ├── logging.py            # Structured JSON logging
│   │   └── redis_client.py       # Redis connection, caching & rate-limiting
│   │
│   ├── gateway/
│   │   └── llm_router.py         # LiteLLM wrapper with fallbacks & streaming
│   │
│   ├── guardrails/
│   │   ├── input_guard.py        # Prompt injection, PII, length/file checks
│   │   └── output_guard.py       # Groundedness / hallucination & PII redaction
│   │
│   ├── ingestion/
│   │   ├── loaders.py            # PDF, DOCX, XLSX/CSV, TXT/MD extractors
│   │   ├── chunker.py            # Recursive character / semantic chunking
│   │   └── pipeline.py           # Parse -> Chunk -> Embed -> Upsert to Qdrant
│   │
│   ├── retrieval/
│   │   ├── vector_store.py       # Qdrant client, collection setup, hybrid search
│   │   ├── reranker.py           # FlashRank reranking
│   │   └── rag_chain.py          # Retrieve -> Rerank -> Prompt -> Stream Answer
│   │
│   ├── observability/
│   │   └── tracer.py             # Langfuse callbacks & custom metrics
│   │
│   └── api/
│       ├── routes_upload.py      # POST /upload, GET /documents, DELETE /documents
│       └── routes_chat.py        # POST /chat (streaming SSE + session history)
│
├── frontend/
│   └── app.py                    # Simple Upload + Chat UI (Streamlit)
│
├── evals/
│   ├── eval_dataset.json         # Golden Q&A pairs for testing
│   └── run_evals.py              # Ragas evaluation script
│
└── tests/
    ├── test_ingestion.py
    ├── test_guardrails.py
    └── test_api.py
```

---

## 4. Core Requirements (`requirements.txt` Preview)

- **API & Server**: `fastapi`, `uvicorn[standard]`, `python-multipart`, `pydantic-settings`, `slowapi`
- **LLM & Embeddings**: `litellm`, `fastembed`, `google-generativeai`
- **Vector DB & Cache**: `qdrant-client`, `redis`
- **Document Parsing**: `pymupdf`, `python-docx`, `openpyxl`, `pandas`
- **Retrieval & Reranking**: `flashrank`, `rank-bm25`
- **Guardrails & Observability**: `langfuse`, `presidio-analyzer` (optional/lightweight regex)
- **Evals & Testing**: `ragas`, `pytest`, `httpx`
- **Frontend**: `streamlit`

---

## 5. Phase-Wise Development Guide

> **How to use this guide:** Tell me *"Give me the code for Phase X"* (or a specific file in Phase X), and I will output the code directly in chat with explanations so you can understand and write it yourself.

### Phase 1: Project Setup, Config & Local Infrastructure
- **Goal:** Set up the repository, virtual environment, `.env`, `docker-compose.yml` (Qdrant + Redis), and `app/core/config.py` + `app/core/logging.py`.
- **Deliverable:** `docker compose up -d` starts Qdrant and Redis cleanly; FastAPI `/health` endpoint returns `200 OK`.

### Phase 2: Multi-Format Document Ingestion Pipeline
- **Goal:** Build `app/ingestion/loaders.py`, `chunker.py`, and `pipeline.py`.
- **Details:**
  - **PDF:** `pymupdf` (`fitz`) extracting text + page numbers.
  - **Word (`.docx`):** `python-docx` extracting paragraphs & tables.
  - **Excel/CSV (`.xlsx`, `.xls`, `.csv`):** `pandas` / `openpyxl` converting sheets/rows into clean Markdown tables or row-wise text chunks.
  - **Text/Markdown:** Direct UTF-8 reading.
  - **Chunking:** Recursive splitting with overlap + rich metadata (`filename`, `page`, `sheet_name`, `doc_id`).
- **Deliverable:** Upload a PDF, Excel, and Word doc via script or `/upload` endpoint and verify vectors are stored in Qdrant.

### Phase 3: Hybrid Retrieval, Reranking & LLM Gateway
- **Goal:** Build `app/retrieval/vector_store.py`, `reranker.py`, `app/gateway/llm_router.py`, and `app/retrieval/rag_chain.py`.
- **Details:**
  - **Hybrid Search:** Dense embeddings (`FastEmbed`) + BM25/sparse keyword matching in Qdrant.
  - **Reranking:** `FlashRank` narrows top-20 results down to top-5 most relevant chunks.
  - **LLM Gateway:** `LiteLLM` configured with Groq (`llama-3.3-70b-versatile`) as primary and Gemini (`gemini-2.5-flash`) as fallback, with streaming enabled.
- **Deliverable:** Query your uploaded documents and get accurate, cited, streamed answers.

### Phase 4: Production Redis Layer (Caching, Sessions & Rate Limiting)
- **Goal:** Build `app/core/redis_client.py` and wire it into `/chat`.
- **Details:**
  - **Semantic/Exact Query Cache:** Cache answers for identical/normalized queries to save LLM calls.
  - **Chat History:** Store per-session conversation turns in Redis with TTL.
  - **Rate Limiting:** Protect `/upload` and `/chat` from abuse (e.g., 20 req/min per IP).
- **Deliverable:** Repeated queries return instantly from Redis; conversation memory persists across turns.

### Phase 5: Guardrails (Input & Output Safety)
- **Goal:** Build `app/guardrails/input_guard.py` and `output_guard.py`.
- **Details:**
  - **Input Guard:** File type/size validation, prompt-injection pattern detection, PII masking (emails, phone numbers, SSNs).
  - **Output Guard:** Enforce citations; if retrieved context score is below threshold, return *"I don't have enough information in the uploaded documents to answer that."*
- **Deliverable:** Prompt injection attempts are blocked; out-of-scope questions don't hallucinate.

### Phase 6: Observability & Automated Evals
- **Goal:** Build `app/observability/tracer.py` and `evals/run_evals.py`.
- **Details:**
  - **Langfuse:** Trace every RAG request (retrieval latency, rerank latency, LLM tokens, user thumbs-up/down).
  - **Ragas Evals:** Run automated faithfulness & answer-relevancy checks against `eval_dataset.json`.
- **Deliverable:** Live traces visible in Langfuse dashboard + passing eval scores in terminal.

### Phase 7: Simple Upload + Chat UI
- **Goal:** Build `frontend/app.py` (Streamlit).
- **Details:**
  - Left/Top: **Upload Section** (drag-and-drop PDF, Excel, Word, TXT; list & delete uploaded files).
  - Main: **Chat Interface** (streaming responses, expandable source citations, thumbs up/down feedback).
- **Deliverable:** Full end-to-end interactive app running locally.

### Phase 8: Containerization & Free Cloud Deployment
- **Goal:** Finalize `Dockerfile`, `docker-compose.yml`, and deploy for free.
- **Details:**
  - **Vector DB:** Qdrant Cloud (1GB Free Forever).
  - **Redis:** Upstash Redis (Free Tier).
  - **Backend + Frontend:** Render.com (Free Web Service) or HuggingFace Spaces (Docker).
- **Deliverable:** Live public URL for your production-ready RAG bot.

---

## 6. Recommended Next Step

When you're ready, just say:
> **"Give me the code for Phase 1"**

And we will start building it step by step!
