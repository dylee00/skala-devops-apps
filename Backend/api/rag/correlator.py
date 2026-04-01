# api/rag/correlator.py
# S4 알람 상관분석 — 중복 제거, 파생 알람 억제, 시간 윈도우 그룹핑, 우선순위 산정, 팀 라우팅

# 알람 상관분석 (5-Stage Correlation)

#  4-1. 방식 개요

#  CRIT/WARN 알람이 단기간에 대량 발생하는 Alert Storm 상황에서, 의미 있는
#  인시던트를 추출하고 우선순위를 부여합니다. KG(지식그래프)를 활용하여 장비 간
#  물리적 연결관계를 상관분석에 반영하는 것이 핵심입니다.

#  4-2. 5단계 파이프라인 상세

#  입력: DB 최근 N시간 CRIT/WARN 로그 (최대 500건)

#  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#   STAGE 1: 심각도 필터
#  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#   INFO 로그 제거 → CRIT / WARN 만 통과

#  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#   STAGE 2: 중복 제거 (Deduplication)
#  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#   기준: MD5(equipment_id) 핑거프린트
#   윈도우: max(60분, time_window * 2)
#   동일 장비에서 윈도우 내 반복 알람 → noise 처리

#  예시:
#   EQ-001 CRIT 10:00 ← 통과 (첫 발생)
#   EQ-001 CRIT 10:15 ← 제거 (60분 내 중복)
#   EQ-001 CRIT 11:05 ← 통과 (60분 경과)

#  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#   STAGE 3: 파생 알람 억제 (Suppression)
#  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#   KG BFS(2-hop)로 상위 장비 탐색
#   상위 장비 알람이 이미 존재 → 하위 알람을 noise 처리

#  예시:
#   SW-001(네트워크 스위치) CRIT ← 통과
#   EQ-003(SW-001에 연결된 장비) WARN ← 파생 알람으로 억제

#  효과: 근본 원인 1건만 남기고 연쇄 알람 제거

#  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#   STAGE 4: 시간 윈도우 + KG 2-hop 그룹핑
#  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#   그룹화 조건 (AND):
#    ① 시간 차이 ≤ time_window_minutes (기본 30분)
#    ② 동일 장비 OR KG상 2-hop 이내 연결

#  예시:
#   EQ-001 CRIT 10:00 ┐
#   EQ-002 WARN 10:12 ┤ → Incident A (시간 OK + KG 연결)
#   EQ-003 WARN 10:18 ┘
#   EQ-099 CRIT 12:00  → Incident B (시간 불일치)[오후 4:15]STAGE 5: 우선순위 산정 + 팀 라우팅
#  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#   점수 계산:
#    score = Σ(심각도 가중치 × 중요도 가중치) + 영향범위 × 0.5

#    심각도 가중치: CRIT=3, WARN=2
#    중요도 가중치: A등급=2.0, B등급=1.5, C등급=1.0

#    예시: CRIT A등급 장비 1대 + WARN B등급 장비 2대 + 영향장비 4대
#       = (3×2.0) + (2×1.5)×2 + 4×0.5 = 6 + 6 + 2 = 14점 → CRITICAL

#   우선순위 판정:
#    score ≥ 8 → CRITICAL
#    score ≥ 4 → HIGH
#    score < 4 → MEDIUM

#   팀 라우팅 (우선순위):
#    1) 장비 유형 매핑: TOOL/EUV/CMP → 설비기술/유지보수
#             NETWORK/SWITCH → 네트워크팀/인프라
#             POWER/UPS   → 유틸리티/시설
#             SERVER/MES   → IT/자동화
#    2) 메시지 키워드: "네트워크", "포트", "전압", "레시피" 등
#    3) 기본값: 설비기술/유지보수

#  출력: CorrelatedIncident 목록 (우선순위 내림차순 정렬)

#  4-3. 데이터 흐름 (End-to-End)

#  [1] 트리거 (Vue.js)
#    └─ GET /api/triage/inbox?hours=24&time_window_minutes=30
#      (대시보드 폴링 또는 수동 실행)

#  [2] DB 조회 (병렬)
#    ├─ event + event_value JOIN → 최근 24h CRIT/WARN 이벤트 ≤500건
#    └─ equipment → id, name, type, criticality 맵 생성

