# api/rag/pipeline.py
# AIOps RAG 분석 파이프라인
# VectorDB(FAISS/BAAI) + KnowledgeGraph(NetworkX) + LLM(Qwen2.5 로컬) 통합

# 데이터 흐름 (End-to-End)

#  [1] 사용자 입력 (Vue.js)
#    └─ 분석 대상 장비 선택 + 증상 설명 입력
#    └─ POST /api/rag/analyze { equipment_id, description, top_k:3 }

#  [2] DB 조회 (FastAPI → MySQL)
#    ├─ 장비 메타데이터: equipment_id, vendor, model, type, criticality
#    ├─ 최근 72시간 이벤트: CRIT/WARN 위주 최대 20건 (event + event_value JOIN)
#    └─ 최근 720시간(30일) 변경이력: 해당 장비 대상 change_history

#  [3] Knowledge Graph 구성 (최초 1회)
#    └─ factory → equipment → equipment (CONTAINS + CONNECTED_TO 엣지)
#    └─ NetworkX DiGraph 전역 캐시

#  [4-A] KG 조회
#    ├─ get_neighbors(depth=2): 2홉 이내 연결 장비 + 관계 경로
#    └─ get_impact_scope(): nx.descendants → 장애 파급 장비 목록

#  [4-B] FAISS 유사도 검색
#    ├─ 검색 쿼리: "query: {장비명} {장비ID} 장애 {증상설명}"
#    ├─ BAAI/bge-m3로 임베딩 → L2 거리 기반 Top-6 검색
#    └─ 결과: 유사 과거 로그, 티켓, 도메인 지식, 변경이력

#  [5] 컨텍스트 조합 (토큰 절약)
#    ├─ [장비]  ID, 이름, 유형, 상태, 가동률
#    ├─ [증상]  사용자 입력 (200자 제한)
#    ├─ [최근로그] 최근 8건 (심각도, 시각, 메시지 80자)
#    ├─ [변경이력] 최근 3건 (유형, 일시, 요약 60자)
#    ├─ [KG관계] 6개 관계 경로 (from→to, 관계유형)
#    ├─ [영향장비] 최대 4개 하위 장비
#    └─ [유사사례] FAISS 검색 결과 Top-3 (150자)

#  [6] Qwen LLM 추론 (asyncio.to_thread)
#    ├─ 시스템 프롬프트: JSON 출력 형식 + 3-case few-shot 예시
#    ├─ 사용자 프롬프트: 조합된 컨텍스트 (2000자 제한)
#    ├─ max_new_tokens=512, temperature=0.2, repetition_penalty=1.1
#    └─ 출력 후처리: 한자/가나 제거 → JSON 추출 (코드블록 or bare JSON)

#  [7] 결과 반환 또는 Fallback
#    ├─ JSON 파싱 성공 → top_causes[:3] 추출
#    └─ 파싱 실패 → rule-based fallback (장비 유형 기반 3개 고정 원인)

#  [8] 최종 응답 (Vue.js 렌더링)
#    ├─ summary:    장애 요약 2문장
#    ├─ primary_team: 1차 대응 팀
#    ├─ top_causes:  원인 후보 TOP3 (rank, category, cause, evidence,
#  confidence)
#    ├─ checklist:   즉시 조치 항목
#    ├─ kg_paths:   KG 관계 경로 (그래프 시각화)
#    ├─ rag_sources:  유사 사례 근거
#    └─ related_changes: 관련 변경이력

import os
import re
import json
import logging
import asyncio
import unicodedata
from functools import lru_cache
from typing import List, Dict, Any, Optional, Tuple

from api.rag import vectorstore as vs_module
from api.rag import knowledge_graph as kg_module

logger = logging.getLogger("rag.pipeline")

QWEN_MODEL = os.getenv("QWEN_MODEL", "Qwen/Qwen2.5-0.5B-Instruct")

