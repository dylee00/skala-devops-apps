# api/models/aiops.py
# AIOps SQLAlchemy ORM 모델 — after_migration MySQL 스키마 기준 (읽기 전용)
#
# MySQL 실제 테이블:
#   factory / equipment / change_history / incident_ticket
#   event + event_value (log_key + log_value 에서 변경됨) / equipment_dependency
#   knowledge_record

from sqlalchemy import String, Float, Text, DateTime, ForeignKey, Date, DECIMAL, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, date as date_type
from api.db import Base


# =========================
# 1. 공장 정보 (factory)
# =========================
class Factory(Base):
    __tablename__ = "factory"

    factory_id:   Mapped[str] = mapped_column(String(20),  primary_key=True)
    factory_name: Mapped[str] = mapped_column(String(100), nullable=False)
    location:     Mapped[str] = mapped_column(String(200), nullable=False)
    timezone:     Mapped[str] = mapped_column(String(64),  nullable=False)

    equipment: Mapped[list["Equipment"]] = relationship(
        "Equipment", back_populates="factory", lazy="select"
    )


# =========================
# 2. 장비 정보 (equipment)
# =========================
class Equipment(Base):
    __tablename__ = "equipment"

    equipment_id:   Mapped[str]       = mapped_column(String(30),  primary_key=True)
    factory_id:     Mapped[str]       = mapped_column(ForeignKey("factory.factory_id"), nullable=False)
    line_id:        Mapped[str]       = mapped_column(String(30),  nullable=False)
    equipment_type: Mapped[str]       = mapped_column(String(16),  nullable=False)  # TOOL/NETWORK/POWER
    vendor:         Mapped[str]       = mapped_column(String(80),  nullable=False)
    model:          Mapped[str]       = mapped_column(String(80),  nullable=False)
    install_date:   Mapped[date_type] = mapped_column(Date,        nullable=False)  # MySQL DATE 타입
    criticality:    Mapped[str]       = mapped_column(String(1),   nullable=False)  # A/B/C

    factory:   Mapped["Factory"]          = relationship("Factory", back_populates="equipment")
    events:    Mapped[list["Event"]]      = relationship("Event", back_populates="equipment", lazy="select")
    from_deps: Mapped[list["Dependency"]] = relationship(
        "Dependency", foreign_keys="Dependency.from_equipment_id",
        back_populates="from_equipment", lazy="select"
    )
    to_deps:   Mapped[list["Dependency"]] = relationship(
        "Dependency", foreign_keys="Dependency.to_equipment_id",
        back_populates="to_equipment", lazy="select"
    )

    @property
    def name(self) -> str:
        """vendor + model 기반 파생 장비명 (DB 컬럼 없음)."""
        return f"{self.vendor} {self.model}"


# =========================
# 3. 변경작업 이력 (change_history)
# =========================
class ChangeHistory(Base):
    __tablename__ = "change_history"

    change_id:           Mapped[str]           = mapped_column(String(30),  primary_key=True)
    change_type:         Mapped[str]           = mapped_column(String(16),  nullable=False)
    target_equipment_id: Mapped[str | None]    = mapped_column(
        ForeignKey("equipment.equipment_id", ondelete="SET NULL"), nullable=True
    )
    date:       Mapped[datetime] = mapped_column(TIMESTAMP, nullable=False)
    changed_by: Mapped[str]     = mapped_column(String(80),  nullable=False)
    summary:    Mapped[str]     = mapped_column(String(255), nullable=False)


# =========================
# 4. 장애/티켓 (incident_ticket)
# =========================
class IncidentTicket(Base):
    __tablename__ = "incident_ticket"

    ticket_id:   Mapped[str]      = mapped_column(String(30), primary_key=True)
    date:        Mapped[datetime] = mapped_column(TIMESTAMP,  nullable=False)
    severity:    Mapped[str]      = mapped_column(String(2),  nullable=False)  # S1~S4
    description: Mapped[str]      = mapped_column(Text,       nullable=False)
    owner_team:  Mapped[str]      = mapped_column(String(80), nullable=False)
    status:      Mapped[str]      = mapped_column(String(16), nullable=False)


# =========================
# 5a. 이벤트 메시지 값 (event_value) — event와 1:1 관계
# =========================
class EventValue(Base):
    __tablename__ = "event_value"

    event_id: Mapped[str]        = mapped_column(ForeignKey("event.event_id"), primary_key=True)
    message:  Mapped[str | None] = mapped_column(Text, nullable=True)


