import time
import os
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_db
from app.models import Query
from app.services.retrieval import retrieve_relevant_chunks
from app.services.llm import generate_answer

router = APIRouter()

class AskRequest(BaseModel):
    question: str

@router.post("/ask")
async def ask_question(req: AskRequest, request: Request, db: AsyncSession = Depends(get_db)):
    start_time = time.perf_counter()
    
    # 1. Retrieve Context from Vector DB
    chunks = await retrieve_relevant_chunks(db, req.question)
    
    # 2. Generate Answer via LLM
    answer = await generate_answer(
        req.question, 
        [{"content": c["content"], "source": c["source"]} for c in chunks]
    )
    
    # 3. De-duplicate Sources (keeping highest similarity score)
    by_source = {}
    for c in chunks:
        existing = by_source.get(c["source"], 0)
        if c["similarity"] > existing:
            by_source[c["source"]] = c["similarity"]
            
    sources = [{"source": k, "similarity": float(v)} for k, v in by_source.items()]
    
    # 4. Log the query for analytics
    elapsed_ms = int((time.perf_counter() - start_time) * 1000)
    client_ip = request.client.host if request.client else None
    
    db_query = Query(
        question=req.question,
        answer=answer,
        model=os.getenv("OPENROUTER_MODEL", "openrouter"),
        ipAddress=client_ip,
        responseTime=elapsed_ms
    )
    db.add(db_query)
    await db.commit()
    
    return {
        "answer": answer,
        "sources": sources
    }
