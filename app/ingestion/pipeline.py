import uuid
from fastembed import TextEmbedding
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from app.core.config import get_settings
from app.core.logging import setup_logging
from app.ingestion.loaders import load_file
from app.ingestion.chunker import chunk_documents

settings = get_settings()
logger = setup_logging()



_embed_model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")
EMBEDDING_DIM = 384

def get_qdrant_client() -> QdrantClient:
    return QdrantClient(url=settings.QDRANT_URL, api_key=settings.QDRANT_API_KEY)


def ensure_collection(client: QdrantClient) -> None:
    collections = [c.name for c in client.get_collections().collections]
    if settings.QDRANT_COLLECTION not in collections:
        client.create_collection(
            collection_name=settings.QDRANT_COLLECTION,
            vectors_config=VectorParams(size=EMBEDDING_DIM, distance=Distance.COSINE),
        )
        logger.info(f"Created Qdrant collection: {settings.QDRANT_COLLECTION}")


def ingest_file(file_path: str, filename : str) -> dict :
    doc_id = str(uuid.uuid4())
    loaded_docs = load_file(file_path, filename)
    if not loaded_docs:
        raise ValueError("No readable text found in file")
    
    chunks = chunk_documents(loaded_docs)
    texts = [c.text for c in chunks]
    embeddings = list(_embed_model.embed(texts))

    client = get_qdrant_client()
    ensure_collection(client)

    points = [
        PointStruct(
            id = str(uuid.uuid4()),
            vector=emb.tolist(),
            payload={
                "doc_id" : doc_id, "text" : chunk.text, **chunk.metadata
            },
        ) for chunk, emb in zip(chunks, embeddings)
    ]

    client.upsert(collection_name=settings.QDRANT_COLLECTION, points = points)
    logger.info(f"Ingested '{filename}' ({len(points)} chunks, doc_id={doc_id})")

    return {"doc_id" : doc_id, "filename" : filename, "chunks_created" : len(points)}