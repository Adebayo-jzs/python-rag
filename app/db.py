import os
import ssl
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

# Load .env file before reading any env vars
load_dotenv()

def build_async_url(raw_url: str) -> tuple[str, dict]:
    """
    Convert a standard postgres:// URL (shared with Node) into one that
    asyncpg can actually use. asyncpg doesn't understand `sslmode` or
    `channel_binding` as query params — it needs `ssl=True` passed separately.
    """
    # Swap driver prefix
    url = raw_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    
    parsed = urlparse(url)
    params = parse_qs(parsed.query)
    
    # Check if SSL was requested, then strip the params asyncpg can't handle
    needs_ssl = params.pop("sslmode", [None])[0] in ("require", "verify-full", "verify-ca")
    params.pop("channel_binding", None)
    
    # Rebuild the URL without the stripped params
    clean_query = urlencode(params, doseq=True)
    clean_url = urlunparse(parsed._replace(query=clean_query))
    
    connect_args = {}
    if needs_ssl:
        # Create a permissive SSL context (Neon uses self-signed certs)
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        connect_args["ssl"] = ctx
    
    return clean_url, connect_args

DATABASE_URL = os.getenv("DATABASE_URL")
clean_url, connect_args = build_async_url(DATABASE_URL)

engine = create_async_engine(clean_url, echo=False, connect_args=connect_args)
AsyncSessionLocal = async_sessionmaker(bind=engine, expire_on_commit=False)

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
