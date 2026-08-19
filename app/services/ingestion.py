import os
import re
import uuid
from pathlib import Path
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import config
from app.services.chunking import chunk_text
from app.services.embeddings import embed_text
from app.db import AsyncSessionLocal

def extract_title(content: str, filename: str) -> str:
    """Extract the first H1 heading from markdown, or fall back to the filename."""
    match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
    if match:
        return match.group(1).strip()
    return Path(filename).stem

async def load_markdown_files(knowledge_dir: str) -> list[dict]:
    """Discover and load all .md files from the knowledge directory."""
    knowledge_path = Path(knowledge_dir)
    if not knowledge_path.exists():
        raise FileNotFoundError(f"Knowledge directory not found: {knowledge_dir}")
    
    documents = []
    for md_file in sorted(knowledge_path.glob("**/*.md")):
        content = md_file.read_text(encoding="utf-8")
        relative_path = str(md_file.relative_to(knowledge_path)).replace("\\", "/")
        title = extract_title(content, md_file.name)
        
        documents.append({
            "title": title,
            "source": relative_path,
            "content": content.strip(),
        })
    
    return documents

async def ingest_knowledge_base(knowledge_dir: str | None = None) -> dict:
    """
    Ingest all markdown documents: load -> chunk -> embed -> store.
    
    Idempotent per source: existing documents are deleted and recreated
    so re-running picks up edits.
    """
    knowledge_dir = knowledge_dir or config["knowledge_directory"]
    documents = await load_markdown_files(knowledge_dir)
    
    total_chunks = 0
    
    async with AsyncSessionLocal() as db:
        for doc in documents:
            chunks = chunk_text(
                doc["content"],
                chunk_size=config["chunk_size"],
                chunk_overlap=config["chunk_overlap"],
            )
            
            if not chunks:
                continue
            
            # Embed all chunks sequentially (free-tier rate limits)
            embeddings = []
            for chunk in chunks:
                embedding = await embed_text(chunk["content"])
                embeddings.append(embedding)
            
            document_id = str(uuid.uuid4())
            
            # Delete existing document with same source (idempotent)
            await db.execute(
                text('DELETE FROM "Document" WHERE "source" = :source'),
                {"source": doc["source"]}
            )
            
            # Insert new document
            await db.execute(
                text('INSERT INTO "Document" ("id", "title", "source", "createdAt") VALUES (:id, :title, :source, NOW())'),
                {"id": document_id, "title": doc["title"], "source": doc["source"]}
            )
            
            # Insert chunks with embeddings
            for i, chunk in enumerate(chunks):
                chunk_id = str(uuid.uuid4())
                await db.execute(
                    text('''
                        INSERT INTO "Chunk" ("id", "documentId", "content", "chunkIndex", "embedding", "createdAt")
                        VALUES (:id, :doc_id, :content, :chunk_index, CAST(:embedding AS vector), NOW())
                    '''),
                    {
                        "id": chunk_id,
                        "doc_id": document_id,
                        "content": chunk["content"],
                        "chunk_index": chunk["chunkIndex"],
                        "embedding": str(embeddings[i]),
                    }
                )
            
            await db.commit()
            total_chunks += len(chunks)
            print(f"  ✓ {doc['source']} → {len(chunks)} chunks")
    
    return {"documents": len(documents), "chunks": total_chunks}
