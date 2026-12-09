import os
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./researchmind.db")

# Adjust engine kwargs for SQLite vs PostgreSQL (Supabase Session/Transaction Pooler)
engine_kwargs = {}
if "sqlite" in DATABASE_URL:
    engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    engine_kwargs["pool_pre_ping"] = True
    engine_kwargs["pool_size"] = 5
    engine_kwargs["max_overflow"] = 10
    if "asyncpg" in DATABASE_URL:
        engine_kwargs["connect_args"] = {"statement_cache_size": 0}

try:
    engine = create_async_engine(DATABASE_URL, echo=False, **engine_kwargs)
except Exception:
    if "sqlite" not in DATABASE_URL:
        raise
    # Fallback to standard sqlite only in local SQLite dev mode
    fallback_url = "sqlite+aiosqlite:///./researchmind.db"
    engine = create_async_engine(fallback_url, echo=False, connect_args={"check_same_thread": False})

AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

Base = declarative_base()

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

async def init_db():
    from sqlalchemy import text

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        if "postgresql" in DATABASE_URL:
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            await conn.execute(text("ALTER TABLE code_chunks_v2 ADD COLUMN IF NOT EXISTS embedding_vec vector(384)"))
            await conn.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS idx_code_chunks_v2_vec "
                    "ON code_chunks_v2 USING hnsw (embedding_vec vector_cosine_ops)"
                )
            )

