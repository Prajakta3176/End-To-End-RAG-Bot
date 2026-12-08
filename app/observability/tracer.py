import logging
from langfuse import Langfuse, propagate_attributes
from app.core.config import get_settings

logger = logging.getLogger("rag-production-bot")
settings = get_settings()

_langfuse = (
    Langfuse(
        public_key=settings.LANGFUSE_PUBLIC_KEY,
        secret_key=settings.LANGFUSE_SECRET_KEY,
        host=settings.LANGFUSE_HOST,
    )
    if settings.LANGFUSE_PUBLIC_KEY and settings.LANGFUSE_SECRET_KEY
    else None
)

if _langfuse:
    try:
        is_valid = _langfuse.auth_check()
        logger.info(f"Langfuse v5 initialized (host={settings.LANGFUSE_HOST}, auth_check={is_valid})")
    except Exception as e:
        logger.warning(f"Langfuse auth_check failed: {e}")


def trace_rag_request(
    session_id: str,
    query: str,
    answer: str,
    sources: list[dict],
    latency_ms: float,
    cached: bool = False,
) -> str | None:
    if not _langfuse:
        return None

    trace_url = None
    try:
        with propagate_attributes(session_id=session_id):
            with _langfuse.start_as_current_observation(
                as_type="span",
                name="rag-chat",
                input={"query": query},
                metadata={"cached": cached, "latency_ms": round(latency_ms, 2)},
            ) as root_span:
                trace_url = _langfuse.get_trace_url()

                with _langfuse.start_as_current_observation(
                    as_type="retriever",
                    name="retrieval-and-rerank",
                    input={"query": query},
                    output={"sources": sources},
                ):
                    pass

                root_span.update(output={"answer": answer})

        _langfuse.flush()
        return trace_url
    except Exception as e:
        logger.warning(f"Langfuse tracing failed: {e}")
        return None
