import re

EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")
PHONE_REGEX = re.compile(r"\b(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b")

FALLBACK_REFUSAL = "I don't have enough relevant information in the uploaded documents to answer that."


def is_context_relevant(top_docs: list[dict], min_score: float = 0.05) -> bool:
    if not top_docs:
        return False
    best_score = max(d.get("rerank_score", 0.0) for d in top_docs)
    return best_score >= min_score


def sanitize_output(text: str) -> str:
    text = EMAIL_REGEX.sub("[EMAIL_REDACTED]", text)
    text = PHONE_REGEX.sub("[PHONE_REDACTED]", text)
    return text