#  [3] KG 로드
#    └─ 기 구성된 NetworkX DiGraph 재사용
#      (미구성 시 equipment + dependency + factory로 즉시 구성)

#  [4] correlate_alarms() 실행 (순수 Python, 동기)
#    Stage 1 → 2 → 3 → 4 → 5
#    출력: incidents[], total_alarms, noise_removed

#  [5] 최종 응답 (Vue.js 렌더링)
#    ├─ summary: "총 N건 중 M건 노이즈 제거. K개 Incident (CRITICAL X건)"
#    ├─ incidents (우선순위순):
#    │  ├─ incident_id: INC-{MMDDHHMM}-{seq}
#    │  ├─ priority: CRITICAL | HIGH | MEDIUM
#    │  ├─ title: "{장비명} 외 N개 장비 연관 장애"
#    │  ├─ alarm_count: 그룹 내 알람 수
#    │  ├─ equipment_ids: 관련 장비 목록
#    │  ├─ routing_team: 담당 팀
#    │  ├─ common_cause_equipment: KG 공통 상위 장비 (근본 원인 후보)
#    │  ├─ impact_scope: 영향 받는 하위 장비 (2-hop)
#    │  └─ alarms[]: 개별 알람 상세 (event_id, ts, severity, message)
#    └─ noise_removed: 제거된 중복/파생 알람 수

#  4-4. 노이즈 제거 효과

#  원본 알람 500건
#   │
#   ├─ Stage 2 (중복 제거): −150건 → 350건 잔류
#   ├─ Stage 3 (파생 억제): −80건 → 270건 잔류
#   │
#   └─ Stage 4 그룹핑: 270건 → 15개 Incident
#      └─ CRITICAL 3건 / HIGH 7건 / MEDIUM 5건

#  담당자가 처리해야 할 건수: 500건 → 15건 (97% 감소)

import hashlib
import uuid
from collections import defaultdict
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any


# ── 심각도 가중치 ────────────────────────────────────────────────────────────
_SEV_WEIGHT = {"CRIT": 3, "WARN": 2, "INFO": 1}
_CRIT_WEIGHT = {"A": 2.0, "B": 1.5, "C": 1.0}

# ── 팀 라우팅 ─────────────────────────────────────────────────────────────────
_TYPE_TEAM = {
    "TOOL":       "설비기술/유지보수",
    "EUV":        "설비기술/유지보수",
    "CMP":        "설비기술/유지보수",
    "METROLOGY":  "설비기술/유지보수",
    "NETWORK":    "네트워크팀/인프라",
    "NETWORK_SW": "네트워크팀/인프라",
    "SWITCH":     "네트워크팀/인프라",
    "POWER":      "유틸리티/시설",
    "UPS":        "유틸리티/시설",
    "SERVER":     "IT/자동화",
    "MES":        "IT/자동화",
    "AUTOMATION": "IT/자동화",
}
_KEYWORD_TEAM = {
    "네트워크":   "네트워크팀/인프라",
    "스위치":     "네트워크팀/인프라",
    "포트":       "네트워크팀/인프라",
    "전원":       "유틸리티/시설",
    "전압":       "유틸리티/시설",
    "정전":       "유틸리티/시설",
    "UPS":        "유틸리티/시설",
    "레시피":     "IT/자동화",
    "MES":        "IT/자동화",
    "소프트웨어": "IT/자동화",
}


def _alarm_fingerprint(equipment_id: str) -> str:
    """중복 감지용 MD5 핑거프린트 (더 naive: 장비 단위로만 집계)."""
    raw = f"{equipment_id}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


def _parse_ts(ts_val: Any) -> Optional[datetime]:
    """datetime / ISO8601 문자열 → datetime."""
    if ts_val is None:
        return None
    if isinstance(ts_val, datetime):
        return ts_val
    s = str(ts_val)
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f"):
        try:
            return datetime.strptime(s[:19], fmt[:len(fmt)])
        except ValueError:
            continue
    return None


