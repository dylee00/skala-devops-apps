# api/rag/vectorstore.py
# FAISS 벡터스토어 관리 — 경량 임베딩 모델 기본

import os
import asyncio
import logging
import unicodedata
from functools import lru_cache
from typing import Optional, List, Dict, Any

from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

logger = logging.getLogger("rag.vectorstore")

FAISS_ROOT      = os.getenv("FAISS_ROOT", "faiss_db")
FAISS_INDEX_NAME = "aiops_knowledge"
EMBED_MODEL     = os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
EMBED_MODEL_MARKER = "embed_model.txt"

# 전역 캐시
_VECTORSTORE_CACHE: Dict[str, FAISS] = {}


# ── 임베딩 로드 (lru_cache — 최초 1회만 모델 적재) ─────────────────────────────
@lru_cache(maxsize=1)
def _load_embeddings() -> HuggingFaceEmbeddings:
    logger.info("임베딩 모델 로딩 중... (%s)", EMBED_MODEL)
    emb = HuggingFaceEmbeddings(
        model_name=EMBED_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )
    logger.info("임베딩 모델 로딩 완료")
    return emb


def get_embeddings() -> HuggingFaceEmbeddings:
    return _load_embeddings()


# ── BGE prefix 유틸 ──────────────────────────────────────────────────────────
def _add_passage_prefix(docs: List[Document]) -> List[Document]:
    """BGE 계열 모델이면 인덱싱 prefix를 붙인다."""
    if "bge" not in EMBED_MODEL.lower():
        return docs
    return [
        Document(
            page_content="passage: " + unicodedata.normalize("NFC", doc.page_content),
            metadata=doc.metadata,
        )
        for doc in docs
    ]


def _query_prefix(query: str) -> str:
    """BGE 계열 모델이면 검색 prefix를 붙인다."""
    normalized = unicodedata.normalize("NFC", query)
    if "bge" not in EMBED_MODEL.lower():
        return normalized
    return "query: " + normalized


# ── 청킹 & 저장 ──────────────────────────────────────────────────────────────
def _build_and_save(docs: List[Document], save_dir: str) -> FAISS:
    os.makedirs(save_dir, exist_ok=True)

    # 로컬 소형 모델 최적화: chunk_size 150 / overlap 20
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=150,
        chunk_overlap=20,
        separators=["\n\n", "\n", ".", "。", " "],
    )
    chunks = splitter.split_documents(docs)
    logger.info("FAISS 청킹 완료: %d chunks from %d docs", len(chunks), len(docs))

    # passage prefix 부착 후 임베딩
    prefixed = _add_passage_prefix(chunks)
    emb = get_embeddings()
    vs = FAISS.from_documents(prefixed, emb)
    vs.save_local(save_dir)
    with open(os.path.join(save_dir, EMBED_MODEL_MARKER), "w", encoding="utf-8") as fp:
        fp.write(EMBED_MODEL)
    logger.info("FAISS 저장: %s", save_dir)
    return vs


def _load(save_dir: str) -> FAISS:
    emb = get_embeddings()
    return FAISS.load_local(save_dir, emb, allow_dangerous_deserialization=True)


def _save_dir(index_name: str) -> str:
    return os.path.join(FAISS_ROOT, index_name)


def _read_embed_model_marker(save_dir: str) -> Optional[str]:
    marker_path = os.path.join(save_dir, EMBED_MODEL_MARKER)
    if not os.path.exists(marker_path):
        return None
    try:
        with open(marker_path, "r", encoding="utf-8") as fp:
            return fp.read().strip() or None
    except Exception:
        return None


def index_matches_current_model() -> bool:
    save_dir = _save_dir(FAISS_INDEX_NAME)
    if not os.path.exists(os.path.join(save_dir, "index.faiss")):
        return False
    stored_model = _read_embed_model_marker(save_dir)
    return stored_model == EMBED_MODEL


