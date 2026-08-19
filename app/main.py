from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import ask, ingest

app = FastAPI(title="askbayo-python")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Update for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ask.router, prefix="/api")
app.include_router(ingest.router, prefix="/api")

@app.get("/health")
def health_check():
    return {"status": "ok"}
