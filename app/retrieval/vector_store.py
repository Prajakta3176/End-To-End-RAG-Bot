from rank_bm25 import BM25Okapi
from app.core.config import get_settings
from app.ingestion.pipeline import _embed_model, get_qdrant_client


settings = get_settings()

def hybrid_search(query: str, top_k : int = 20)->list[dict]:
    client = get_qdrant_client()
    query_vector = list(_embed_model.embed([query]))[0].tolist()

    # 1. dense vector search in Qdrant
    dense_hits = client.query_points(
        collection_name = settings.QDRANT_COLLECTION,
        query = query_vector,
        limit = top_k,
        with_payload=True,
    ).points

    if not dense_hits:
        return []
    
    # if dense hits are present perform
    # 2. BM25 keyword scoring over retrieved vectors

    docs = [
        {
            "id" : str(hit.id),
            "text" : hit.payload.get("text", ""),
            "filename" : hit.payload.get("filename", "unknown"),
            "page" : hit.payload.get("page"),
            "sheet_name" : hit.payload.get("sheet_name"),
            "dense_score" : hit.score,
        } for hit in dense_hits
    ]

    tokenized_corpus = [d["text"].lower().split() for d in docs]
    bm25 = BM25Okapi(tokenized_corpus)
    bm25_scores = bm25.get_scores(query.lower().split())

    # 3. Combine Dense + BM25 via Reciprocal Rank Fusion (RRF)
    bm25_ranked = sorted(range(len(docs)), key=lambda i: bm25_scores[i], reverse=True)
    bm25_ranks = {idx: rank + 1 for rank, idx in enumerate(bm25_ranked)}

    for dense_rank, doc in enumerate(docs, start=1):
        rrf_score = (1 / (60 + dense_rank)) + (1 / (60 + bm25_ranks[dense_rank - 1]))
        doc["hybrid_score"] = rrf_score

    docs.sort(key=lambda d: d["hybrid_score"], reverse=True)
    return docs

