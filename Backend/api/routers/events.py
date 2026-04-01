# api/routers/events.py
# 로그/티켓/변경이력 엔드포인트 — after_migration 스키마 기준

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

import api.cruds.aiops as crud
import api.schemas.aiops as schema
from api.db import get_db

router = APIRouter(prefix="/api", tags=["이벤트/로그"])


@router.get("/logs", response_model=list[schema.LogOut], summary="로그 목록 조회")
async def list_logs(
    factory_id: Optional[str] = Query(None, description="공장 필터"),
    severity:   Optional[str] = Query(None, description="심각도 필터 (CRIT/WARN/INFO)"),
    limit:      int           = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
):
    return await crud.get_logs(db, factory_id=factory_id, severity=severity, limit=limit)


@router.get("/tickets", response_model=list[schema.IncidentTicketOut], summary="장애 티켓 목록 조회")
async def list_tickets(
    status: Optional[str] = Query(None, description="상태 필터 (OPEN/IN_PROGRESS/CLOSED)"),
    db: AsyncSession = Depends(get_db),
):
    """
    incident_ticket 테이블 조회.
    severity: S1(최고) ~ S4(일반)
    factory_id 필터 없음 (incident_ticket에 factory_id 컬럼 없음)
    """
    return await crud.get_tickets(db, status=status)


@router.get("/changes", response_model=list[schema.ChangeHistoryOut], summary="변경 이력 조회")
async def list_changes(
    factory_id: Optional[str] = Query(None, description="공장 필터 (equipment JOIN)"),
    hours:      int           = Query(720, description="최근 N시간 이내 (기본 720h = 30일)"),
    db: AsyncSession = Depends(get_db),
):
    return await crud.get_changes(db, factory_id=factory_id, hours=hours)
