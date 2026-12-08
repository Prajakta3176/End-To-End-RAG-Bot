from dataclasses import dataclass
from app.ingestion.loaders import LoadedDocument

@dataclass 
class TextChunk:
    text: str
    metadata : dict


def chunk_documents(docs: list[LoadedDocument], chunk_size: int = 800, chunk_overlap: int = 150,)-> list[TextChunk]:
    chunks: list[TextChunk] = []
    chunk_index = 0

    for doc in docs:
        text = doc.content
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk_text = text[start: end].strip()
            if chunk_text:
                meta = {**doc.metadata, "chunk_index": chunk_index}
                chunks.append(TextChunk(text=chunk_text, metadata=meta))
                chunk_index += 1
            start += chunk_size - chunk_overlap
    return chunks