# api/cruds/aiops.py
# DB CRUD 연산 — after_migration 스키마 기준

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func, distinct
from datetime import datetime, timedelta, timezone
from typing import Optional

# MySQL 세션 타임존이 KST(+09:00)로 설정되어 있으므로
# 날짜 비교 파라미터도 KST 기준 naive datetime 사용
_KST = timezone(timedelta(hours=9))

def _now() -> datetime:
    """현재 KST 시각 (naive datetime) — MySQL 세션 타임존 KST 기준 비교용."""
    return datetime.now(_KST).replace(tzinfo=None)

from api.models.aiops import Factory, Equipment, Event, IncidentTicket, ChangeHistory, Dependency


# ─── Factory ───────────────────────────────────────────────
async def get_factories(db: AsyncSession) -> list[Factory]:
    result = await db.execute(select(Factory))
    return list(result.scalars().all())


# ─── Equipment ─────────────────────────────────────────────
async def get_equipment(db: AsyncSession, factory_id: Optional[str] = None) -> list[Equipment]:
    q = select(Equipment)
    if factory_id and factory_id != "ALL":
        q = q.where(Equipment.factory_id == factory_id)
    result = await db.execute(q)
    return list(result.scalars().all())


async def get_equipment_by_id(db: AsyncSession, equipment_id: str) -> Optional[Equipment]:
    result = await db.execute(
        select(Equipment).where(Equipment.equipment_id == equipment_id)
    )
    return result.scalar_one_or_none()


async def get_equipment_status_map(db: AsyncSession) -> dict[str, str]:
    """
    최근 24h 이벤트의 최고 심각도를 기반으로 장비 상태 파생.
    CRIT 이벤트 보유 → DOWN, WARN → WARNING, 없음/INFO → RUNNING
    """
    since = _now() - timedelta(hours=24)

    crit_q = select(Event.equipment_id).where(
        and_(Event.severity == "CRIT", Event.event_ts >= since)
    ).distinct()
    warn_q = select(Event.equipment_id).where(
        and_(Event.severity == "WARN", Event.event_ts >= since)
    ).distinct()

    crit_ids = set((await db.execute(crit_q)).scalars().all())
    warn_ids  = set((await db.execute(warn_q)).scalars().all())

    def _status(eq_id: str) -> str:
        if eq_id in crit_ids:
            return "DOWN"
        if eq_id in warn_ids:
            return "WARNING"
        return "RUNNING"

    # 전체 장비에 대해 파생 상태 맵 반환 (장비 목록 먼저 조회)
    all_eq = (await db.execute(select(Equipment.equipment_id))).scalars().all()
    return {eq_id: _status(eq_id) for eq_id in all_eq}


# ─── Event ─────────────────────────────────────────────────
async def get_logs(
    db: AsyncSession,
    factory_id: Optional[str] = None,
    severity: Optional[str] = None,
    limit: int = 100,
) -> list[Event]:
    q = select(Event).order_by(Event.event_ts.desc())
    if factory_id and factory_id != "ALL":
        q = q.where(Event.factory_id == factory_id)
    if severity and severity != "ALL":
        q = q.where(Event.severity == severity)
    q = q.limit(limit)
    result = await db.execute(q)
    return list(result.scalars().all())


async def get_logs_for_equipment(
    db: AsyncSession,
    equipment_id: str,
    hours: int = 72,
) -> list[Event]:
    since = _now() - timedelta(hours=hours)
    result = await db.execute(
        select(Event)
        .where(and_(Event.equipment_id == equipment_id, Event.event_ts >= since))
        .order_by(Event.event_ts.desc())
        .limit(20)
    )
    return list(result.scalars().all())


# ─── IncidentTicket ────────────────────────────────────────
async def get_tickets(
    db: AsyncSession,
    status: Optional[str] = None,
) -> list[IncidentTicket]:
    """티켓 목록 조회. severity는 S1~S4."""
    q = select(IncidentTicket).order_by(IncidentTicket.date.desc())
    if status and status != "ALL":
        q = q.where(IncidentTicket.status == status)
    result = await db.execute(q)
    return list(result.scalars().all())


