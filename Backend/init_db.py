# init_db.py
# SQLite DB 초기화 — after_migration 스키마 기준
# 실행: python init_db.py

import asyncio
import os
from datetime import datetime, timedelta

from dotenv import load_dotenv
load_dotenv()

from sqlalchemy.ext.asyncio import AsyncSession
from api.db import async_engine, AsyncSessionLocal, Base
from api.models.aiops import Factory, Equipment, Event, IncidentTicket, ChangeHistory, Dependency


async def create_tables():
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    print("✅ 테이블 생성 완료")


async def insert_sample_data():
    async with AsyncSessionLocal() as db:

        # ── 1. 공장 (SQL 모크 데이터와 동일) ────────────────
        factories = [
            Factory(factory_id="F001", factory_name="Cheonan Fab",  location="Cheonan, KR",     timezone="Asia/Seoul"),
            Factory(factory_id="F002", factory_name="Icheon Fab",   location="Icheon, KR",      timezone="Asia/Seoul"),
            Factory(factory_id="F003", factory_name="Austin Fab",   location="Austin, TX, US",  timezone="America/Chicago"),
            Factory(factory_id="F004", factory_name="Daejeon Fab",  location="Daejeon, KR",     timezone="Asia/Seoul"),
            Factory(factory_id="F005", factory_name="Dresden Fab",  location="Dresden, DE",     timezone="Europe/Berlin"),
            Factory(factory_id="F006", factory_name="Hsinchu Fab",  location="Hsinchu, TW",     timezone="Asia/Taipei"),
        ]
        db.add_all(factories)
        await db.flush()

        # ── 2. 장비 (SQL 모크 데이터와 동일) ─────────────────
        equipment_data = [
            # F001 Cheonan
            Equipment(equipment_id="E1001", factory_id="F001", line_id="LINE-01", equipment_type="TOOL",    vendor="AMAT",       model="Endura-200",    install_date="2022-03-14", criticality="A"),
            Equipment(equipment_id="E1002", factory_id="F001", line_id="LINE-01", equipment_type="NETWORK", vendor="Cisco",      model="N9K-93180",     install_date="2021-11-02", criticality="B"),
            Equipment(equipment_id="E1003", factory_id="F001", line_id="LINE-02", equipment_type="POWER",   vendor="Schneider",  model="Galaxy-VM",     install_date="2020-06-20", criticality="A"),
            Equipment(equipment_id="E1004", factory_id="F001", line_id="LINE-02", equipment_type="TOOL",    vendor="KLA",        model="Tencor-8800",   install_date="2021-02-18", criticality="B"),
            Equipment(equipment_id="E1005", factory_id="F001", line_id="LINE-03", equipment_type="NETWORK", vendor="Arista",     model="7050X3",        install_date="2024-09-03", criticality="B"),
            Equipment(equipment_id="E1006", factory_id="F001", line_id="LINE-03", equipment_type="POWER",   vendor="Eaton",      model="93PM",          install_date="2020-12-01", criticality="C"),
            Equipment(equipment_id="E1007", factory_id="F001", line_id="LINE-04", equipment_type="TOOL",    vendor="ASML",       model="NXT-1980Di",    install_date="2022-05-25", criticality="A"),
            Equipment(equipment_id="E1008", factory_id="F001", line_id="LINE-04", equipment_type="NETWORK", vendor="Cisco",      model="C9500",         install_date="2023-10-10", criticality="B"),
            # F002 Icheon
            Equipment(equipment_id="E2001", factory_id="F002", line_id="LINE-07", equipment_type="TOOL",    vendor="Lam",        model="Kiyo-45",       install_date="2023-01-09", criticality="A"),
            Equipment(equipment_id="E2002", factory_id="F002", line_id="LINE-07", equipment_type="NETWORK", vendor="Juniper",    model="QFX5120",       install_date="2022-08-30", criticality="B"),
            Equipment(equipment_id="E2003", factory_id="F002", line_id="LINE-08", equipment_type="TOOL",    vendor="AMAT",       model="Producer-SE",   install_date="2023-06-12", criticality="A"),
            Equipment(equipment_id="E2004", factory_id="F002", line_id="LINE-08", equipment_type="POWER",   vendor="Vertiv",     model="Liebert-EXS",   install_date="2021-07-19", criticality="B"),
            Equipment(equipment_id="E2005", factory_id="F002", line_id="LINE-09", equipment_type="NETWORK", vendor="Cisco",      model="N9K-9364C",     install_date="2020-03-07", criticality="B"),
            Equipment(equipment_id="E2006", factory_id="F002", line_id="LINE-09", equipment_type="TOOL",    vendor="TokyoElec",  model="Trias-EX2",     install_date="2020-09-09", criticality="B"),
            Equipment(equipment_id="E2007", factory_id="F002", line_id="LINE-10", equipment_type="POWER",   vendor="Schneider",  model="Symmetra-PX",   install_date="2018-08-14", criticality="C"),
            # F003 Austin
            Equipment(equipment_id="E3001", factory_id="F003", line_id="LINE-03", equipment_type="TOOL",    vendor="TokyoElec",  model="Trias-EX",      install_date="2019-04-11", criticality="B"),
            Equipment(equipment_id="E3002", factory_id="F003", line_id="LINE-03", equipment_type="NETWORK", vendor="Cisco",      model="N9K-93180",     install_date="2021-11-02", criticality="B"),
            Equipment(equipment_id="E3003", factory_id="F003", line_id="LINE-04", equipment_type="POWER",   vendor="Schneider",  model="Galaxy-VM",     install_date="2020-06-20", criticality="A"),
            Equipment(equipment_id="E3004", factory_id="F003", line_id="LINE-04", equipment_type="TOOL",    vendor="Lam",        model="Sensei",        install_date="2021-09-30", criticality="A"),
            Equipment(equipment_id="E3005", factory_id="F003", line_id="LINE-05", equipment_type="NETWORK", vendor="Juniper",    model="EX4650",        install_date="2023-06-20", criticality="B"),
            # F004 Daejeon
            Equipment(equipment_id="E4001", factory_id="F004", line_id="LINE-01", equipment_type="TOOL",    vendor="Lam",        model="Kiyo-45",       install_date="2023-01-09", criticality="A"),
            Equipment(equipment_id="E4002", factory_id="F004", line_id="LINE-01", equipment_type="NETWORK", vendor="Juniper",    model="QFX5120",       install_date="2022-08-30", criticality="B"),
            Equipment(equipment_id="E4003", factory_id="F004", line_id="LINE-02", equipment_type="POWER",   vendor="Eaton",      model="9PX",           install_date="2022-02-02", criticality="B"),
            # F005 Dresden
            Equipment(equipment_id="E5001", factory_id="F005", line_id="LINE-05", equipment_type="TOOL",    vendor="AMAT",       model="Endura-300",    install_date="2022-10-21", criticality="A"),
            Equipment(equipment_id="E5002", factory_id="F005", line_id="LINE-05", equipment_type="NETWORK", vendor="Arista",     model="7280R3",        install_date="2022-11-11", criticality="B"),
            Equipment(equipment_id="E5003", factory_id="F005", line_id="LINE-06", equipment_type="POWER",   vendor="Vertiv",     model="EXL-S1",        install_date="2019-05-05", criticality="C"),
            # F006 Hsinchu
            Equipment(equipment_id="E6001", factory_id="F006", line_id="LINE-11", equipment_type="TOOL",    vendor="ASML",       model="NXT-2050i",     install_date="2024-01-15", criticality="A"),
            Equipment(equipment_id="E6002", factory_id="F006", line_id="LINE-11", equipment_type="NETWORK", vendor="Cisco",      model="C9300",         install_date="2023-12-01", criticality="B"),
            Equipment(equipment_id="E6003", factory_id="F006", line_id="LINE-12", equipment_type="POWER",   vendor="Schneider",  model="Easy-UPS",      install_date="2022-03-03", criticality="B"),
        ]
        db.add_all(equipment_data)
        await db.flush()

        # ── 3. 변경이력 (SQL 모크 데이터와 동일) ──────────────
        changes = [
            ChangeHistory(change_id="C0001", change_type="PATCH",   target_equipment_id="E1002", date=datetime(2026,2,5,2,10),   changed_by="netops_park",  summary="Switch firmware patch to address packet drops"),
            ChangeHistory(change_id="C0002", change_type="RECIPE",  target_equipment_id="E1001", date=datetime(2026,2,6,10,35),  changed_by="proc_kim",     summary="Updated etch recipe: step2 gas flow optimization"),
            ChangeHistory(change_id="C0003", change_type="POWER",   target_equipment_id="E1003", date=datetime(2026,2,7,1,20),   changed_by="fac_lee",      summary="UPS battery module replacement (preventive)"),
            ChangeHistory(change_id="C0005", change_type="PATCH",   target_equipment_id="E2002", date=datetime(2026,2,9,6,45),   changed_by="netops_park",  summary="Applied QFX security patch and reboot window"),
            ChangeHistory(change_id="C0006", change_type="RECIPE",  target_equipment_id="E1007", date=datetime(2026,2,10,9,15),  changed_by="proc_kim",     summary="Updated litho recipe: overlay correction recalibration"),
            ChangeHistory(change_id="C0007", change_type="NETWORK", target_equipment_id="E1005", date=datetime(2026,2,10,23,50), changed_by="netops_park",  summary="Adjusted QoS policy for MES traffic priority"),
            ChangeHistory(change_id="C0008", change_type="POWER",   target_equipment_id="E1006", date=datetime(2026,2,11,1,5),   changed_by="fac_lee",      summary="Replaced degraded capacitor bank in UPS module"),
            ChangeHistory(change_id="C0009", change_type="PATCH",   target_equipment_id="E3002", date=datetime(2026,2,11,3,30),  changed_by="netops_choi",  summary="Patched NX-OS to resolve vulnerability and rebooted"),
            ChangeHistory(change_id="C0010", change_type="PATCH",   target_equipment_id="E2005", date=datetime(2026,2,12,2,20),  changed_by="netops_park",  summary="Applied security patch and rotated admin credentials"),
            ChangeHistory(change_id="C0011", change_type="RECIPE",  target_equipment_id="E2006", date=datetime(2026,2,12,15,40), changed_by="proc_han",     summary="Tuned etch parameters: reduced micro-trenching"),
            ChangeHistory(change_id="C0012", change_type="POWER",   target_equipment_id="E2007", date=datetime(2026,2,12,5,10),  changed_by="fac_han",      summary="Performed preventive maintenance: fan + filter replacement"),
            ChangeHistory(change_id="C0013", change_type="NETWORK", target_equipment_id="E4002", date=datetime(2026,2,6,0,40),   changed_by="netops_choi",  summary="Enabled storm-control and updated spanning-tree settings"),
            ChangeHistory(change_id="C0014", change_type="RECIPE",  target_equipment_id="E4001", date=datetime(2026,2,6,11,25),  changed_by="proc_kim",     summary="Modified deposition recipe: reduced chamber pressure drift"),
            ChangeHistory(change_id="C0015", change_type="PATCH",   target_equipment_id="E5002", date=datetime(2026,2,7,4,55),   changed_by="netops_park",  summary="Upgraded EOS image and validated BGP sessions"),
            ChangeHistory(change_id="C0016", change_type="POWER",   target_equipment_id="E5003", date=datetime(2026,2,8,1,35),   changed_by="fac_son",      summary="Battery string health check and replaced weak cells"),
            ChangeHistory(change_id="C0017", change_type="NETWORK", target_equipment_id="E6002", date=datetime(2026,2,9,23,10),  changed_by="netops_choi",  summary="Updated NTP sources and tightened ACL rules"),
            ChangeHistory(change_id="C0018", change_type="RECIPE",  target_equipment_id="E6001", date=datetime(2026,2,10,16,45), changed_by="litho_kang",   summary="Adjusted exposure dose table; verified CDU trend"),
            ChangeHistory(change_id="C0019", change_type="PATCH",   target_equipment_id="E1002", date=datetime(2026,1,28,2,5),   changed_by="netops_park",  summary="Applied interim hotfix for known memory leak"),
            ChangeHistory(change_id="C0020", change_type="RECIPE",  target_equipment_id="E1001", date=datetime(2026,1,29,16,45), changed_by="proc_kim",     summary="Rollback etch recipe parameters to prior stable version"),
        ]
        db.add_all(changes)
        await db.flush()

        # ── 4. 장애 티켓 (SQL 모크 데이터와 동일) ─────────────
        tickets = [
            IncidentTicket(ticket_id="T0001", date=datetime(2026,2,6,11,5),   severity="S2", description="Increased wafer defect rate detected on LINE-01 after recipe change",               owner_team="PROCESS_TEAM", status="IN_PROGRESS"),
            IncidentTicket(ticket_id="T0002", date=datetime(2026,2,5,2,30),   severity="S1", description="Factory network instability: intermittent packet loss affecting MES",               owner_team="NETOPS",       status="CLOSED"),
            IncidentTicket(ticket_id="T0003", date=datetime(2026,2,9,7,10),   severity="S3", description="Minor latency on LINE-07 switch after patch; monitoring ongoing",                   owner_team="NETOPS",       status="OPEN"),
            IncidentTicket(ticket_id="T0004", date=datetime(2026,2,7,1,40),   severity="S2", description="UPS alarm triggered during battery replacement; no downtime",                        owner_team="FACILITY",     status="CLOSED"),
            IncidentTicket(ticket_id="T0005", date=datetime(2026,2,8,4,15),   severity="S4", description="Non-critical alert: routing policy change log review requested",                     owner_team="NETOPS",       status="OPEN"),
            IncidentTicket(ticket_id="T0006", date=datetime(2026,2,10,10,20), severity="S3", description="Metrology alerts increased on LINE-04 after recipe update; verifying baselines",    owner_team="METROLOGY",    status="OPEN"),
            IncidentTicket(ticket_id="T0007", date=datetime(2026,2,10,23,58), severity="S2", description="MES traffic delayed intermittently on LINE-03; suspected QoS misconfiguration",    owner_team="NETOPS",       status="IN_PROGRESS"),
            IncidentTicket(ticket_id="T0008", date=datetime(2026,2,11,1,20),  severity="S2", description="UPS warnings persisted after maintenance; monitoring temperature spikes",             owner_team="FACILITY",     status="OPEN"),
            IncidentTicket(ticket_id="T0009", date=datetime(2026,2,11,3,50),  severity="S4", description="Post-patch verification completed; network health checks passed",                    owner_team="NETOPS",       status="CLOSED"),
            IncidentTicket(ticket_id="T0010", date=datetime(2026,2,12,2,45),  severity="S3", description="Switch reboot caused brief disconnect; impact limited to LINE-09 monitoring",       owner_team="NETOPS",       status="CLOSED"),
            IncidentTicket(ticket_id="T0011", date=datetime(2026,2,12,16,10), severity="S2", description="Defect spike observed after etch tuning on LINE-09; running correlation analysis",  owner_team="PROCESS_TEAM", status="IN_PROGRESS"),
            IncidentTicket(ticket_id="T0012", date=datetime(2026,2,12,5,35),  severity="S4", description="Preventive facility maintenance completed; minor log alerts under review",           owner_team="FACILITY",     status="CLOSED"),
            IncidentTicket(ticket_id="T0013", date=datetime(2026,2,6,1,10),   severity="S2", description="Broadcast storm suspected on F004 LINE-01 network; isolating affected ports",       owner_team="NETOPS",       status="IN_PROGRESS"),
            IncidentTicket(ticket_id="T0014", date=datetime(2026,2,6,12,10),  severity="S2", description="Yield drop suspected after deposition recipe change on F004 LINE-01; sampling expanded", owner_team="PROCESS_TEAM", status="OPEN"),
            IncidentTicket(ticket_id="T0015", date=datetime(2026,2,7,5,30),   severity="S4", description="Routing convergence slower than expected after upgrade; review requested",            owner_team="NETOPS",       status="OPEN"),
            IncidentTicket(ticket_id="T0016", date=datetime(2026,2,8,2,10),   severity="S3", description="Battery health check triggered repeated warnings; replacement scheduled",              owner_team="FACILITY",     status="IN_PROGRESS"),
            IncidentTicket(ticket_id="T0017", date=datetime(2026,2,9,23,40),  severity="S4", description="NTP drift alerts after config change; validating time sync across factories",        owner_team="NETOPS",       status="OPEN"),
            IncidentTicket(ticket_id="T0018", date=datetime(2026,1,28,2,30),  severity="S1", description="Memory leak caused control-plane instability; emergency mitigation applied",         owner_team="NETOPS",       status="CLOSED"),
            IncidentTicket(ticket_id="T0019", date=datetime(2026,1,29,17,10), severity="S2", description="Recipe rollback executed due to defect spike; monitoring recovery trend",            owner_team="PROCESS_TEAM", status="CLOSED"),
            IncidentTicket(ticket_id="T0020", date=datetime(2026,2,4,6,30),   severity="S3", description="PDU breaker replacement completed; load distribution logs under review",             owner_team="FACILITY",     status="CLOSED"),
        ]
        db.add_all(tickets)
        await db.flush()

        # ── 5. 이벤트 — datetime.utcnow() 기준 (항상 최신) ──
        base_dt = datetime.utcnow().replace(microsecond=0)

        logs = [
            # F001 Cheonan — LINE-01 네트워크/TOOL 이슈 (CRIT, 상관분석 테스트용)
            Event(event_id="LOG-001", event_ts=base_dt-timedelta(hours=1,minutes=15),  event_source="NETWORK", equipment_id="E1002", factory_id="F001", severity="CRIT", event_code="NET-001"),
            Event(event_id="LOG-002", event_ts=base_dt-timedelta(hours=1,minutes=5),   event_source="TOOL",    equipment_id="E1001", factory_id="F001", severity="WARN", event_code="TOOL-001"),
            Event(event_id="LOG-003", event_ts=base_dt-timedelta(hours=1,minutes=20),  event_source="NETWORK", equipment_id="E1002", factory_id="F001", severity="CRIT", event_code="NET-002"),
            Event(event_id="LOG-004", event_ts=base_dt-timedelta(hours=2,minutes=30),  event_source="TOOL",    equipment_id="E1007", factory_id="F001", severity="CRIT", event_code="LITHO-001"),
            Event(event_id="LOG-005", event_ts=base_dt-timedelta(hours=2,minutes=20),  event_source="NETWORK", equipment_id="E1005", factory_id="F001", severity="WARN", event_code="NET-003"),
            Event(event_id="LOG-006", event_ts=base_dt-timedelta(hours=3),             event_source="POWER",   equipment_id="E1003", factory_id="F001", severity="WARN", event_code="PWR-001"),
            Event(event_id="LOG-007", event_ts=base_dt-timedelta(hours=1,minutes=45),  event_source="TOOL",    equipment_id="E1004", factory_id="F001", severity="WARN", event_code="METRO-001"),
            Event(event_id="LOG-008", event_ts=base_dt-timedelta(hours=2,minutes=10),  event_source="TOOL",    equipment_id="E1007", factory_id="F001", severity="CRIT", event_code="LITHO-002"),
            Event(event_id="LOG-009", event_ts=base_dt-timedelta(hours=4),             event_source="POWER",   equipment_id="E1006", factory_id="F001", severity="WARN", event_code="PWR-002"),
            # F002 Icheon — LINE-07/08 TOOL 이슈
            Event(event_id="LOG-010", event_ts=base_dt-timedelta(hours=4,minutes=30),  event_source="TOOL",    equipment_id="E2001", factory_id="F002", severity="CRIT", event_code="TOOL-002"),
            Event(event_id="LOG-011", event_ts=base_dt-timedelta(hours=4,minutes=50),  event_source="TOOL",    equipment_id="E2001", factory_id="F002", severity="CRIT", event_code="TOOL-003"),
            Event(event_id="LOG-012", event_ts=base_dt-timedelta(hours=5),             event_source="NETWORK", equipment_id="E2002", factory_id="F002", severity="WARN", event_code="NET-004"),
            Event(event_id="LOG-013", event_ts=base_dt-timedelta(hours=5,minutes=30),  event_source="TOOL",    equipment_id="E2003", factory_id="F002", severity="WARN", event_code="TOOL-004"),
            Event(event_id="LOG-014", event_ts=base_dt-timedelta(hours=6),             event_source="TOOL",    equipment_id="E2006", factory_id="F002", severity="WARN", event_code="TOOL-005"),
            Event(event_id="LOG-015", event_ts=base_dt-timedelta(hours=6,minutes=30),  event_source="NETWORK", equipment_id="E2005", factory_id="F002", severity="WARN", event_code="NET-005"),
            Event(event_id="LOG-016", event_ts=base_dt-timedelta(hours=7),             event_source="POWER",   equipment_id="E2007", factory_id="F002", severity="WARN", event_code="PWR-003"),
            Event(event_id="LOG-017", event_ts=base_dt-timedelta(hours=5,minutes=15),  event_source="POWER",   equipment_id="E2004", factory_id="F002", severity="INFO", event_code="PWR-004"),
            # F003 Austin — 네트워크 이슈
            Event(event_id="LOG-018", event_ts=base_dt-timedelta(hours=8),             event_source="NETWORK", equipment_id="E3002", factory_id="F003", severity="CRIT", event_code="NET-006"),
            Event(event_id="LOG-019", event_ts=base_dt-timedelta(hours=7,minutes=45),  event_source="TOOL",    equipment_id="E3001", factory_id="F003", severity="WARN", event_code="TOOL-006"),
            Event(event_id="LOG-020", event_ts=base_dt-timedelta(hours=9),             event_source="POWER",   equipment_id="E3003", factory_id="F003", severity="INFO", event_code="PWR-005"),
            Event(event_id="LOG-021", event_ts=base_dt-timedelta(hours=10),            event_source="TOOL",    equipment_id="E3004", factory_id="F003", severity="INFO", event_code="TOOL-007"),
            # F004 Daejeon — 브로드캐스트 스톰
            Event(event_id="LOG-022", event_ts=base_dt-timedelta(hours=12),            event_source="NETWORK", equipment_id="E4002", factory_id="F004", severity="CRIT", event_code="NET-007"),
            Event(event_id="LOG-023", event_ts=base_dt-timedelta(hours=11,minutes=50), event_source="TOOL",    equipment_id="E4001", factory_id="F004", severity="WARN", event_code="TOOL-008"),
            Event(event_id="LOG-024", event_ts=base_dt-timedelta(hours=12,minutes=10), event_source="TOOL",    equipment_id="E4001", factory_id="F004", severity="CRIT", event_code="TOOL-009"),
            Event(event_id="LOG-025", event_ts=base_dt-timedelta(hours=13),            event_source="POWER",   equipment_id="E4003", factory_id="F004", severity="INFO", event_code="PWR-006"),
            # F005 Dresden
            Event(event_id="LOG-026", event_ts=base_dt-timedelta(hours=14),            event_source="NETWORK", equipment_id="E5002", factory_id="F005", severity="WARN", event_code="NET-008"),
            Event(event_id="LOG-027", event_ts=base_dt-timedelta(hours=15),            event_source="TOOL",    equipment_id="E5001", factory_id="F005", severity="INFO", event_code="TOOL-010"),
            Event(event_id="LOG-028", event_ts=base_dt-timedelta(hours=16),            event_source="POWER",   equipment_id="E5003", factory_id="F005", severity="WARN", event_code="PWR-007"),
            # F006 Hsinchu
            Event(event_id="LOG-029", event_ts=base_dt-timedelta(hours=18),            event_source="NETWORK", equipment_id="E6002", factory_id="F006", severity="INFO", event_code="NET-009"),
            Event(event_id="LOG-030", event_ts=base_dt-timedelta(hours=17),            event_source="TOOL",    equipment_id="E6001", factory_id="F006", severity="WARN", event_code="LITHO-003"),
            Event(event_id="LOG-031", event_ts=base_dt-timedelta(hours=20),            event_source="POWER",   equipment_id="E6003", factory_id="F006", severity="INFO", event_code="PWR-008"),
        ]
        db.add_all(logs)
        await db.flush()

        # ── 6. 장비 의존관계 — KG 구성용
        #    dependency_type: CONNECTED_TO / DEPENDS_ON / POWERED_BY / UPSTREAM_OF / DOWNSTREAM_OF
        deps = [
            # F001 — Cheonan
            Dependency(dependency_id="DEP-001", from_equipment_id="E1001", to_equipment_id="E1002", dependency_type="CONNECTED_TO",  link_type="LOGICAL",  direction="UNI", confidence=0.95, source="CMDB"),
            Dependency(dependency_id="DEP-002", from_equipment_id="E1007", to_equipment_id="E1005", dependency_type="CONNECTED_TO",  link_type="LOGICAL",  direction="UNI", confidence=0.93, source="CMDB"),
            Dependency(dependency_id="DEP-003", from_equipment_id="E1005", to_equipment_id="E1002", dependency_type="UPSTREAM_OF",   link_type="PHYSICAL", direction="UNI", confidence=0.90, source="CMDB"),
            Dependency(dependency_id="DEP-004", from_equipment_id="E1003", to_equipment_id="E1001", dependency_type="POWERED_BY",    link_type="PHYSICAL", direction="UNI", confidence=0.99, source="CMDB"),
            Dependency(dependency_id="DEP-005", from_equipment_id="E1003", to_equipment_id="E1007", dependency_type="POWERED_BY",    link_type="PHYSICAL", direction="UNI", confidence=0.99, source="CMDB"),
            Dependency(dependency_id="DEP-006", from_equipment_id="E1001", to_equipment_id="E1004", dependency_type="DOWNSTREAM_OF", link_type="LOGICAL",  direction="UNI", confidence=0.88, source="CMDB"),
            Dependency(dependency_id="DEP-007", from_equipment_id="E1006", to_equipment_id="E1004", dependency_type="POWERED_BY",    link_type="PHYSICAL", direction="UNI", confidence=0.95, source="CMDB"),
            # F002 — Icheon
            Dependency(dependency_id="DEP-008", from_equipment_id="E2001", to_equipment_id="E2002", dependency_type="CONNECTED_TO",  link_type="LOGICAL",  direction="UNI", confidence=0.95, source="CMDB"),
            Dependency(dependency_id="DEP-009", from_equipment_id="E2003", to_equipment_id="E2002", dependency_type="CONNECTED_TO",  link_type="LOGICAL",  direction="UNI", confidence=0.95, source="CMDB"),
            Dependency(dependency_id="DEP-010", from_equipment_id="E2006", to_equipment_id="E2005", dependency_type="CONNECTED_TO",  link_type="LOGICAL",  direction="UNI", confidence=0.92, source="CMDB"),
            Dependency(dependency_id="DEP-011", from_equipment_id="E2004", to_equipment_id="E2001", dependency_type="POWERED_BY",    link_type="PHYSICAL", direction="UNI", confidence=0.99, source="CMDB"),
            Dependency(dependency_id="DEP-012", from_equipment_id="E2004", to_equipment_id="E2003", dependency_type="POWERED_BY",    link_type="PHYSICAL", direction="UNI", confidence=0.99, source="CMDB"),
            # F003 — Austin
            Dependency(dependency_id="DEP-013", from_equipment_id="E3001", to_equipment_id="E3002", dependency_type="CONNECTED_TO",  link_type="LOGICAL",  direction="UNI", confidence=0.95, source="CMDB"),
            Dependency(dependency_id="DEP-014", from_equipment_id="E3004", to_equipment_id="E3002", dependency_type="CONNECTED_TO",  link_type="LOGICAL",  direction="UNI", confidence=0.93, source="CMDB"),
            Dependency(dependency_id="DEP-015", from_equipment_id="E3003", to_equipment_id="E3001", dependency_type="POWERED_BY",    link_type="PHYSICAL", direction="UNI", confidence=0.99, source="CMDB"),
            Dependency(dependency_id="DEP-016", from_equipment_id="E3003", to_equipment_id="E3004", dependency_type="POWERED_BY",    link_type="PHYSICAL", direction="UNI", confidence=0.99, source="CMDB"),
            # F004 — Daejeon
            Dependency(dependency_id="DEP-017", from_equipment_id="E4001", to_equipment_id="E4002", dependency_type="CONNECTED_TO",  link_type="LOGICAL",  direction="UNI", confidence=0.95, source="CMDB"),
            Dependency(dependency_id="DEP-018", from_equipment_id="E4003", to_equipment_id="E4001", dependency_type="POWERED_BY",    link_type="PHYSICAL", direction="UNI", confidence=0.99, source="CMDB"),
            # F005 — Dresden
            Dependency(dependency_id="DEP-019", from_equipment_id="E5001", to_equipment_id="E5002", dependency_type="CONNECTED_TO",  link_type="LOGICAL",  direction="UNI", confidence=0.95, source="CMDB"),
            Dependency(dependency_id="DEP-020", from_equipment_id="E5003", to_equipment_id="E5001", dependency_type="POWERED_BY",    link_type="PHYSICAL", direction="UNI", confidence=0.99, source="CMDB"),
            # F006 — Hsinchu
            Dependency(dependency_id="DEP-021", from_equipment_id="E6001", to_equipment_id="E6002", dependency_type="CONNECTED_TO",  link_type="LOGICAL",  direction="UNI", confidence=0.95, source="CMDB"),
            Dependency(dependency_id="DEP-022", from_equipment_id="E6003", to_equipment_id="E6001", dependency_type="POWERED_BY",    link_type="PHYSICAL", direction="UNI", confidence=0.99, source="CMDB"),
        ]
        db.add_all(deps)
        await db.commit()

        print(
            f"✅ 샘플 데이터 삽입 완료\n"
            f"   공장 {len(factories)}개 | 장비 {len(equipment_data)}개 | "
            f"변경이력 {len(changes)}건 | 티켓 {len(tickets)}건 | "
            f"로그 {len(logs)}건 | 의존관계 {len(deps)}건"
        )


async def main():
    await create_tables()
    await insert_sample_data()
    await async_engine.dispose()
    print("\n✅ DB 초기화 완료. 이제 서버를 시작하세요:")
    print("   python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload")


if __name__ == "__main__":
    asyncio.run(main())