# =========================
# 5b. 이벤트 (event) — MySQL 실제 테이블명: event (구 log_key에서 변경됨)
# =========================
class Event(Base):
    __tablename__ = "event"

    event_id:     Mapped[str]      = mapped_column(String(30),  primary_key=True)
    event_ts:     Mapped[datetime] = mapped_column(TIMESTAMP,   nullable=False)
    event_source: Mapped[str]      = mapped_column(String(16),  nullable=False)
    equipment_id: Mapped[str]      = mapped_column(ForeignKey("equipment.equipment_id"), nullable=False)
    factory_id:   Mapped[str]      = mapped_column(String(20),  nullable=False)
    severity:     Mapped[str]      = mapped_column(String(8),   nullable=False)  # INFO/WARN/CRIT
    event_code:   Mapped[str]      = mapped_column(String(32),  nullable=False)

    equipment: Mapped["Equipment"]         = relationship("Equipment", back_populates="events")
    _value:    Mapped["EventValue | None"] = relationship("EventValue", uselist=False, lazy="joined")

    @property
    def message(self) -> str | None:
        """event_value 테이블의 message 컬럼 (없으면 None)."""
        return self._value.message if self._value else None


# =========================
# 6. 장비 의존관계 (equipment_dependency)
#    after_migration_new2.sql에서 DB 레벨 FK 제약은 제거됨 (from/to 장비 FK 미적용)
#    단, SQLAlchemy ORM relationship 추론에 ForeignKey 선언은 유지
#    dependency_type: CONNECTED_TO / DEPENDS_ON / POWERED_BY / UPSTREAM_OF / DOWNSTREAM_OF
# =========================
class Dependency(Base):
    __tablename__ = "equipment_dependency"

    dependency_id:     Mapped[str]           = mapped_column(String(32),  primary_key=True)
    from_equipment_id: Mapped[str]           = mapped_column(
        ForeignKey("equipment.equipment_id"), nullable=False
    )
    to_equipment_id:   Mapped[str]           = mapped_column(
        ForeignKey("equipment.equipment_id"), nullable=False
    )
    dependency_type:   Mapped[str]           = mapped_column(String(32),  nullable=False)
    link_type:         Mapped[str]           = mapped_column(String(16),  nullable=False, default="LOGICAL")
    direction:         Mapped[str]           = mapped_column(String(8),   nullable=False, default="UNI")
    confidence:        Mapped[float | None]  = mapped_column(DECIMAL(5, 4), nullable=True)
    valid_from:        Mapped[datetime]      = mapped_column(TIMESTAMP,   nullable=False)
    valid_to:          Mapped[datetime|None] = mapped_column(TIMESTAMP,   nullable=True)
    source:            Mapped[str]           = mapped_column(String(64),  nullable=False)
    created_at:        Mapped[datetime]      = mapped_column(TIMESTAMP,   nullable=False)

    from_equipment: Mapped["Equipment"] = relationship(
        "Equipment", foreign_keys=[from_equipment_id], back_populates="from_deps"
    )
    to_equipment: Mapped["Equipment"] = relationship(
        "Equipment", foreign_keys=[to_equipment_id], back_populates="to_deps"
    )


# =========================
# 7. 통합 지식 레코드 (knowledge_record) — after_migration_new2.sql 신규 테이블
#    incident_ticket(TICKET) + change_history(CHANGE) 데이터를 통합한 읽기 전용 뷰
# =========================
class KnowledgeRecord(Base):
    __tablename__ = "knowledge_record"

    knowledge_record_id:   Mapped[str]           = mapped_column(String(40),  primary_key=True)
    knowledge_record_type: Mapped[str]           = mapped_column(String(16),  nullable=False)  # LOG/TICKET/CHANGE
    severity:              Mapped[str]           = mapped_column(String(4),   nullable=False)   # 1~4
    date:                  Mapped[datetime]      = mapped_column(TIMESTAMP,   nullable=False)
    factory_id:            Mapped[str | None]    = mapped_column(
        ForeignKey("factory.factory_id", ondelete="SET NULL"), nullable=True
    )
    line_id:               Mapped[str | None]    = mapped_column(String(30),  nullable=True)
    primary_equipment_id:  Mapped[str | None]    = mapped_column(
        ForeignKey("equipment.equipment_id", ondelete="SET NULL"), nullable=True
    )
    title:      Mapped[str] = mapped_column(String(255), nullable=False)
    summary:    Mapped[str] = mapped_column(Text,        nullable=False)
    source_table: Mapped[str] = mapped_column(String(64), nullable=False)
    source_pk:    Mapped[str] = mapped_column(String(30), nullable=False)
    created_ts:   Mapped[datetime] = mapped_column(TIMESTAMP, nullable=False)