# ─── ChangeHistory ─────────────────────────────────────────
async def get_changes(
    db: AsyncSession,
    factory_id: Optional[str] = None,
    hours: int = 720,   # 30일 기본값 (기록이 역사적 날짜임)
) -> list[ChangeHistory]:
    since = _now() - timedelta(hours=hours)
    q = (
        select(ChangeHistory)
        .where(ChangeHistory.date >= since)
        .order_by(ChangeHistory.date.desc())
    )
    if factory_id and factory_id != "ALL":
        # change_history에 factory_id 없음 → equipment JOIN으로 필터
        q = (
            q.join(
                Equipment,
                ChangeHistory.target_equipment_id == Equipment.equipment_id,
                isouter=True,
            ).where(
                or_(
                    Equipment.factory_id == factory_id,
                    ChangeHistory.target_equipment_id.is_(None),
                )
            )
        )
    result = await db.execute(q)
    return list(result.scalars().all())


async def get_recent_changes_for_equipment(
    db: AsyncSession,
    equipment_id: str,
    hours: int = 720,
) -> list[ChangeHistory]:
    since = _now() - timedelta(hours=hours)
    result = await db.execute(
        select(ChangeHistory)
        .where(
            and_(
                ChangeHistory.target_equipment_id == equipment_id,
                ChangeHistory.date >= since,
            )
        )
        .order_by(ChangeHistory.date.desc())
        .limit(10)
    )
    return list(result.scalars().all())


# ─── Dependency ────────────────────────────────────────────
async def get_dependencies(
    db: AsyncSession,
    factory_id: Optional[str] = None,
) -> list[Dependency]:
    q = select(Dependency)
    if factory_id and factory_id != "ALL":
        q = q.join(
            Equipment, Dependency.from_equipment_id == Equipment.equipment_id
        ).where(Equipment.factory_id == factory_id)
    result = await db.execute(q)
    return list(result.scalars().all())


async def get_neighbors(db: AsyncSession, equipment_id: str) -> list[Dependency]:
    result = await db.execute(
        select(Dependency).where(
            or_(
                Dependency.from_equipment_id == equipment_id,
                Dependency.to_equipment_id == equipment_id,
            )
        )
    )
    return list(result.scalars().all())


# ─── KPI Stats ─────────────────────────────────────────────
async def get_kpi_stats(db: AsyncSession, factory_id: Optional[str] = None):
    factories_q = select(Factory)
    if factory_id and factory_id != "ALL":
        factories_q = factories_q.where(Factory.factory_id == factory_id)
    f_count = len((await db.execute(factories_q)).scalars().all())

    eq_q = select(Equipment)
    if factory_id and factory_id != "ALL":
        eq_q = eq_q.where(Equipment.factory_id == factory_id)
    all_eq = (await db.execute(eq_q)).scalars().all()
    eq_ids = {e.equipment_id for e in all_eq}

    log_q = select(Event)
    if factory_id and factory_id != "ALL":
        log_q = log_q.where(Event.factory_id == factory_id)
    all_logs = (await db.execute(log_q)).scalars().all()

    # CRIT 이벤트 보유 장비 수 → down_equipment_count
    since_24h = _now() - timedelta(hours=24)
    crit_eq_q = select(Event.equipment_id).where(
        and_(Event.severity == "CRIT", Event.event_ts >= since_24h)
    ).distinct()
    crit_eq_ids = set((await db.execute(crit_eq_q)).scalars().all())
    if factory_id and factory_id != "ALL":
        crit_eq_ids &= eq_ids

    tk_q = select(IncidentTicket).where(
        IncidentTicket.status.in_(["OPEN", "IN_PROGRESS"])
    )
    open_tickets = (await db.execute(tk_q)).scalars().all()

    return {
        "factory_count":        f_count,
        "equipment_count":      len(all_eq),
        "crit_count":           sum(1 for l in all_logs if l.severity == "CRIT"),
        "warn_count":           sum(1 for l in all_logs if l.severity == "WARN"),
        "open_ticket_count":    len(open_tickets),
        "down_equipment_count": len(crit_eq_ids),
    }
