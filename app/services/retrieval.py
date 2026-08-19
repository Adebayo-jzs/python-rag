import re
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.embeddings import embed_text

def contextualize_query(query: str) -> str:
    trimmed = query.strip()
    lower = trimmed.lower()
    
    if re.search(r'\b(bayo|samod|adedeji|adebayo|bytebybayo|theebayo)\b', lower):
        return trimmed
    return f"About Bayo (Samod Adedeji / Adebayo / ByteByBayo): {trimmed}"

async def retrieve_relevant_chunks(db: AsyncSession, query: str, top_k: int = 5, min_similarity: float = 0.35):
    enriched_query = contextualize_query(query)
    query_embedding = await embed_text(enriched_query)
    
    # Using CAST() instead of :: to avoid SQLAlchemy treating ::vector as a bind param
    sql = text("""
        SELECT 
            c.id, 
            c.content, 
            d.source, 
            1 - (c.embedding <=> CAST(:embedding AS vector)) AS similarity
        FROM "Chunk" c
        JOIN "Document" d ON d.id = c."documentId"
        WHERE c.embedding IS NOT NULL
        ORDER BY c.embedding <=> CAST(:embedding AS vector) ASC
        LIMIT :limit
    """)
    
    result = await db.execute(sql, {"embedding": str(query_embedding), "limit": top_k})
    rows = result.mappings().fetchall()
    
    filtered = [row for row in rows if row["similarity"] >= min_similarity]
    
    if not filtered and rows and rows[0]["similarity"] >= 0.25:
        return [rows[0]]
        
    return filtered