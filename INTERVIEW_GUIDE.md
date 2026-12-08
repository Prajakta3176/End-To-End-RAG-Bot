# RAG Production Bot — Deep-Dive & Interview Guide

This guide explains **every strategy** used in our RAG (Retrieval-Augmented Generation) system—**why** we chose it, **how** it works under the hood, and **how to explain it in an interview**.

---

## 1. Multi-Format Document Ingestion

### Why It's Used
Real-world enterprise knowledge lives in PDFs, Word docs, Excel sheets, and CSVs—not just clean `.txt` files. A production RAG system must normalize all of them into clean text while preserving **structural metadata** (page numbers, sheet names, filenames) for citations.

### How It Works
- **PDF (`PyMuPDF / fitz`):** Reads page-by-page so we can attach `page: 1, 2, ...` to every chunk.
- **Word (`.docx` via `python-docx`):** Extracts both paragraphs and tables (converting table rows into `col1 | col2` format so tabular relationships aren't lost).
- **Excel/CSV (`pandas` + `openpyxl`):** Converts each sheet into a **Markdown table** (`df.to_markdown(index=False)`).
  - *Interview tip:* LLMs understand Markdown tables much better than raw comma-separated text because column headers stay aligned with values.

---

## 2. Chunking Strategy (Overlapping Sliding Window)

### Why It's Used
LLMs have context limits, and embedding an entire 50-page PDF into a single vector dilutes its meaning. Chunking breaks documents into focused, retrievable units.

### How It Works
We use a **sliding window** with:
- `chunk_size = 800` characters
- `chunk_overlap = 150` characters

**Why overlap?** If a sentence or idea spans the boundary between Chunk 1 and Chunk 2, the 150-character overlap ensures neither chunk loses that context.

**Why preserve metadata?** Every chunk carries `{"filename", "page" / "sheet_name", "doc_id", "chunk_index"}`. This enables:
1. **Exact citations** in the final answer.
2. **Instant deletion** of a single document from Qdrant using `doc_id` filtering.

---

## 3. Embeddings (Dense Vectors)

### Why It's Used
Computers can't compare "meaning" using raw strings. Embeddings convert text into dense numerical vectors where **semantically similar texts sit close together** in vector space.

### How It Works
- **Model:** `BAAI/bge-small-en-v1.5` via **FastEmbed** (runs locally on CPU using ONNX, 0 API cost).
- **Dimensions:** `384` floats per chunk.
- **Distance Metric:** **Cosine Similarity** — measures the angle between two vectors (1.0 = identical meaning, 0.0 = unrelated).
- *Interview tip:* "We chose `bge-small-en-v1.5` because it's lightweight, runs locally on CPU with low latency, and scores very high on the MTEB retrieval benchmark."

---

## 4. Vector Database (Qdrant)

### Why It's Used
Brute-force comparing a query vector against millions of chunk vectors is too slow ($O(N)$). Vector DBs use **HNSW (Hierarchical Navigable Small World)** graphs to do Approximate Nearest Neighbor (ANN) search in milliseconds.

### How It Works
Each point in Qdrant stores:
1. `id`: Unique UUID
2. `vector`: 384-dim embedding
3. `payload`: The raw `text` + metadata (`doc_id`, `filename`, `page`, etc.)

---

## 5. Hybrid Search: Semantic + Keyword (BM25) + RRF

### Why It's Used (Classic Interview Question!)
- **Semantic (Dense) Search** understands synonyms (*"car"* matches *"automobile"*), **but** it struggles with exact part numbers, error codes, acronyms, or rare names (e.g., `"ERR_504_TIMEOUT"`).
- **Keyword (BM25) Search** excels at exact word/ID matching, **but** fails on synonyms.
- **Hybrid Search** combines both to get the best of both worlds.

### How It Works
1. **Dense Retrieval:** Qdrant returns the `top_k = 20` chunks by Cosine Similarity.
2. **Sparse / Keyword Scoring (BM25):** `BM25Okapi` scores those candidates based on term frequency (TF) and inverse document frequency (IDF) of the exact query words.
3. **Reciprocal Rank Fusion (RRF):** Merges the two ranked lists without needing to normalize incompatible score scales:
   $$\text{RRF}(d) = \frac{1}{60 + \text{rank}_{\text{dense}}(d)} + \frac{1}{60 + \text{rank}_{\text{BM25}}(d)}$$
   - *Why `60`?* It's a standard smoothing constant that prevents a single #1 rank from dominating if it ranked poorly in the other list.

---

## 6. Reranking (Cross-Encoder via FlashRank)

### Why It's Used
Vector search uses a **Bi-Encoder** (query and document are embedded *separately*). It's fast, but it can't do deep word-by-word comparison between the query and the document.

### How It Works
- **Two-Stage Retrieval:**
  1. **Stage 1 (Fast):** Hybrid search fetches `top_20` candidates.
  2. **Stage 2 (Accurate):** **FlashRank** (`ms-marco-MiniLM-L-12-v2`, a **Cross-Encoder**) takes `(query, chunk)` *together* and outputs a precise relevance score, keeping only the `top_5`.
- *Interview tip:* "Bi-encoders are for **recall** (fast, broad); Cross-encoders are for **precision** (slower, accurate). Combining them gives both speed and high accuracy."

---

## 7. LLM Gateway & Grounded Generation (LiteLLM)

### Why It's Used
In production, relying on a single LLM provider is risky (rate limits, outages).

### How It Works
- **LiteLLM Router:** Calls `groq/llama-3.3-70b-versatile` first (ultra-fast, free tier) and automatically falls back to `gemini/gemini-2.5-flash` if Groq fails or rate-limits.
- **Temperature = `0.2`:** Keeps answers factual and deterministic rather than creative.
- **Grounded System Prompt:** Explicitly instructs the LLM to answer *only* from the provided context and cite sources—reducing hallucinations.

---

## 8. Production Layer (Caching, Guardrails, Observability, Evals)

- **Redis:** Caches repeated queries (cuts latency & API cost), stores session chat history, and enforces rate limits.
- **Guardrails:** Blocks prompt injections, masks PII, and refuses to answer when retrieval scores are too low.
- **Observability (Langfuse):** Traces latency, token usage, and retrieval quality per request.
- **Evaluations (Ragas):** Measures **Faithfulness** (is the answer grounded in context?) and **Answer Relevancy** (did it actually answer the question?) automatically in CI/CD.
