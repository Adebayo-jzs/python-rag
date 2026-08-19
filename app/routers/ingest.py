from fastapi import APIRouter
from app.services.ingestion import ingest_knowledge_base

router = APIRouter()

@router.post("/ingest")
async def ingest():
    """
    **Ingest the knowledge base.**
    
    Loads all markdown files from the knowledge directory, chunks them,
    generates embeddings, and stores everything in the database.
    
    This is idempotent: re-running will delete and recreate existing documents.
    
    ⚠️ This endpoint costs embedding API calls — protect it in production.
    """
    try:
        result = await ingest_knowledge_base()
        return {"success": True, **result}
    except Exception as e:
        return {"success": False, "message": str(e)}
