import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers import equipment, events
from api.routers import triage as triage_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

app = FastAPI(
    title="AIOps Core API",
    description="AIOps 조회 및 triage API",
    version="2.0.0",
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

app.include_router(equipment.router)
app.include_router(events.router)
app.include_router(triage_router.router)


@app.get("/", tags=["system"])
async def root():
    return {
        "message": "AIOps Core API server is running.",
        "docs": "/docs",
    }


@app.get("/health", tags=["system"])
async def health():
    return {"status": "ok", "service": "core-api"}


@app.get("/api/health", tags=["system"])
async def api_health():
    return {"status": "ok", "service": "core-api"}
