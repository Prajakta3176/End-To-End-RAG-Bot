from flashrank import Ranker, RerankRequest

# Downloads a tiny ~34MB model on first run and caches it locally
_ranker = Ranker(model_name="ms-marco-MiniLM-L-12-v2")


def rerank_documents(query: str, docs: list[dict], top_n: int = 5) -> list[dict]:
    if not docs:
        return []

    passages = [{"id": i, "text": d["text"], "meta": d} for i, d in enumerate(docs)]
    request = RerankRequest(query=query, passages=passages)
    results = _ranker.rerank(request)

    reranked = []
    for r in results[:top_n]:
        doc = r["meta"]
        doc["rerank_score"] = float(r["score"])
        reranked.append(doc)
    return reranked