# ── 인덱스 빌드 (비동기 래퍼) ────────────────────────────────────────────────
async def build_knowledge_vectorstore(
    equipment_rows: List[Dict],
    log_rows: List[Dict],
    ticket_rows: List[Dict],
    change_rows: List[Dict],
    force: bool = False,
) -> FAISS:
    """DB 데이터를 Document로 변환 후 FAISS 인덱스 생성."""
    save_dir = _save_dir(FAISS_INDEX_NAME)

    if not force and FAISS_INDEX_NAME in _VECTORSTORE_CACHE:
        return _VECTORSTORE_CACHE[FAISS_INDEX_NAME]
    if not force and os.path.exists(os.path.join(save_dir, "index.faiss")):
        if not index_matches_current_model():
            logger.warning(
                "기존 FAISS 인덱스 임베딩 모델이 현재 설정과 다릅니다. 재생성이 필요합니다. "
                "(stored=%s, current=%s)",
                _read_embed_model_marker(save_dir),
                EMBED_MODEL,
            )
        else:
            vs = await asyncio.to_thread(_load, save_dir)
            _VECTORSTORE_CACHE[FAISS_INDEX_NAME] = vs
            return vs

    docs: List[Document] = []

    # 1) 장비 지식
    for eq in equipment_rows:
        text = (
            f"[장비] {eq.get('equipment_id')} - {eq.get('name', '')} "
            f"(벤더: {eq.get('vendor', '')}, 모델: {eq.get('model', '')}, "
            f"유형: {eq.get('equipment_type', '')}, 공장: {eq.get('factory_id', '')}, "
            f"라인: {eq.get('line_id', '')}, 중요도: {eq.get('criticality', '')}, "
            f"상태: {eq.get('status', '')}, 가동률: {eq.get('uptime', '')}%)"
        )
        docs.append(Document(
            page_content=text,
            metadata={"type": "equipment", "id": eq.get("equipment_id"), "factory": eq.get("factory_id")}
        ))

    # 2) 이벤트 (CRIT/WARN 위주)
    for log in log_rows:
        if log.get("severity") in ("CRIT", "WARN"):
            text = (
                f"[이벤트] {log.get('event_id')} | 시각: {log.get('event_ts')} | "
                f"장비: {log.get('equipment_id')} | 심각도: {log.get('severity')} | "
                f"메시지: {log.get('message', '')}"
            )
            docs.append(Document(
                page_content=text,
                metadata={"type": "event", "id": log.get("event_id"),
                          "severity": log.get("severity"),
                          "equipment_id": log.get("equipment_id")}
            ))

    # 3) 티켓
    for tk in ticket_rows:
        text = (
            f"[티켓] {tk.get('ticket_id')} | 제목: {tk.get('title', '')} | "
            f"심각도: {tk.get('severity')} | 상태: {tk.get('status')} | "
            f"담당: {tk.get('owner_team', '')} | 장비: {tk.get('equipment_id', '')} | "
            f"내용: {tk.get('description', '')}"
        )
        docs.append(Document(
            page_content=text,
            metadata={"type": "ticket", "id": tk.get("ticket_id"),
                      "equipment_id": tk.get("equipment_id")}
        ))

    # 4) 변경이력
    for ch in change_rows:
        text = (
            f"[변경작업] {ch.get('change_id')} | 유형: {ch.get('change_type')} | "
            f"대상 장비: {ch.get('target_equipment_id', '')} | "
            f"일시: {ch.get('date')} | 작업자: {ch.get('changed_by', '')} | "
            f"내용: {ch.get('summary', '')}"
        )
        docs.append(Document(
            page_content=text,
            metadata={"type": "change", "id": ch.get("change_id"),
                      "equipment_id": ch.get("target_equipment_id")}
        ))

    # 5) AIOps 도메인 지식
    domain_knowledge = [
        Document(
            page_content=(
                "[장애유형: 하드웨어] EUV 노광기 레이저 소스 출력 이상은 레이저 튜브 노후화, "
                "냉각수 온도 이상, 광학계 오염으로 발생한다. "
                "담당팀: 설비기술/유지보수. 체크리스트: 레이저 출력 로그 확인, 냉각수 온도 점검, "
                "광학계 클리닝 여부 확인, 부품 교체 이력 조회."
            ),
            metadata={"type": "domain", "category": "HARDWARE"}
        ),
        Document(
            page_content=(
                "[장애유형: 네트워크] 공장 네트워크 스위치 포트 다운은 펌웨어 버그, "
                "케이블 손상, 과부하, 전원 이상으로 발생한다. "
                "담당팀: 네트워크팀/인프라. 체크리스트: 포트 상태 확인, 케이블 교체, "
                "펌웨어 버전 확인, 재부팅 시도."
            ),
            metadata={"type": "domain", "category": "NETWORK"}
        ),
        Document(
            page_content=(
                "[장애유형: 소프트웨어] 레시피 변경 후 공정 이상은 레시피 파라미터 오류, "
                "MES 동기화 실패, 설비 펌웨어 미호환으로 발생한다. "
                "담당팀: IT/자동화. 체크리스트: 레시피 변경 이력 조회, 이전 버전 롤백 검토, "
                "MES 로그 확인, 설비 펌웨어 버전 확인."
            ),
            metadata={"type": "domain", "category": "SOFTWARE"}
        ),
        Document(
            page_content=(
                "[장애유형: 전력/환경] 전압강하 또는 순간 정전은 전력 공급 불안정, "
                "UPS 배터리 방전, 고부하 장비 동시 가동으로 발생한다. "
                "담당팀: 유틸리티/시설. 체크리스트: 전력 모니터링 로그 확인, UPS 상태 점검, "
                "정전 이력 조회, 전력 부하 분산 검토."
            ),
            metadata={"type": "domain", "category": "POWER"}
        ),
        Document(
            page_content=(
                "[장애유형: CMP/식각 공정] CMP 슬러리 농도 이상, 패드 마모, 식각 균일도 저하는 "
                "소모품 교체 주기 초과, 공정 파라미터 드리프트로 발생한다. "
                "담당팀: 설비기술. 체크리스트: 슬러리 농도 측정, 패드 마모도 확인, "
                "공정 파라미터 추세 분석, PM 이력 조회."
            ),
            metadata={"type": "domain", "category": "HARDWARE"}
        ),
        Document(
            page_content=(
                "[장애유형: 계측장비] KLA 계측장비 캘리브레이션 실패는 광원 열화, "
                "환경 진동, 교정 주기 초과로 발생한다. "
                "담당팀: 설비기술. 체크리스트: 캘리브레이션 이력 확인, 환경 진동 측정, "
                "광원 상태 점검, 제조사 원격 지원 요청."
            ),
            metadata={"type": "domain", "category": "HARDWARE"}
        ),
    ]
    docs.extend(domain_knowledge)

    vs = await asyncio.to_thread(_build_and_save, docs, save_dir)
    _VECTORSTORE_CACHE[FAISS_INDEX_NAME] = vs
    logger.info("FAISS 인덱스 완료: %d 문서", len(docs))
    return vs


