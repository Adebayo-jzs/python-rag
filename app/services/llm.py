import os
from openai import AsyncOpenAI

client = AsyncOpenAI(
    base_url=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
    api_key=os.getenv("OPENROUTER_API_KEY"),
    default_headers={
        "HTTP-Referer": "https://askbayo.local",
        "X-Title": "Ask Bayo",
    }
)

# Fetch the system prompt from the environment, or use a generic RAG fallback
SYSTEM_PROMPT = os.getenv(
    "SYSTEM_PROMPT", 
    "You are a helpful assistant. Answer the user's question accurately using ONLY the provided context."
)

async def generate_answer(question: str, chunks: list[dict]) -> str:
    if not chunks:
        context_block = "(no context found)"
    else:
        context_block = "\n\n---\n\n".join(
            [f"[{i + 1}] (source: {c['source']})\n{c['content']}" for i, c in enumerate(chunks)]
        )

    user_prompt = f"Context:\n{context_block}\n\nQuestion: {question}"
    
    # Use the model defined in .env, falling back to gemini flash
    target_model = os.getenv("OPENROUTER_MODEL", "google/gemini-2.5-flash")

    response = await client.chat.completions.create(
        model=target_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.3
    )
    
    return response.choices[0].message.content.strip() if response.choices[0].message.content else "Sorry, I couldn't generate an answer."