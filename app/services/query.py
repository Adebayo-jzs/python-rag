from sqlalchemy.ext.asyncio import AsyncSession
from app.services.retrieval import retrieve_relevant_chunks
from app.services.llm import generate_answer

async def answer_question(db: AsyncSession, question: str) -> dict:
    """
    Core RAG flow: retrieve relevant chunks, then generate a grounded answer.
    """
    chunks = await retrieve_relevant_chunks(db, question)
    
    answer = await generate_answer(
        question,
        [{"content": c["content"], "source": c["source"]} for c in chunks]
    )
    
    # De-duplicate sources, keeping highest similarity per source
    by_source = {}
    for c in chunks:
        existing = by_source.get(c["source"], 0)
        if c["similarity"] > existing:
            by_source[c["source"]] = c["similarity"]
    
    sources = [{"source": k, "similarity": float(v)} for k, v in by_source.items()]
    
    return {"answer": answer, "sources": sources}
