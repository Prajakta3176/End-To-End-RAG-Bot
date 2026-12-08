import os 
from typing import Generator
import litellm
from app.core.config import get_settings

settings = get_settings()

if settings.GROQ_API_KEY:
    os.environ["GROQ_API_KEY"] = settings.GROQ_API_KEY
if settings.GEMINI_API_KEY:
    os.environ["GEMINI_API_KEY"] = settings.GEMINI_API_KEY


PRIMARY_MODEL = "gemini/gemini-3.5-flash-lite"
FALLBACK_MODEL = ["openai/gpt-oss-120b"]

async def generate_response(messages : list[dict], stream: bool = False) -> str |Generator[str, None, None]:
    litellm.set_verbose = True
    response = await litellm.acompletion(
        model = PRIMARY_MODEL,
        fallbacks = FALLBACK_MODEL,
        messages = messages,
        temperature = 0.2,
        stream = stream
    )

    if not stream:
        return response.choices[0].message.content
    
    def stream_generator():
        for chunk in response:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta
        
    
    return stream_generator()