# ── 유사도 검색 ──────────────────────────────────────────────────────────────
async def similarity_search(
    question: str,
    k: int = 5,
    equipment_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """BGE query prefix를 붙여 벡터 유사도 검색."""
    save_dir = _save_dir(FAISS_INDEX_NAME)
    vs = _VECTORSTORE_CACHE.get(FAISS_INDEX_NAME)
    if vs is None:
        if os.path.exists(os.path.join(save_dir, "index.faiss")):
            if not index_matches_current_model():
                logger.warning(
                    "현재 임베딩 모델과 FAISS 인덱스가 맞지 않아 검색을 건너뜁니다. "
                    "(stored=%s, current=%s)",
                    _read_embed_model_marker(save_dir),
                    EMBED_MODEL,
                )
                return []
            vs = await asyncio.to_thread(_load, save_dir)
            _VECTORSTORE_CACHE[FAISS_INDEX_NAME] = vs
        else:
            return []

    prefixed_question = _query_prefix(question)
    pairs = await asyncio.to_thread(
        lambda: vs.similarity_search_with_score(prefixed_question, k=k * 2)
    )

    results = []
    for doc, score in pairs[:k]:
        # 저장된 "passage: " prefix 제거 후 반환
        content = doc.page_content
        if content.startswith("passage: "):
            content = content[9:]
        results.append({
            "content": content[:300],
            "metadata": doc.metadata,
            "score": float(score),
        })
    return results


def is_indexed() -> bool:
    save_dir = _save_dir(FAISS_INDEX_NAME)
    return os.path.exists(os.path.join(save_dir, "index.faiss"))
