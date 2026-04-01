import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.db import async_engine
from api.routers import rag as rag_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
logger = logging.getLogger("main_rag")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        async with async_engine.connect() as conn:
            await conn.execute(__import__("sqlalchemy").text("SELECT 1"))
        logger.info("DB connection check completed")
    except Exception as exc:
        logger.warning("DB connection check failed: %s", exc)

    yield

    await async_engine.dispose()


app = FastAPI(
    title="AIOps RAG API",
    description="AIOps RAG and inference API",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "*",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(rag_router.router)


@app.get("/", tags=["system"])
async def root():
    return {
        "message": "AIOps RAG API server is running.",
        "llm": os.getenv("QWEN_MODEL", "Qwen/Qwen2.5-0.5B-Instruct"),
        "embed": os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2"),
        "docs": "/docs",
    }


@app.get("/health", tags=["system"])
async def health():
    return {
        "status": "ok",
        "service": "rag-api",
        "llm_model": os.getenv("QWEN_MODEL"),
        "embed_model": os.getenv("EMBED_MODEL"),
    }
