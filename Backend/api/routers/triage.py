# api/routers/triage.py
# S4 Triage Inbox — 알람 상관분석 API

from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from api.db import get_db
from api.models.aiops import Event, Equipment
from api.rag import knowledge_graph as kg_module
from api.rag.correlator import correlate_alarms
from api.schemas.triage import CorrelateRequest, TriageResponse

router = APIRouter(prefix="/api/triage", tags=["triage"])


async def _fetch_alarms(
    db: AsyncSession,
    factory_id: Optional[str],
    hours: int,
) -> list[dict]:
    """DB에서 최근 hours 시간 내 CRIT/WARN 이벤트 조회."""
    since = datetime.utcnow() - timedelta(hours=hours)
    q = (
        select(Event)
        .where(and_(Event.event_ts >= since, Event.severity.in_(["CRIT", "WARN"])))
        .order_by(Event.event_ts.desc())
        .limit(500)
    )
    if factory_id:
        q = q.where(Event.factory_id == factory_id)

    result = await db.execute(q)
    rows = result.scalars().all()
    return [
        {
            "event_id":     r.event_id,
            "event_ts":     r.event_ts,
            "equipment_id": r.equipment_id,
            "factory_id":   r.factory_id,
            "severity":     r.severity,
            "message":      r.message or "",
        }
        for r in rows
    ]


async def _fetch_equipment_map(
    db: AsyncSession,
    factory_id: Optional[str],
) -> dict[str, dict]:
    """equipment_id → {name, equipment_type, criticality} 맵."""
    q = select(Equipment)
    if factory_id:
        q = q.where(Equipment.factory_id == factory_id)
    result = await db.execute(q)
    rows = result.scalars().all()
    return {
        r.equipment_id: {
            "name":           r.name or r.equipment_id,
            "equipment_type": r.equipment_type or "",
            "criticality":    r.criticality or "B",
        }
        for r in rows
    }


@router.post("/correlate", response_model=TriageResponse)
async def run_correlation(
    body: CorrelateRequest,
    db: AsyncSession = Depends(get_db),
):
    """알람 상관분석 실행 — 중복 제거, 그룹핑, 우선순위 산정, 팀 라우팅."""
    factory_id = body.factory_id if body.factory_id and body.factory_id != "ALL" else None

    alarms       = await _fetch_alarms(db, factory_id, body.hours)
    equipment_map = await _fetch_equipment_map(db, factory_id)
    kg           = kg_module.get_graph()

    result = correlate_alarms(
        alarms=alarms,
        equipment_map=equipment_map,
        kg=kg,
        time_window_min=body.time_window_minutes,
    )

    incident_count = len(result["incidents"])
    crit_count     = sum(1 for i in result["incidents"] if i["priority"] == "CRITICAL")

    summary = (
        f"총 {result['total_alarms']}건 알람 중 {result['noise_removed']}건 노이즈 제거. "
        f"{incident_count}개 Incident 생성 (CRITICAL {crit_count}건)."
    )

    return TriageResponse(
        total_alarms   = result["total_alarms"],
        noise_removed  = result["noise_removed"],
        incident_count = incident_count,
        summary        = summary,
        incidents      = result["incidents"],
    )


@router.get("/inbox", response_model=TriageResponse)
async def get_inbox(
    factory_id: Optional[str] = None,
    hours: int = 24,
    time_window_minutes: int = 30,
    db: AsyncSession = Depends(get_db),
):
    """대시보드 폴링용 — POST /correlate 와 동일한 로직."""
    return await run_correlation(
        body=CorrelateRequest(
            factory_id=factory_id,
            hours=hours,
            time_window_minutes=time_window_minutes,
        ),
        db=db,
    )
