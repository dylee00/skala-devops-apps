# main.py
# AIOps FastAPI 메인 엔트리포인트

import os
import logging
from contextlib import asynccontextmanager

# TOKENIZERS_PARALLELISM 경고 억제 (모델 로드 전 설정)
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.db import async_engine, Base
from api.routers import equipment, events, rag as rag_router
from api.routers import triage as triage_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
logger = logging.getLogger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """앱 시작 시 DB 테이블 생성, KG 초기화, 모델 사전 로딩."""
    import asyncio

    # 1) DB 연결 확인 (EC2 읽기 전용 DB — 테이블 생성 불필요)
    try:
        async with async_engine.connect() as conn:
            await conn.execute(__import__("sqlalchemy").text("SELECT 1"))
        logger.info("✅ DB 연결 확인 완료")
    except Exception as e:
        logger.warning("⚠️  DB 연결 확인 실패: %s", e)

    # 2) BAAI/bge-m3 임베딩 모델 사전 로드 (백그라운드 스레드)
    try:
        from api.rag.vectorstore import get_embeddings
        await asyncio.to_thread(get_embeddings)
        logger.info("✅ BAAI/bge-m3 임베딩 모델 로딩 완료")
    except Exception as e:
        logger.warning("⚠️  임베딩 모델 로딩 실패 (첫 요청 시 재시도): %s", e)

    # 3) Qwen LLM 사전 로드 (백그라운드 스레드)
    try:
        from api.rag.pipeline import get_qwen
        await asyncio.to_thread(get_qwen)
        logger.info("✅ Qwen LLM 로딩 완료")
    except Exception as e:
        logger.warning("⚠️  Qwen 모델 로딩 실패 (첫 요청 시 재시도): %s", e)

    yield

    # 종료 시 정리
    await async_engine.dispose()
    logger.info("🧹 DB 엔진 정리 완료")


app = FastAPI(
    title="AIOps RAG API",
    description=(
        "SK hynix 반도체 공장 AIOps 플랫폼 — "
        "FAISS/BAAI VectorDB + NetworkX KnowledgeGraph + Qwen LLM 장애 원인 분석 API"
    ),
    version="2.0.0",
    lifespan=lifespan,
)

# CORS (Vue 개발서버 허용)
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

# 라우터 등록
app.include_router(equipment.router)
app.include_router(events.router)
app.include_router(rag_router.router)
app.include_router(triage_router.router)


@app.get("/", tags=["시스템"])
async def root():
    return {
        "message": "AIOps RAG API 서버가 실행 중입니다.",
        "llm":     os.getenv("QWEN_MODEL", "Qwen/Qwen2.5-0.5B-Instruct"),
        "embed":   os.getenv("EMBED_MODEL", "BAAI/bge-m3"),
        "docs":    "/docs",
    }


@app.get("/health", tags=["시스템"])
async def health():
    """
    헬스 체크 — 서버가 살아있으면 항상 status: ok 반환.
    RAG/LLM 모듈 로딩 실패 여부는 부가 정보로만 제공하며 상태에 영향 없음.
    """
    vectorstore_ready = False
    kg_ready          = False
    kg_nodes          = 0
    try:
        from api.rag import vectorstore as vs_module
        vectorstore_ready = vs_module.is_indexed()
    except Exception:
        pass
    try:
        from api.rag import knowledge_graph as kg_module
        G        = kg_module.get_graph()
        kg_ready = G is not None
        kg_nodes = G.number_of_nodes() if G else 0
    except Exception:
        pass
    return {
        "status":            "ok",          # 항상 ok (서버 기동 확인 용도)
        "vectorstore_ready": vectorstore_ready,
        "kg_ready":          kg_ready,
        "kg_nodes":          kg_nodes,
        "llm_model":         os.getenv("QWEN_MODEL"),
        "embed_model":       os.getenv("EMBED_MODEL"),
    }


# python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