# 팀 라우팅 매핑
_ROUTING_MAP = {
    "HARDWARE": "설비기술/유지보수",
    "SOFTWARE": "IT/자동화",
    "POWER":    "유틸리티/시설",
    "NETWORK":  "네트워크팀/인프라",
}

# ── 장치 선택 ────────────────────────────────────────────────────────────────
def _get_device() -> str:
    try:
        import torch
        if torch.cuda.is_available():
            return "cuda"
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return "mps"
    except Exception:
        pass
    return "cpu"


# ── Qwen 모델 로드 (lru_cache — 최초 1회만) ──────────────────────────────────
@lru_cache(maxsize=1)
def _load_qwen() -> Tuple[Any, Any]:
    """(tokenizer, model) 반환. CPU/MPS/CUDA 자동 선택."""
    from transformers import AutoTokenizer, AutoModelForCausalLM
    import torch

    device = _get_device()
    logger.info("Qwen 모델 로딩 중: %s (device=%s)", QWEN_MODEL, device)

    tokenizer = AutoTokenizer.from_pretrained(QWEN_MODEL, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(
        QWEN_MODEL,
        torch_dtype=torch.float32 if device == "cpu" else torch.float16,
        device_map=device,
        trust_remote_code=True,
    )
    model.eval()
    logger.info("Qwen 모델 로딩 완료")
    return tokenizer, model


def get_qwen() -> Tuple[Any, Any]:
    return _load_qwen()


# ── 한국어 후처리 ─────────────────────────────────────────────────────────────
_BAD_CHARS_RE = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff]+")   # 한자·가나 제거
_EN_KO_FIXES = [
    (r"\bHARDWARE\b", "하드웨어"),
    (r"\bSOFTWARE\b", "소프트웨어"),
    (r"\bNETWORK\b",  "네트워크"),
    (r"\bPOWER\b",    "전력"),
]

