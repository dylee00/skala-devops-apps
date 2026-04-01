# api/schemas/aiops.py
# Pydantic 스키마 (요청/응답 직렬화) — after_migration 스키마 기준

from pydantic import BaseModel, field_serializer
from datetime import datetime, timedelta
from typing import Optional

_ONE_DAY = timedelta(days=1)


def _minus1d(dt: datetime | None) -> str | None:
    """DB에서 불러온 날짜에 -1일 보정 후 ISO 문자열 반환."""
    if dt is None:
        return None
    return (dt - _ONE_DAY).strftime('%Y-%m-%dT%H:%M:%S')


# ─── Factory ───────────────────────────────────────────────
class FactoryOut(BaseModel):
    factory_id:   str
    factory_name: str
    location:     str
    timezone:     str

    model_config = {"from_attributes": True}


# ─── Equipment ─────────────────────────────────────────────
class EquipmentOut(BaseModel):
    equipment_id:   str
    factory_id:     str
    line_id:        str
    equipment_type: str
    vendor:         str
    model:          str
    install_date:   Optional[str]   = None
    criticality:    str
    name:    Optional[str]   = None
    status:  Optional[str]   = None
    uptime:  Optional[float] = None

    model_config = {"from_attributes": True}


# ─── Event ─────────────────────────────────────────────────
class LogOut(BaseModel):
    event_id:     str
    event_ts:     datetime
    equipment_id: str
    factory_id:   Optional[str] = None
    event_source: Optional[str] = None
    severity:     str
    event_code:   Optional[str] = None
    message:      Optional[str] = None

    model_config = {"from_attributes": True}

    @field_serializer('event_ts')
    def _fmt(self, v: datetime) -> str | None:
        return _minus1d(v)


# ─── ChangeHistory ─────────────────────────────────────────
class ChangeHistoryOut(BaseModel):
    change_id:           str
    change_type:         str
    target_equipment_id: Optional[str] = None
    date:                datetime
    changed_by:          str
    summary:             str

    model_config = {"from_attributes": True}

    @field_serializer('date')
    def _fmt(self, v: datetime) -> str | None:
        return _minus1d(v)


# ─── IncidentTicket ────────────────────────────────────────
class IncidentTicketOut(BaseModel):
    ticket_id:   str
    date:        datetime
    severity:    str
    description: Optional[str] = None
    owner_team:  str
    status:      str

    model_config = {"from_attributes": True}

    @field_serializer('date')
    def _fmt(self, v: datetime) -> str | None:
        return _minus1d(v)


# ─── Dependency ────────────────────────────────────────────
class DependencyOut(BaseModel):
    dependency_id:     str
    from_equipment_id: str
    to_equipment_id:   str
    dependency_type:   str
    link_type:         str
    direction:         str

    model_config = {"from_attributes": True}


# ─── KPI Stats ─────────────────────────────────────────────
class KpiStats(BaseModel):
    factory_count:        int
    equipment_count:      int
    crit_count:           int
    warn_count:           int
    open_ticket_count:    int
    down_equipment_count: int
