from app.guardrails.input_guard import sanitize_and_validate_input
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from app.retrieval.rag_chain import run_rag
import time
from app.observability.tracer import trace_rag_request

from app.core.redis_client import (
    append_chat_history,
    check_rate_limit,
    get_chached_answer,
    set_cached_answer,
    get_chat_history
)

router = APIRouter(prefix="/chat", tags=["Chat"])


class ChatRequest(BaseModel):
    query: str
    session_id : str = "default"
    stream: bool = False


@router.post("")
async def chat(request: ChatRequest, req: Request):
    client_ip = req.client.host if req.client else "unknown"
    check_rate_limit(client_ip)
    clean_query = await sanitize_and_validate_input(request.query)

    # Return cached answer for non - streaming queries
    if not request.stream:
        cached = get_chached_answer(clean_query)
        if cached :
            return {**cached, "cached" : True}
    
    history = get_chat_history(request.session_id)

    start = time.perf_counter()
    answer, sources = await run_rag(clean_query, stream=request.stream, history=history)
    latency_ms = (time.perf_counter() - start) * 1000
    trace_rag_request(
        session_id=request.session_id,
        query=clean_query,
        answer=answer,
        sources=sources,
        latency_ms=latency_ms,
        cached=False,
    )

    if request.stream and not isinstance(answer, str):
        return StreamingResponse(answer, media_type="text/plain")

    
    # Save turn to Redis history and cache
    append_chat_history(request.session_id, "user" , clean_query)
    append_chat_history(request.session_id, "assistant", answer)
    set_cached_answer(clean_query, answer, sources)

    return {"answer": answer, "sources": sources, "cached" : False}