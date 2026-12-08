import os
import tempfile
from fastapi import APIRouter, File, HTTPException, UploadFile
from qdrant_client.models import FieldCondition, Filter, MatchValue

from app.core.config import get_settings
from app.ingestion.pipeline import get_qdrant_client, ingest_file

router = APIRouter(prefix="/documents", tags=["Documents"])
settings = get_settings()

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".xlsx", ".xls", ".csv", ".txt", ".md"}


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")

    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name

    try:
        result = ingest_file(tmp_path, file.filename)
        return {"message": "File ingested successfully", **result}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


@router.get("")
def list_documents():
    client = get_qdrant_client()
    collections = [c.name for c in client.get_collections().collections]
    if settings.QDRANT_COLLECTION not in collections:
        return {"documents": []}

    records, _ = client.scroll(collection_name=settings.QDRANT_COLLECTION, limit=1000, with_payload=True)
    docs = {}
    for r in records:
        doc_id = r.payload.get("doc_id")
        if doc_id and doc_id not in docs:
            docs[doc_id] = {"doc_id": doc_id, "filename": r.payload.get("filename")}
    return {"documents": list(docs.values())}


@router.delete("/{doc_id}")
def delete_document(doc_id: str):
    client = get_qdrant_client()
    client.delete(
        collection_name=settings.QDRANT_COLLECTION,
        points_selector=Filter(
            must=[FieldCondition(key="doc_id", match=MatchValue(value=doc_id))]
        ),
    )
    return {"message": f"Deleted document {doc_id}"}