import asyncio
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from backend.agents.code_analyst import get_shared_retriever
from backend.config import get_settings
from backend.database.database import engine, init_db
from backend.routes.auth import router as auth_router
from backend.routes.research import router as research_router, active_websockets
from backend.routes.career import router as career_router
from backend.routes.v2 import router as v2_router


async def _warmup_bge() -> None:
    try:
        retriever = get_shared_retriever()
        await asyncio.to_thread(retriever.vector_store.embedder._try_load_model)
    except Exception:
        pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    warmup_task = None
    if settings.preload_bge and "PYTEST_CURRENT_TEST" not in os.environ:
        warmup_task = asyncio.create_task(_warmup_bge())
    try:
        yield
    finally:
        if warmup_task and not warmup_task.done():
            warmup_task.cancel()
        await engine.dispose()


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="Reset Path 2.0 — Evidence-based Agentic AI Career Intelligence & Adaptive Coaching Platform",
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=settings.cors_origin_regex or None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routers
app.include_router(v2_router)
app.include_router(auth_router)
app.include_router(career_router)
app.include_router(research_router)


@app.get("/")
async def root():
    return {
        "status": "online",
        "service": settings.app_name,
        "version": settings.app_version,
        "docs_url": "/docs",
        "v2_health": "/api/v2/health",
    }


@app.websocket("/research/{id}/stream")
async def websocket_research_stream(websocket: WebSocket, id: str):
    await websocket.accept()
    if id not in active_websockets:
        active_websockets[id] = set()
    active_websockets[id].add(websocket)

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        if id in active_websockets and websocket in active_websockets[id]:
            active_websockets[id].remove(websocket)
            if not active_websockets[id]:
                del active_websockets[id]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