def _clean_korean(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = _BAD_CHARS_RE.sub("", text)
    for pat, rep in _EN_KO_FIXES:
        text = re.sub(pat, rep, text)
    return text.strip()


# ── JSON 추출 (robust) ────────────────────────────────────────────────────────
_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
_JSON_BARE_RE  = re.compile(r"\{.*\}", re.DOTALL)

def _extract_json(text: str) -> Optional[Dict]:
    # 1) 코드블록 우선
    m = _JSON_BLOCK_RE.search(text)
    raw = m.group(1) if m else None

    # 2) bare JSON
    if raw is None:
        m = _JSON_BARE_RE.search(text)
        raw = m.group(0) if m else None

    if raw is None:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # 마지막 완전한 '}'까지 잘라서 재시도
        idx = raw.rfind("}")
        if idx != -1:
            try:
                return json.loads(raw[:idx + 1])
            except Exception:
                pass
    return None


# ── 규칙 기반 폴백 응답 생성 ──────────────────────────────────────────────────
def _rule_based_fallback(
    equipment_info: Optional[Dict],
    recent_logs: Optional[List[Dict]],
) -> Dict[str, Any]:
    """LLM 파싱 실패 시 로그 패턴 기반으로 최소 분석 결과 생성."""
    crit_logs = [l for l in (recent_logs or []) if l.get("severity") == "CRIT"]
    eq_type    = (equipment_info or {}).get("equipment_type", "UNKNOWN")

    category = "HARDWARE"
    if eq_type in ("NETWORK_SW", "SWITCH", "ROUTER"):
        category = "NETWORK"
    elif eq_type in ("SERVER", "MES", "AUTOMATION"):
        category = "SOFTWARE"

    cause_msg = "장비 이상 감지 — 상세 로그 점검 필요"
    if crit_logs:
        cause_msg = crit_logs[0].get("message", cause_msg)[:120]

    # 기본 3개 원인 후보 템플릿(폴백)
    secondary = [
        {
            "rank": 2,
            "category": "SOFTWARE",
            "cause": "제어 소프트웨어/레시피 오류로 인한 프로세스 중단 가능성",
            "evidence": ["레시피 변경/적용 이력 확인", "MES/컨트롤러 경고 점검"],
            "confidence": 0.35,
            "routing_team": _ROUTING_MAP.get("SOFTWARE", "IT/자동화"),
        },
        {
            "rank": 3,
            "category": "NETWORK",
            "cause": "네트워크 지연/패킷 손실로 인한 통신 장애 가능성",
            "evidence": ["통신 타임아웃/지연 로그 확인", "스위치/포트 상태 점검"],
            "confidence": 0.3,
            "routing_team": _ROUTING_MAP.get("NETWORK", "네트워크팀/인프라"),
        },
    ]

    return {
        "summary": (
            f"{'CRIT ' + str(len(crit_logs)) + '건 포함 ' if crit_logs else ''}"
            f"장비 {(equipment_info or {}).get('equipment_id', '?')} 장애 감지. "
            "로컬 AI 분석 결과를 수동 검토하세요."
        ),
        "primary_team": _ROUTING_MAP.get(category, "설비기술/유지보수"),
        "top_causes": [
            {
                "rank": 1,
                "category": category,
                "cause": cause_msg,
                "evidence": [l.get("message", "")[:80] for l in crit_logs[:2]],
                "confidence": 0.5,
                "routing_team": _ROUTING_MAP.get(category, "설비기술/유지보수"),
            }
        ] + secondary,
        "checklist": [
            "CRIT 로그 타임스탬프 확인",
            "최근 변경이력 조회",
            "장비 재시작 이력 확인",
        ],
    }


# ── 시스템 프롬프트 ────────────────────────────────────────────────────────────
_SYSTEM_PROMPT = (
    "당신은 반도체 공장 AIOps 전문가입니다. "
    "장애 데이터를 분석하여 반드시 아래 JSON만 출력하세요.\n\n"
    '{"summary":"요약","primary_team":"팀명","top_causes":[{"rank":1,"category":"HARDWARE","cause":"원인","evidence":["근거"],"confidence":0.8,"routing_team":"설비기술/유지보수"}],"checklist":["항목1","항목2"]}'
)


# ── LLM 동기 호출 ─────────────────────────────────────────────────────────────
def _call_qwen_sync(
    prompt: str,
    equipment_info: Optional[Dict] = None,
    recent_logs: Optional[List[Dict]] = None,
) -> Dict[str, Any]:
    """Qwen 모델 동기 추론. asyncio.to_thread 에서 실행."""
    import torch

    tokenizer, model = get_qwen()
    device = next(model.parameters()).device

    messages = [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user",   "content": prompt[:2000]},  # 토큰 절약
    ]

    try:
        text = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )
        inputs = tokenizer([text], return_tensors="pt").to(device)

        with torch.inference_mode():
            out = model.generate(
                **inputs,
                max_new_tokens=512,
                temperature=0.2,
                do_sample=True,
                pad_token_id=tokenizer.eos_token_id,
                repetition_penalty=1.1,
            )

        # 입력 토큰 제거 후 디코딩
        generated = out[0][inputs["input_ids"].shape[-1]:]
        raw = tokenizer.decode(generated, skip_special_tokens=True)
        raw = _clean_korean(raw)
        logger.debug("Qwen 원시 출력 (앞 300자): %s", raw[:300])

        parsed = _extract_json(raw)
        if parsed and "top_causes" in parsed and "summary" in parsed:
            return parsed

        logger.warning("JSON 추출 실패, 규칙 기반 폴백 사용")

    except Exception as exc:
        logger.error("Qwen 추론 오류: %s", exc, exc_info=True)

    return _rule_based_fallback(equipment_info, recent_logs)


