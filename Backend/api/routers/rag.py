# api/routers/rag.py
# RAG 분석 엔드포인트 (VectorDB Ingest + 장애 분석)

import logging
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

import api.cruds.aiops as crud
import api.schemas.rag as rag_schema
from api.db import get_db
from api.rag import vectorstore as vs_module
from api.rag import knowledge_graph as kg_module
from api.rag import pipeline

logger = logging.getLogger("router.rag")
router = APIRouter(prefix="/api/rag", tags=["RAG 분석"])


def _row_to_dict(obj) -> dict:
    """SQLAlchemy 모델 → dict 변환. Python @property도 포함."""
    d = {}
    for col in obj.__table__.columns:
        val = getattr(obj, col.name, None)
        d[col.name] = str(val) if val is not None else None

    # @property 파생 필드 포함 (Equipment.name 등)
    if isinstance(getattr(type(obj), "name", None), property):
        d["name"] = obj.name

    return d


@router.post("/ingest", response_model=rag_schema.IngestResponse, summary="VectorDB 인덱싱")
async def ingest(req: rag_schema.IngestRequest, db: AsyncSession = Depends(get_db)):
    """
    DB 데이터를 FAISS 벡터스토어에 인덱싱합니다.
    장애 분석 전에 한 번 실행해야 합니다.
    force=True이면 기존 인덱스를 삭제하고 재생성합니다.
    """
    try:
        eq_list  = [_row_to_dict(e) for e in await crud.get_equipment(db)]
        log_list = [_row_to_dict(l) for l in await crud.get_logs(db, limit=500)]
        tk_list  = [_row_to_dict(t) for t in await crud.get_tickets(db)]
        ch_list  = [_row_to_dict(c) for c in await crud.get_changes(db, hours=2160)]  # 90일

        import os
        save_dir = os.path.join(vs_module.FAISS_ROOT, vs_module.FAISS_INDEX_NAME)

        if req.force:
            import shutil
            if os.path.exists(save_dir):
                shutil.rmtree(save_dir)
            vs_module._VECTORSTORE_CACHE.clear()

        vs = await vs_module.build_knowledge_vectorstore(
            equipment_rows=eq_list,
            log_rows=log_list,
            ticket_rows=tk_list,
            change_rows=ch_list,
            force=req.force,
        )

        doc_count = (
            len(eq_list)
            + len([l for l in log_list if l.get("severity") in ("CRIT", "WARN")])
            + len(tk_list)
            + len(ch_list)
        )
        return rag_schema.IngestResponse(ok=True, indexed_docs=doc_count, save_dir=save_dir)

    except Exception as e:
        logger.exception("Ingest 실패")
        raise HTTPException(status_code=500, detail=f"인덱싱 실패: {str(e)}")


@router.post("/analyze", response_model=rag_schema.AnalyzeResponse, summary="장애 원인 분석 (RAG+KG+LLM)")
async def analyze(req: rag_schema.AnalyzeRequest, db: AsyncSession = Depends(get_db)):
    """
    특정 장비의 장애 원인을 Qwen LLM + FAISS + KG로 분석합니다.
    """
    if (not vs_module.is_indexed()) or (not vs_module.index_matches_current_model()):
        logger.info("벡터 인덱스가 없거나 임베딩 모델이 변경되어 인덱스를 재생성합니다.")
        eq_all = [_row_to_dict(e) for e in await crud.get_equipment(db)]
        log_all = [_row_to_dict(l) for l in await crud.get_logs(db, limit=500)]
        tk_all = [_row_to_dict(t) for t in await crud.get_tickets(db)]
        ch_all = [_row_to_dict(c) for c in await crud.get_changes(db, hours=2160)]
        await vs_module.build_knowledge_vectorstore(
            equipment_rows=eq_all,
            log_rows=log_all,
            ticket_rows=tk_all,
            change_rows=ch_all,
            force=True,
        )

    eq = await crud.get_equipment_by_id(db, req.equipment_id)
    if eq is None:
        raise HTTPException(status_code=404, detail=f"장비 {req.equipment_id}를 찾을 수 없습니다.")

    eq_dict = _row_to_dict(eq)

    recent_logs    = [_row_to_dict(l) for l in await crud.get_logs_for_equipment(db, req.equipment_id)]
    recent_changes = [_row_to_dict(c) for c in await crud.get_recent_changes_for_equipment(db, req.equipment_id)]

    if kg_module.get_graph() is None:
        eq_all      = [_row_to_dict(e) for e in await crud.get_equipment(db)]
        dep_all     = [_row_to_dict(d) for d in await crud.get_dependencies(db)]
        factory_all = [_row_to_dict(f) for f in await crud.get_factories(db)]
        kg_module.build_knowledge_graph(eq_all, dep_all, factory_all)

    try:
        result = await pipeline.analyze_failure(
            equipment_id   = req.equipment_id,
            equipment_info = eq_dict,
            recent_logs    = recent_logs,
            recent_changes = recent_changes,
            description    = req.description,
            top_k          = req.top_k,
        )
    except Exception as e:
        logger.exception("RAG 분석 실패")
        raise HTTPException(status_code=500, detail=f"분석 실패: {str(e)}")

    # equipment_name: name 파생 우선, 없으면 vendor+model
    eq_name = eq_dict.get("name") or f"{eq_dict.get('vendor','')} {eq_dict.get('model','')}".strip()

    return rag_schema.AnalyzeResponse(
        equipment_id   = req.equipment_id,
        equipment_name = eq_name,
        summary        = result["summary"],
        top_causes     = [rag_schema.CauseCandidate(**c) for c in result["top_causes"]],
        primary_team   = result["primary_team"],
        checklist      = result["checklist"],
        kg_paths       = [rag_schema.KgPath(**p) for p in result["kg_paths"]],
        related_changes= [c.get("summary", "") for c in recent_changes],
        rag_sources    = result["rag_sources"],
    )


@router.get("/kg/graph", summary="지식그래프 전체 조회 (시각화용)")
async def get_kg_graph(db: AsyncSession = Depends(get_db)):
    if kg_module.get_graph() is None:
        eq_all      = [_row_to_dict(e) for e in await crud.get_equipment(db)]
        dep_all     = [_row_to_dict(d) for d in await crud.get_dependencies(db)]
        factory_all = [_row_to_dict(f) for f in await crud.get_factories(db)]
        kg_module.build_knowledge_graph(eq_all, dep_all, factory_all)
    return kg_module.graph_to_dict()


@router.get("/status", summary="RAG 시스템 상태 확인")
async def rag_status():
    G = kg_module.get_graph()
    return {
        "vectorstore_indexed": vs_module.is_indexed(),
        "vectorstore_model_match": vs_module.index_matches_current_model(),
        "vectorstore_cached":  vs_module.FAISS_INDEX_NAME in vs_module._VECTORSTORE_CACHE,
        "kg_built":            G is not None,
        "kg_nodes":            G.number_of_nodes() if G else 0,
        "kg_edges":            G.number_of_edges() if G else 0,
    }
