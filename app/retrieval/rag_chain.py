from app.retrieval.vector_store import hybrid_search
from app.retrieval.reranker import rerank_documents
from app.gateway.llm_router import generate_response
from app.guardrails.output_guard import FALLBACK_REFUSAL, is_context_relevant, sanitize_output


SYSTEM_PROMPT = """You are a helpful, accurate assistant. Answer the user's question using ONLY the provided context.
If the context does not contain enough information, say: "I don't have enough information in the uploaded documents to answer that."
Always cite the source filename (and page/sheet if available) in your answer."""


def build_context(docs: list[dict]) -> str:
    blocks = []
    for i, d in enumerate(docs, start=1):
        source = d["filename"]
        if d.get("page"):
            source += f" (Page {d['page']})"
        elif d.get("sheet_name"):
            source += f" (Sheet: {d['sheet_name']})"
        blocks.append(f"[{i}] Source: {source}\n{d['text']}")
    return "\n\n---\n\n".join(blocks)


async def run_rag(query: str, stream: bool = False, history: list[dict] | None = None):
    candidates = hybrid_search(query, top_k=20)
    top_docs = rerank_documents(query, candidates, top_n=5)

    if not top_docs or not is_context_relevant(top_docs):
        return FALLBACK_REFUSAL, []

    context = build_context(top_docs)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
    ]

    if history:
        messages.extend(history)
    messages.append( {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {query}"})

    answer = await generate_response(messages, stream=stream)
    if isinstance(answer, str):
        answer = sanitize_output(answer)
    sources = [
        {
            "filename": d["filename"],
            "page": d.get("page"),
            "sheet_name": d.get("sheet_name"),
            "score": round(d.get("rerank_score", 0.0), 4),
        }
        for d in top_docs
    ]
    return answer, sources