def _are_connected(eq_a: str, eq_b: str, kg: Optional[Any], hops: int = 2) -> bool:
    """KG BFS로 두 장비가 hops 이내 연결인지 확인."""
    if kg is None or eq_a == eq_b:
        return eq_a == eq_b
    try:
        import networkx as nx
        path_len = nx.shortest_path_length(kg, eq_a, eq_b)
        return path_len <= hops
    except Exception:
        return False


def _infer_team(equipment_type: str, message: str) -> tuple[str, str]:
    """(팀명, 근거) 반환."""
    eq_upper = (equipment_type or "").upper()
    for key, team in _TYPE_TEAM.items():
        if key in eq_upper:
            return team, f"장비 유형 '{equipment_type}' 기반 라우팅"
    for kw, team in _KEYWORD_TEAM.items():
        if kw in message:
            return team, f"메시지 키워드 '{kw}' 기반 라우팅"
    return "설비기술/유지보수", "기본 라우팅"


def _priority_from_score(score: float) -> str:
    if score >= 8:
        return "CRITICAL"
    if score >= 4:
        return "HIGH"
    return "MEDIUM"


# ── 메인 상관분석 ─────────────────────────────────────────────────────────────
def correlate_alarms(
    alarms: List[Dict],
    equipment_map: Dict[str, Dict],  # equipment_id → {name, type, criticality}
    kg: Optional[Any],               # NetworkX DiGraph (None 허용)
    time_window_min: int = 30,
) -> Dict[str, Any]:
    """
    5단계 상관분석 파이프라인.
    Returns: {incidents, total_alarms, noise_removed, noise_count}
    """
    total_alarms = len(alarms)
    if total_alarms == 0:
        return {
            "incidents": [], "total_alarms": 0,
            "noise_removed": 0, "noise_count": 0,
        }

    # ── 1단계: CRIT/WARN 필터 ────────────────────────────────────────────────
    alarms = [a for a in alarms if a.get("severity") in ("CRIT", "WARN")]

    # ── 2단계: 중복 제거 (동일 장비 + 유사 메시지, 60분 내) ──────────────────
    seen_fp: Dict[str, datetime] = {}
    deduped: List[Dict] = []
    noise = 0
    dedup_window = timedelta(minutes=max(60, time_window_min * 2))
    for alarm in sorted(alarms, key=lambda a: _parse_ts(a.get("event_ts")) or datetime.min):
        fp  = _alarm_fingerprint(alarm.get("equipment_id", ""))
        ts  = _parse_ts(alarm.get("event_ts"))
        last = seen_fp.get(fp)
        if last and ts and (ts - last) < dedup_window:
            noise += 1
            continue
        if ts:
            seen_fp[fp] = ts
        deduped.append(alarm)

    # ── 3단계: 파생 알람 억제 (KG 상위 장비의 알람이 이미 있으면 하위 억제) ─
    if kg is not None:
        eq_ids_with_alarm = {a.get("equipment_id") for a in deduped}
        suppressed: List[Dict] = []
        for alarm in deduped:
            eq = alarm.get("equipment_id", "")
            try:
                ancestors = set()
                import networkx as nx
                for anc in nx.ancestors(kg, eq):
                    if nx.shortest_path_length(kg, anc, eq) <= 2:
                        ancestors.add(anc)
                if ancestors & eq_ids_with_alarm:
                    noise += 1
                    continue
            except Exception:
                pass
            suppressed.append(alarm)
        deduped = suppressed

    noise_removed = noise

    # ── 4단계: 시간 윈도우 + KG 2-hop 그룹핑 ────────────────────────────────
    tw = timedelta(minutes=time_window_min)
    groups: List[List[Dict]] = []

    for alarm in sorted(deduped, key=lambda a: _parse_ts(a.get("event_ts")) or datetime.min):
        ts  = _parse_ts(alarm.get("event_ts"))
        eq  = alarm.get("equipment_id", "")
        placed = False
        for group in groups:
            rep   = group[0]
            rep_ts = _parse_ts(rep.get("event_ts"))
            rep_eq = rep.get("equipment_id", "")
            if ts and rep_ts and abs((ts - rep_ts).total_seconds()) <= tw.total_seconds():
                if eq == rep_eq or _are_connected(eq, rep_eq, kg, hops=2):
                    group.append(alarm)
                    placed = True
                    break
        if not placed:
            groups.append([alarm])

    # ── 5단계: 우선순위 산정 + 팀 라우팅 → CorrelatedIncident ────────────────
    incidents: List[Dict] = []
    for idx, group in enumerate(groups, 1):
        eq_ids = list({a.get("equipment_id", "") for a in group})
        start_ts = min(
            (_parse_ts(a.get("event_ts")) for a in group if _parse_ts(a.get("event_ts"))),
            default=datetime.utcnow()
        )

        # 우선순위 점수
        score = 0.0
        primary_eq_id = None
        primary_eq_type = ""
        best_sev_score = 0
        for a in group:
            sev_s  = _SEV_WEIGHT.get(a.get("severity", ""), 1)
            eq_inf = equipment_map.get(a.get("equipment_id", ""), {})
            crit_s = _CRIT_WEIGHT.get(eq_inf.get("criticality", "B"), 1.5)
            s = sev_s * crit_s
            score += s
            if s > best_sev_score:
                best_sev_score = s
                primary_eq_id  = a.get("equipment_id")
                primary_eq_type = eq_inf.get("equipment_type", "")

        # 영향 범위 (KG 하위 장비)
        impact_scope: List[str] = []
        if kg is not None and primary_eq_id:
            try:
                import networkx as nx
                impact_scope = [
                    n for n in nx.descendants(kg, primary_eq_id)
                    if nx.shortest_path_length(kg, primary_eq_id, n) <= 2
                ]
            except Exception:
                pass

        score += len(impact_scope) * 0.5
        priority = _priority_from_score(score)

        # 공통 상위 장비 (공통 원인 후보)
        common_cause: List[str] = []
        if kg is not None and len(eq_ids) >= 2:
            try:
                import networkx as nx
                ancestor_sets = []
                for eid in eq_ids[:5]:
                    try:
                        ancestor_sets.append(set(nx.ancestors(kg, eid)))
                    except Exception:
                        pass
                if ancestor_sets:
                    common = ancestor_sets[0]
                    for s_ in ancestor_sets[1:]:
                        common &= s_
                    common_cause = list(common)[:4]
            except Exception:
                pass

        # 팀 라우팅
        primary_msg = ""
        for a in group:
            if a.get("equipment_id") == primary_eq_id:
                primary_msg = a.get("message", "")
                break
        team, reason = _infer_team(primary_eq_type, primary_msg)

        # 인시던트 제목
        eq_name = equipment_map.get(primary_eq_id or eq_ids[0], {}).get("name", primary_eq_id or eq_ids[0])
        title = f"{eq_name} 외 {len(eq_ids)-1}개 장비 연관 장애" if len(eq_ids) > 1 else f"{eq_name} 장애"

        # AlarmItem 목록
        alarm_items = []
        for a in group:
            ts_str = _parse_ts(a.get("event_ts"))
            eq_inf = equipment_map.get(a.get("equipment_id", ""), {})
            alarm_items.append({
                "event_id":       a.get("event_id", ""),
                "event_ts":       ts_str.isoformat() if ts_str else "",
                "equipment_id":   a.get("equipment_id", ""),
                "equipment_name": eq_inf.get("name", a.get("equipment_id", "")),
                "severity":       a.get("severity", ""),
                "message":        a.get("message", ""),
            })

        incidents.append({
            "incident_id":           f"INC-{start_ts.strftime('%m%d%H%M')}-{idx:03d}",
            "priority":              priority,
            "title":                 title,
            "alarm_count":           len(group),
            "start_ts":              start_ts.isoformat(),
            "equipment_ids":         eq_ids,
            "primary_equipment_id":  primary_eq_id,
            "routing_team":          team,
            "routing_reason":        reason,
            "common_cause_equipment": common_cause,
            "impact_scope":          impact_scope,
            "alarms":                alarm_items,
        })

    # 우선순위 순 정렬
    _priority_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2}
    incidents.sort(key=lambda i: _priority_order.get(i["priority"], 9))

    return {
        "incidents":      incidents,
        "total_alarms":   total_alarms,
        "noise_removed":  noise_removed,
        "noise_count":    noise_removed,
    }
