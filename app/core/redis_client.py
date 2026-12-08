import hashlib
import json
import redis
from fastapi import HTTPException
from app.core.config import get_settings

settings = get_settings()
_redis = redis.from_url(settings.REDIS_URL, decode_responses=True)


def get_redis() -> redis.Redis:
    return _redis


# 1. Query Cache
def _cache_key(query: str) -> str:
    normalized = query.strip().lower()
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return f"rag:cache:{digest}"

def get_chached_answer(query:str)-> dict | None :
    data = _redis.get(_cache_key(query))
    return json.loads(data) if data else None

def set_cached_answer(query: str, answer: str, sources: list, ttl : int = 3600) -> None:
    payload = json.dumps({"answer" : answer, "sources" : sources})
    _redis.setex(_cache_key(query), ttl, payload)

# 2. Session Chat History
def get_chat_history(session_id:str, max_turns: int = 6)-> list[dict]:
    key = f"rag:history{session_id}"
    items = _redis.lrange(key, -max_turns * 2 , -1)
    return [json.loads(item) for item in items]

def append_chat_history(session_id : str, role: str, content : str, ttl : int = 86400) -> None:
    key = f"rag:history:{session_id}"
    _redis.rpush(key, json.dumps({"role" : role, "content" : content}))
    _redis.expire(key, ttl)

# 3. Rate Limiter
def check_rate_limit(client_ip: str, limit: int=20, window_seconds: int = 60) -> None:
    key = f"rag:ratelimit:{client_ip}"
    count = _redis.incr(key)
    if count == 1:
        _redis.expire(key, window_seconds)
    
    if count > limit:
        raise HTTPException(
            status_code=429,
            detail = f"Rate limit exceeded. Max {limit} requests per {window_seconds}s."
        )