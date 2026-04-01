# api/routers/equipment.py
# 장비/공장/의존관계/KPI 엔드포인트 — after_migration 스키마 기준

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

import api.cruds.aiops as crud
import api.schemas.aiops as schema
from api.db import get_db

router = APIRouter(prefix="/api", tags=["설비/공장"])


@router.get("/factories", response_model=list[schema.FactoryOut], summary="공장 목록 조회")
async def list_factories(db: AsyncSession = Depends(get_db)):
    return await crud.get_factories(db)


@router.get("/equipment", response_model=list[schema.EquipmentOut], summary="장비 목록 조회")
async def list_equipment(
    factory_id: Optional[str] = Query(None, description="공장 필터 (없으면 전체)"),
    db: AsyncSession = Depends(get_db),
):
    eq_list    = await crud.get_equipment(db, factory_id=factory_id)
    status_map = await crud.get_equipment_status_map(db)

    result = []
    for eq in eq_list:
        result.append(schema.EquipmentOut(
            equipment_id   = eq.equipment_id,
            factory_id     = eq.factory_id,
            line_id        = eq.line_id,
            equipment_type = eq.equipment_type,
            vendor         = eq.vendor,
            model          = eq.model,
            install_date   = str(eq.install_date) if eq.install_date else None,
            criticality    = eq.criticality,
            name           = eq.name,
            status         = status_map.get(eq.equipment_id, "RUNNING"),
            uptime         = None,
        ))
    return result


@router.get("/equipment/{equipment_id}", response_model=schema.EquipmentOut, summary="장비 단건 조회")
async def get_equipment(equipment_id: str, db: AsyncSession = Depends(get_db)):
    eq = await crud.get_equipment_by_id(db, equipment_id)
    if eq is None:
        raise HTTPException(status_code=404, detail=f"Equipment {equipment_id} not found")

    status_map = await crud.get_equipment_status_map(db)
    return schema.EquipmentOut(
        equipment_id   = eq.equipment_id,
        factory_id     = eq.factory_id,
        line_id        = eq.line_id,
        equipment_type = eq.equipment_type,
        vendor         = eq.vendor,
        model          = eq.model,
        install_date   = eq.install_date,
        criticality    = eq.criticality,
        name           = eq.name,
        status         = status_map.get(eq.equipment_id, "RUNNING"),
        uptime         = None,
    )


@router.get("/dependencies", response_model=list[schema.DependencyOut], summary="장비 의존관계 조회")
async def list_dependencies(
    factory_id: Optional[str] = Query(None, description="공장 필터"),
    db: AsyncSession = Depends(get_db),
):
    return await crud.get_dependencies(db, factory_id=factory_id)


@router.get("/stats", response_model=schema.KpiStats, summary="KPI 통계 조회")
async def get_stats(
    factory_id: Optional[str] = Query(None, description="공장 필터"),
    db: AsyncSession = Depends(get_db),
):
    return await crud.get_kpi_stats(db, factory_id=factory_id)
