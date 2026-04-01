# api/schemas/rag.py
# RAG 분석 요청/응답 스키마

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class AnalyzeRequest(BaseModel):
    equipment_id: str = Field(..., description="분석 대상 장비 ID")
    description: Optional[str] = Field(None, description="장애 증상 설명 (선택)")
    top_k: int = Field(3, ge=1, le=10, description="원인 후보 수")


class CauseCandidate(BaseModel):
    rank: int
    category: str           # HARDWARE / SOFTWARE / POWER / NETWORK
    cause: str              # 원인 요약
    evidence: List[str]     # 근거 목록
    confidence: float       # 0.0~1.0
    routing_team: str       # 담당팀 (설비기술 / IT / 유틸리티 / 네트워크)


class KgPath(BaseModel):
    from_id: str
    to_id: str
    relation: str
    from_name: Optional[str] = None
    to_name: Optional[str] = None


class AnalyzeResponse(BaseModel):
    equipment_id: str
    equipment_name: Optional[str]
    summary: str                        # 1페이지 브리핑 요약
    top_causes: List[CauseCandidate]    # TOP3 원인 후보
    primary_team: str                   # 1차 라우팅 팀
    checklist: List[str]                # 즉시 체크리스트
    kg_paths: List[KgPath]              # 관련 KG 경로
    related_changes: List[str]          # 관련 변경 이력
    rag_sources: List[Dict[str, Any]]   # RAG 참조 문서


class IngestRequest(BaseModel):
    force: bool = Field(False, description="강제 재인덱싱 여부")


class IngestResponse(BaseModel):
    ok: bool
    indexed_docs: int
    save_dir: str