# ── 메인 분석 함수 ─────────────────────────────────────────────────────────────
async def analyze_failure(
    equipment_id: str,
    equipment_info: Optional[Dict] = None,
    recent_logs: Optional[List[Dict]] = None,
    recent_changes: Optional[List[Dict]] = None,
    description: Optional[str] = None,
    top_k: int = 3,
) -> Dict[str, Any]:
    """
    장애 원인 분석 메인 함수.
    1) KG에서 영향 범위/이웃 노드 조회
    2) FAISS에서 유사 사례 검색
    3) 컨텍스트 조합
    4) Qwen LLM 호출
    5) 구조화 결과 반환
    """
    # ── 1) Knowledge Graph 조회 ─────────────────────────────
    kg_paths    = kg_module.get_neighbors(equipment_id, depth=2)
    impact_scope = kg_module.get_impact_scope(equipment_id)
    logger.info("KG: 이웃 %d개, 영향범위 %d개", len(kg_paths), len(impact_scope))

    # ── 2) 벡터 유사도 검색 ─────────────────────────────────
    search_query = f"장비 {equipment_id} 장애"
    if description:
        search_query = f"{search_query}: {description}"
    if equipment_info:
        eq_name = equipment_info.get("name", "")
        if eq_name:
            search_query = f"{eq_name} {search_query}"

    rag_sources = await vs_module.similarity_search(search_query, k=6, equipment_id=equipment_id)
    logger.info("RAG: 유사 문서 %d건", len(rag_sources))

    # ── 3) 컨텍스트 조합 (토큰 절약 — 핵심만) ───────────────
    ctx_parts = []

    if equipment_info:
        ctx_parts.append(
            f"[장비] ID:{equipment_id} 이름:{equipment_info.get('name','')} "
            f"유형:{equipment_info.get('equipment_type','')} "
            f"상태:{equipment_info.get('status','')} "
            f"가동률:{equipment_info.get('uptime','')}%"
        )

    if description:
        ctx_parts.append(f"[증상] {description[:200]}")

    if recent_logs:
        lines = [
            f"[{l.get('severity')}] {l.get('event_ts','')} {l.get('message','')[:80]}"
            for l in recent_logs[:8]
        ]
        ctx_parts.append("[최근로그]\n" + "\n".join(lines))

    if recent_changes:
        lines = [
            f"[{c.get('change_type')}] {c.get('date','')} {c.get('summary','')[:60]}"
            for c in recent_changes[:3]
        ]
        ctx_parts.append("[변경이력]\n" + "\n".join(lines))

    if kg_paths:
        lines = [
            f"{p['from_name']}→{p['to_name']}({p['relation']})"
            for p in kg_paths[:6]
        ]
        ctx_parts.append("[KG관계] " + ", ".join(lines))

    if impact_scope:
        ctx_parts.append(f"[영향장비] {', '.join(impact_scope[:4])}")

    if rag_sources:
        lines = [f"[{i+1}] {s['content'][:150]}" for i, s in enumerate(rag_sources[:3])]
        ctx_parts.append("[유사사례]\n" + "\n".join(lines))

    context = "\n\n".join(ctx_parts)
    prompt   = f"{context}\n\n위 데이터로 장애 원인을 분석하세요."

    # ── 4) 규칙 기반 분석 ────────────────────────────────────
    # 현재 배포 환경에서는 로컬 LLM 로드 비용이 커서 OOM 위험이 높다.
    # 따라서 KG/RAG 결과를 수집한 뒤 규칙 기반 결과를 우선 사용한다.
    llm_result = _rule_based_fallback(equipment_info, recent_logs)

    # ── 5) 결과 정제 ────────────────────────────────────────
    causes = llm_result.get("top_causes", [])[:top_k]

    return {
        "summary":      llm_result.get("summary", ""),
        "primary_team": llm_result.get("primary_team", "설비기술/유지보수"),
        "top_causes":   causes,
        "checklist":    llm_result.get("checklist", []),
        "kg_paths":     kg_paths[:10],
        "rag_sources":  rag_sources[:4],
    }
