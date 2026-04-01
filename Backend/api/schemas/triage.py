# api/schemas/triage.py
# Triage Inbox (S4 상관분석) 스키마

from __future__ import annotations
from typing import List, Optional
from pydantic import BaseModel


class AlarmItem(BaseModel):
    event_id: str
    event_ts: str
    equipment_id: str
    equipment_name: Optional[str] = None
    severity: str
    message: str


class CorrelatedIncident(BaseModel):
    incident_id: str
    priority: str                       # CRITICAL / HIGH / MEDIUM
    title: str
    alarm_count: int
    start_ts: str
    equipment_ids: List[str]
    primary_equipment_id: Optional[str] = None
    routing_team: str
    routing_reason: str
    common_cause_equipment: List[str]   # KG 공통 상위 노드
    impact_scope: List[str]             # 영향 하위 장비
    alarms: List[AlarmItem]


class CorrelateRequest(BaseModel):
    factory_id: Optional[str] = None
    hours: int = 24
    time_window_minutes: int = 30


class TriageResponse(BaseModel):
    total_alarms: int
    noise_removed: int
    incident_count: int
    summary: str
    incidents: List[CorrelatedIncident]
