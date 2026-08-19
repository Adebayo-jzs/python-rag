import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

def resolve_knowledge_directory() -> str:
    """Resolve the knowledge directory, checking env var first, then common locations."""
    env_dir = os.getenv("KNOWLEDGE_DIR")
    if env_dir and Path(env_dir).exists():
        return str(Path(env_dir).resolve())
    
    cwd_knowledge = Path.cwd() / "knowledge"
    if cwd_knowledge.exists():
        return str(cwd_knowledge.resolve())
    
    parent_knowledge = Path.cwd().parent / "knowledge"
    if parent_knowledge.exists():
        return str(parent_knowledge.resolve())
    
    return str(cwd_knowledge)  # fallback even if it doesn't exist yet

config = {
    "port": int(os.getenv("PORT", "8000")),
    "database_url": os.getenv("DATABASE_URL", ""),
    "system_prompt": os.getenv("SYSTEM_PROMPT", "You are a helpful assistant."),
    "openrouter": {
        "api_key": os.getenv("OPENROUTER_API_KEY", ""),
        "base_url": os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
        "model": os.getenv("OPENROUTER_MODEL", "openrouter/free"),
    },
    "gemini": {
        "api_key": os.getenv("GEMINI_API_KEY", ""),
        "embedding_model": os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001"),
    },
    "embedding_dimensions": 768,
    "chunk_size": 800,
    "chunk_overlap": 150,
    "retrieval_top_k": 5,
    "knowledge_directory": resolve_knowledge_directory(),
}

# Startup diagnostic
print("[config] env keys loaded:", {
    "OPENROUTER_API_KEY": "set" if config["openrouter"]["api_key"] else "MISSING",
    "GEMINI_API_KEY": "set" if config["gemini"]["api_key"] else "MISSING",
    "DATABASE_URL": "set" if config["database_url"] else "MISSING",
    "KNOWLEDGE_DIR": config["knowledge_directory"],
})
