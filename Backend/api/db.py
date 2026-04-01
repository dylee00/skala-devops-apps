# api/db.py
# MySQL 비동기 DB 설정 — 읽기 전용 (after_migration 스키마)
#
# 쓰기 차단 이중 보호:
#   1) MySQL 세션 레벨: SET SESSION TRANSACTION READ ONLY (지원 버전이면 활성화)
#   2) SQLAlchemy 레벨: before_cursor_execute 에서 DML/DDL SQL 키워드 차단
#      → text() 원시 SQL 포함 모든 쓰기 시도를 PermissionError 로 차단

import os
import logging
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, AsyncAttrs
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy import event

logger = logging.getLogger("aiops.db")

DB_URL = os.getenv(
    "DB_URL",
    "mysql+aiomysql://skala:SqlDba-1@168.107.31.132:3306/after_migration?charset=utf8mb4",
)

Base = declarative_base(cls=AsyncAttrs)

async_engine = create_async_engine(
    DB_URL,
    echo=False,
    future=True,
    pool_pre_ping=True,     # 연결 유효성 사전 확인
    pool_size=5,
    max_overflow=10,
    pool_recycle=1800,      # 30분마다 연결 갱신 (MySQL "gone away" 방지)
    pool_timeout=30,
    connect_args={
        "connect_timeout": 10,
        "charset": "utf8mb4",
    },
)

# MySQL에서 차단할 쓰기 SQL 키워드
_WRITE_KEYWORDS = (
    "INSERT", "UPDATE", "DELETE", "REPLACE",
    "DROP", "CREATE", "ALTER", "TRUNCATE", "RENAME",
)


# ── 세션 초기화 — 타임존 KST + 읽기 전용 ────────────────────
@event.listens_for(async_engine.sync_engine, "connect")
def _init_session(dbapi_conn, connection_record):
    """
    신규 DB 연결 시 세션 초기화:
      1) 타임존을 KST(+09:00)로 설정 → TIMESTAMP 조회 결과가 한국 시각으로 반환
      2) 세션을 READ ONLY 모드로 설정 (쓰기 2중 보호 ①)
    """
    cursor = dbapi_conn.cursor()

    # ① 타임존 설정 (KST = UTC+9)
    try:
        cursor.execute("SET time_zone = '+09:00'")
        logger.debug("MySQL 세션 타임존 KST(+09:00) 설정 완료")
    except Exception as e:
        logger.warning("MySQL 세션 타임존 설정 실패: %s", e)

    # ② 읽기 전용 설정
    for cmd in (
        "SET SESSION TRANSACTION READ ONLY",          # MySQL 5.6.5+
        "SET @@SESSION.tx_read_only = 1",             # MySQL 5.5 compat
    ):
        try:
            cursor.execute(cmd)
            logger.debug("MySQL 세션 READ ONLY 설정: %s", cmd)
            break
        except Exception:
            continue

    cursor.close()


# ── 읽기 전용 보호 ② — SQLAlchemy cursor 레벨 전체 SQL 차단 ────
@event.listens_for(async_engine.sync_engine, "before_cursor_execute")
def _block_writes(conn, cursor, statement, parameters, context, executemany):
    """
    MySQL 드라이버에 전달되는 모든 SQL을 검사하여 쓰기 작업을 원천 차단.
    ORM INSERT/UPDATE/DELETE 뿐 아니라 text() 원시 SQL도 포함.
    """
    stmt_upper = statement.upper().lstrip()
    for kw in _WRITE_KEYWORDS:
        if stmt_upper.startswith(kw):
            raise PermissionError(
                f"[DB 읽기 전용 모드] '{kw}' 작업이 차단되었습니다. "
                "이 애플리케이션은 DB 조회만 허용됩니다."
            )


AsyncSessionLocal = sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,    # flush 자동 실행 비활성화
    autocommit=False,
)


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
