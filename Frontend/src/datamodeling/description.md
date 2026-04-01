통신사 네트워크 운영 데이터 구성 → 운영 서비스 AIops

1. 장비/기지국 정보
2. 회선/전송망 정보
3. 알람/로그
4. 장애/티켓
5. 변경장업/작업 이력
6. 고객 서비스 정보(CRM)

각 시스템은 자기 목적에 최적화되어 있어서 같은 사건을 다른 ID로 가지고 있고 담당 조직도 다름

### 장애 발생 시 → pain point

관계자는 해당 장애가 어느 기지국/회선에 몰려있는지, 고객군, 직전 작업이력, 같은 벤더나 SW 버전에서 재발하는 지 알고싶어함

### Solution

### KG(knowledge graph) 사용하도록 데이터 통합 및 모델링

지식 그래프를 사용해서 네트워크 에러 발생시 예상 피해 범위와 변경 작업 이력 등을 확인하고 원인과 함께 해결 방법 제시 

### 구성 요소

### 엔티티(노드)

- **지역/국사**: 어디에 있는지(위치)
- **셀/기지국**: 서비스가 나오는 곳
- **장비**: 실제로 동작하는 하드웨어/소프트웨어(벤더, 버전)
- **회선/링크**: 연결 통로(전송망/백홀)
- **벤더**: 장비 회사
- **서비스**: LTE/5G/VoLTE/기업회선 같은 서비스 종류
- **고객군**: “특정 지역/요금제/단말군/기업고객”처럼 묶음
- **장애/알람/티켓/변경작업**: 시간이 붙은 사건들

### 엣지

- **연결됨**: 물리/논리적으로 이어짐(토폴로지)
- **영향줌**: 장애가 어떤 자산/고객군/서비스에 영향
- **동일벤더/동일버전**: 재발 패턴 찾기
- **동일구간 공유**: 공통 원인 찾기
- **동일시점변경**: “바꾸고 나서 터졌다” 상관관계 후보
- **상관관계**: 통계적으로 함께 움직이는 지표 관계

강점 → 장애 영향, 공통 구간, 재발 패턴에 강함

# 교수님과 진대

### 핵심 아이디어

- 네트워크 통신사의 운영 데이터를 AI로 분석하여 에러 발생 시 원인을 신속하게 찾는 시스템 제안
- 마스터 데이터 통합 모델링 후 지식 그래프(knowledge graph)를 생성하여 AI가 이해하기 쉽게 구성

### 비즈니스 방향 전환

- 통신사에 국한하지 않고 IT 서비스 매니지먼트 전반으로 확장하는 것이 더 효과적이라는 결론
- 제조업(반도체, 하이닉스 등)을 포함한 모든 IT 운영 분야에 적용 가능
- 국내 중견기업의 70% 이상이 제조업이며, 운영 로그가 발생하는 모든 곳이 타겟

### 기대 효과

- IT 운영 계약 비용 대폭 절감: 기존 100억 프로젝트를 30억으로 축소 가능 (70% 절감)
- 운영 인력 50-60% 감축 효과
- IT 서비스 매니지먼트 시장은 연간 수백억에서 천억 규모

### 기술 접근 방식

- 협력사별로 다른 포맷의 로그, 로그 코드, 조직 코드를 통합 모델링
- RDB로 통합 모델링 후 지식 그래프화하여 AI 적용
- 각 관계사들의 장애 조치를 위한 통합 AI 허브 구축

### 시장 전략

- AI Ops(AI Operations) 또는 Intelligent AI Ops로 포지셔닝
- 통신사와 제조업을 실적용 예시로 활용
- 중견 제조업에 무료 시범 적용(원가만 부담)하여 피드백 수집 및 사용자 확대
- 통신사 시장은 스타링크 등으로 인해 잠식되고 있어 주요 타겟으로는 부적합

[Pain Point & Solution 정리 - 재형](https://www.notion.so/Pain-Point-Solution-304e87da51d7803f9542c4037de39fbd?pvs=21)

[Pain Point & Solution 정리 - 정화](https://www.notion.so/Pain-Point-Solution-305e87da51d780579590e94cbf3275a2?pvs=21)

[Pain point & Solution 정리 - 다연](https://www.notion.so/Pain-point-Solution-305e87da51d780ffac1eed726c215ee6?pvs=21)

[Pain Point & Solution 정리 - 건우](https://www.notion.so/Pain-Point-Solution-305e87da51d7806ab461f8b85bb4446c?pvs=21)

## 모델링 전

1. 로그 (기기 로그, 전력 및 네트워크 로그) 
2. 장애/티켓 테이블
3. 변경작업 이력 테이블
4. 공장 정보 테이블 
5. 장비 정보 테이블

공장 정보 테이블

| column | type | 설명 |
| --- | --- | --- |
| factory_id (PK) | varchar | 공장 ID |
| factory_name | varchar | 공장명 |
| location | varchar | 위치 |
| timezone | varchar | 타임존 |

장비 정보 테이블

| column | type | 설명 |
| --- | --- | --- |
| equipment_id (PK) | varchar | 장비 ID |
| factory_id (FK) | varchar | 공장 ID |
| line_id | varchar | 라인 ID |
| equipment_type | varchar | TOOL/NETWORK/POWER |
| vendor | varchar | 벤더 |
| model | varchar | 모델 |
| install_date | date | 설치일 |
| criticality | varchar | 중요도(A/B/C) |

변경작업 이력 테이블

| column | type | 설명 |
| --- | --- | --- |
| change_id (PK) | varchar | 변경 ID |
| change_type | varchar | RECIPE/PATCH/NETWORK/POWER |
| target_equipment_id | varchar | 대상 장비 ID(없으면 null) |
| date | timestamp | 변경 날짜 |
| changed_by | varchar | 작업자 |
| summary | varchar | 요약 |

장애/티켓 테이블

| column | type | 설명 |
| --- | --- | --- |
| ticket_id (PK) | varchar | 티켓 ID |
| date | timestamp | 장애 날짜 |
| severity | varchar | S1~S4 |
| description | text | 내용 |
| owner_team | varchar | 담당팀(초기/최종) |
| status | varchar | OPEN/IN_PROGRESS/CLOSED |

## 모델링 후

로그 테이블

| column | type | 설명 |
| --- | --- | --- |
| log_id (PK) | bigint | 로그 ID |
| log_ts | timestamp | 발생 시각 |
| log_source | varchar | TOOL/POWER/NETWORK |
| equipment_id (FK) | varchar | 장비 ID |
| severity | varchar | INFO/WARN/CRIT |
| event_code | varchar | 코드(알람/이벤트 코드) |
| has_metrics | boolean | 지표 데이터 존재 여부 |
| created_at | timestamp | RDB 데이터 생성 시간 |

NoSQL Document

```json
{
  "_id": "log_12345",           // RDB log_id와 매칭
  "schema_version": "1.0",      // 스키마 버전 관리
  "message": "장비 온도 임계값 초과", //에러 메시지
  "metrics": { ... },           // 지표 데이터
  "context": { ... },           // 컨텍스트 정보
  "metadata": { ... },          // 메타데이터
  "created_at": ISODate("2024-02-12T10:30:00Z"),
  "updated_at": ISODate("2024-02-12T10:30:00Z")
}
```

연결/의존 테이블

| column | type | 설명 |
| --- | --- | --- |
| dependency_id (PK) | varchar | 관계 ID |
| from_equipment_id (FK) | varchar | 출발 장비 ID (관계의 주체) |
| to_equipment_id (FK) | varchar | 도착 장비 ID (의존 대상) |
| dependency_type | varchar | 관계 유형 (예: CONNECTED_TO / DEPENDS_ON / POWERED_BY / UPSTREAM_OF / DOWNSTREAM_OF) |
| link_type | varchar | 물리/논리 구분 (PHYSICAL / LOGICAL) |
| direction | varchar | 방향성 (UNI / BI) |
| confidence | decimal | 관계 신뢰도(0~1) 또는 NULL |
| valid_from | timestamp | 관계 유효 시작 시각 |
| valid_to | timestamp | 관계 유효 종료 시각(NULL이면 현재 유효) |
| source | varchar | 관계 출처(NMS/CMDB/수기/자동추론 등) |
| created_at | timestamp | 생성 시각 |

추가된 사건 중심 테이블 

| column | type | 설명 |
| --- | --- | --- |
| event_id (PK) | varchar | 사건 ID |
| event_type | varchar | LOG/TICKET/CHANGE (확장 가능) |
| severity | varchar | 1~5 또는 S1~S4 |
| date | timestamp | 날짜 |
| factory_id (FK) | varchar | 공장 |
| line_id | varchar | 라인 |
| primary_equipment_id (FK) | varchar | 핵심 장비 |
| title | varchar | 사건 제목 |
| summary | text | 요약 |
| source_table | varchar | 원천 테이블 |
| source_pk | varchar | 원천 PK |
| created_ts | timestamp | 생성 시각 |

## Pain Points

**현재 장애 대응의 핵심 문제점**

SK하이닉스와 같은 복잡한 반도체 제조 환경에서 장애 대응이 데이터 산재, 맥락 단절, 인력 의존으로 인해 비효율적입니다. 이를 하나의 통합 Pain Point로 정리했습니다.

## 통합 Pain Points

**"데이터·맥락·지식의 분절로 복합 장애 대응이 사람 경험에만 의존, MTTR/MTTA 지연 및 생산 손실 확대"**

- **데이터 산재 & 불일치**: 알람/로그/티켓/CMDB/변경/설비 이력/공정 데이터가 시스템별로 분리되어 "같은 사건"이 다른 ID/코드/조직으로 중복 기록됨. 코드 체계(알람코드, 자산ID, 심각도) 불일치로 수동 조회 필수 → 초동 대응 지연, MTTR 증가.
- **복합 원인 & 영향 범위 파악 어려움**: 제조 장애는 설비 노후 + 공정 변경 + 전력/네트워크 이슈 등 혼합 원인인데, 토폴로지/의존관계가 문서나 머릿속에만 존재. 연쇄 영향(라인/FAB/고객군/공급망)이나 공통 패턴(벤더/버전/변경)을 빠르게 못 찾아 부서 간 핑퐁 발생, 특히 야간/교대 시 심각.
- **트리아지 & 알람 노이즈**: 설비/전력/환경/IT/협력사 등 다양한 유형으로 초기 라우팅 실패, 알람 폭주로 근본 원인 vs 증상 구분 어려움 → alert fatigue & 우선순위 오류.
- **인력 의존 & 운영 지식 분산**: 현장 숙련자 경험/RCA/Runbook/벤더 가이드가 문서/메일에 흩어져 재현성 낮음. 인력 투입 증가 → 라인 정지/비용/품질 리스크/납기 지연 연쇄 발생, 세대 교체 취약.

## 왜 문제가 심각한가

반도체처럼 FAB/라인/공정/IT가 얽힌 구조에서 한 공정 장애가 글로벌 공급망까지 영향. 생산성 하락과 비용 증가를 넘어 시장 점유율 리스크로 직결됩니다.

## Solutions

**제조 장애 대응을 위한 통합 AIOps 솔루션입니다.**

통합 Master DB, KG, LLM/RAG을 계층화하여 데이터부터 원인 분석·라우팅까지 연결합니다.

## 핵심 아키텍처

**통합 Master DB(Canonical RDB) → KG → LLM/RAG 기반 AIOps Hub**

- **1단계: 데이터 통합 (Canonical RDB)**: 알람/로그/티켓/CMDB/변경/설비·공정·전력 데이터를 공통 엔티티(Asset/Service/Event/Incident/Change/Dependency/Customer)로 정규화. Source Mapping + Code Dictionary로 ID/코드 표준화, Raw 보존 + Validation으로 신뢰성 확보 → KG/분석 모델용 일관 데이터셋 구축.
- **2단계: 관계 모델링 (Knowledge Graph)**: RDB에서 KG 생성(노드: Asset/Site/Service/Incident/Change/Org; 엣지: DEPENDS_ON/AFFECTS/PRECEDED_BY_CHANGE/SAME_VERSION). 토폴로지·의존·영향 경로 명시 → 복합 원인/재발 패턴/피해 범위 즉시 질의.
- **3단계: AI 분석 & 액션 (LLM/RAG + ITSM 통합)**: KG 컨텍스트로 RAG 검색(Runbook/RCA/벤더 가이드), LLM이 원인 TOP-N + 근거 + 체크리스트 제시. 자동 트리아지(부서 라우팅), 알람 상관/노이즈 제거, 예측 경고 → MTTR 단축 & 선제 대응.

## 기대 효과 (비즈니스 가치)

| 효과 영역 | 세부 이득 | 정량적 가치 |
| --- | --- | --- |
| MTTR 단축 | 원인 후보/영향 자동 제시 | 다운타임 비용 절감 |
| 재발 감소 | 패턴 탐지(벤더/버전) | 장애 빈도 ↓, 근본조치 ↑ |
| 인력 절감 | L1 해결률 ↑, 핑퐁 ↓ | NOC/외주 비용 ↓ |
| 변경 안전 | 변경-알람 연계 검증 | 대형 사고(Sev1) 리스크 ↓ |
| 툴 효율 | 기존 툴 연결 허브 | 스프롤/중복 비용 ↓ |

## 구현 흐름 예시

1. 장애 이벤트(알람) 수집 → RDB 조회.
2. KG 질의로 영향/공통 원인 추적.
3. LLM 요약(브리핑 + 조치) → ServiceNow 자동 티켓 생성/라우팅.
    
    결과: 1페이지 보고서 + 근거 링크로 초동 대응 50%+ 단축.
    

## 데이터베이스 모델링 - vector DB

좋은 고민이야. 결론부터 말하면:

- **Vector DB/RAG 관점에서 “텍스트+컨텍스트”는 NoSQL(value) 쪽으로 가는 게 맞는 방향**이고,
- 다만 **RDB에서 빼면 안 되는 키(=검색/조인/파티셔닝/운영에 필수인 것)** 도 분명히 있어.
- 그래서 “RDB를 슬림하게” 만들려면 **‘자주 WHERE/ORDER BY에 쓰는 것만 남기고’ 나머지는 NoSQL로 내려**보내는 게 가장 안정적이야.

아래를 기준으로 정리해볼게.

---

## **1) RDB에 남겨야 하는 키 vs NoSQL로 내려도 되는 키**

### **✅ RDB에 남겨야 하는 것(강추)**

이건 **검색/기간 필터/운영 인덱스** 때문에 RDB에 있어야 성능이 안정적이야.

- log_id (PK) : 조인 키/참조 키
- log_ts : 기간 검색/정렬 핵심 (로그는 시간 범위 조회가 압도적으로 많음)
- equipment_id : 장비별 조회가 매우 흔함
- severity : “CRIT만 보기” 같은 필터가 흔함
- log_source : 소스별 필터링도 자주 씀 (TOOL/POWER/NETWORK)

➡️ 이 5개는 RDB에서 빼면, 결국 NoSQL에서 인덱스 다시 설계하고, 기간+페이징 같은 걸 Mongo로 처리해야 해서 운영 난이도가 올라가.

---

### **✅ RDB에서 빼도 되는 후보(상황에 따라)**

- event_code
    - “event_code로 조회/집계”가 빈번하면 RDB에 남기고,
    - 아니라면 NoSQL context나 metadata에 넣어도 됨.
- has_metrics
    - “지표 있는 로그만 먼저 골라보기” 같은 쿼리가 실제로 자주 있으면 남기고,
    - 아니면 NoSQL에만 넣고 RDB에서는 제거 가능.

➡️ 이 둘이 **‘키가 많다’는 느낌을 주는 핵심**이기도 함.

---

### **✅ RDB에서 빼면 거의 손해 없는 것**

- created_at (RDB 적재 시간)
    - 로그 “발생 시각”은 log_ts로 충분한 경우가 많아.
    - 다만 “적재 지연/파이프라인 SLA 모니터링”을 한다면 유용해서 남기기도 함.
    - 운영 지표 안 보면 빼도 됨.

---

## **2) “RDB 키를 줄이고 NoSQL로 보내기”의 장단점**

### **장점**

- RDB 인덱스/저장 용량 ↓, 쓰기 부하 ↓
- 스키마 변경(필드 추가) 부담 ↓
- NoSQL 문서에 “한 덩어리로” 정보가 모여서 RAG/임베딩 준비가 쉬움
    - message + context + metadata = 임베딩 본문 후보

### **단점(진짜 중요)**

- “기간 + 조건 + 최신순 페이징” 같은 로그 UI/운영 조회를 Mongo가 더 많이 담당해야 함
    
    → Mongo 인덱싱/샤딩/쿼리 설계를 다시 해야 하고, 비용/복잡도가 올라감
    
- 특히 log_ts까지 빼면 거의 무조건 후회함 (대부분의 로그 조회가 시간 기반이라)

---

## **3) 추천 구조: “RDB는 초슬림 인덱스, 나머지는 문서로”**

### **✅ 권장 Minimal RDB (실무에서 많이 쓰는 형태)**

**최소한 이 정도만 남기자**는 의미야.

- PK: log_id
- 필터 핵심: log_ts, equipment_id, severity, log_source
- (선택) event_code: 이벤트 코드로 검색/집계 많이 하면 유지
- (선택) has_metrics: metrics만 먼저 찾는 요구가 있으면 유지
- (선택) created_at: 적재 지연 관찰 목적이면 유지

즉 “많다” 느끼는 경우 대부분은 event_code, has_metrics, created_at를 상황에 맞게 덜어내면 해결돼.

---

## **4) 너 케이스에 맞춘 현실적인 답**

너는 NoSQL에 아래를 넣을 계획이지:

- message (텍스트)
- metrics
- context
- metadata
- created/updated

이 구조면 **Vector DB로 올릴 텍스트/컨텍스트가 전부 NoSQL에 모여서 매우 좋음**.

그래서 **RDB는 검색 인덱스 역할만 남기고 최대한 얇게** 가는 게 맞고,

내 추천은:

- **RDB에 남김:** log_id, log_ts, equipment_id, severity, log_source
- **NoSQL로 이동:** event_code, has_metrics, created_at *(특히 created_at은 거의 이동해도 됨)*

단, 조건 하나:

- “event_code로 경보/원인 분석을 자주 한다”면 event_code는 RDB에 남겨야 함.

---

## **5) 선택 기준을 10초 만에 결정하는 룰**

아래 질문에 “예”면 RDB에 남겨:

- 이 컬럼으로 **WHERE 조건**을 자주 건다?
- 이 컬럼으로 **ORDER BY / GROUP BY / 집계**를 자주 한다?
- 이 컬럼으로 **대시보드/알림/운영 화면**을 빠르게 보여줘야 한다?

“아니오”면 NoSQL로 내려도 됨.

---

원하면, 네가 실제로 만들 화면/쿼리 패턴을 기준으로

- “RDB에는 어떤 인덱스까지 남길지”
- “Mongo에는 어떤 인덱스를 만들어야 하는지”
- “Vector DB 문서 스키마(텍스트+metadata) 최적 형태”
    
    까지 딱 1세트로 설계해줄게.
    

좋아. “RDB는 검색/필터용 최소 키만”, 나머지는 NoSQL 문서(value)로 내리는 방향으로 **수정 버전**을 정리해서 줄게.

(요청대로 equipment FK는 일단 빼고, skaka_db_2 기준으로 작성)

---

## **1) 수정된 RDB 테이블 생성 쿼리 (Minimal Index)**

### **✅**

### **log_index**

### **(슬림 버전)**

- **남김**: log_id, log_ts, log_source, equipment_id, severity
- **뺌**: event_code, has_metrics, created_at → NoSQL로 이동

```
USE skaka_db_2;

CREATE TABLE IF NOT EXISTS log_index (
    log_id       BIGINT      NOT NULL,
    log_ts       TIMESTAMP   NOT NULL,
    log_source   ENUM('TOOL','POWER','NETWORK') NOT NULL,
    equipment_id VARCHAR(50) NOT NULL,
    severity     ENUM('INFO','WARN','CRIT') NOT NULL,

    PRIMARY KEY (log_id)
) ENGINE=InnoDB;

-- 검색 패턴 대비 인덱스
CREATE INDEX idx_log_ts                ON log_index(log_ts);
CREATE INDEX idx_equipment_severity_ts ON log_index(equipment_id, severity, log_ts);
CREATE INDEX idx_source_ts             ON log_index(log_source, log_ts);
```

---

### **✅**

### **equipment_dependency**

### **(FK 없이 유지)**

(이건 그대로 유용해서 유지. confidence 체크도 유지)

```
USE skaka_db_2;

CREATE TABLE IF NOT EXISTS equipment_dependency (
    dependency_id     VARCHAR(50) NOT NULL,
    from_equipment_id VARCHAR(50) NOT NULL,
    to_equipment_id   VARCHAR(50) NOT NULL,

    dependency_type   ENUM('CONNECTED_TO','DEPENDS_ON','POWERED_BY','UPSTREAM_OF','DOWNSTREAM_OF') NOT NULL,
    link_type         ENUM('PHYSICAL','LOGICAL') NOT NULL,
    direction         ENUM('UNI','BI') NOT NULL,

    confidence        DECIMAL(3,2) NULL, -- 0.00 ~ 1.00
    valid_from        TIMESTAMP NULL,
    valid_to          TIMESTAMP NULL,
    source            VARCHAR(50) NOT NULL,
    created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (dependency_id),

    CONSTRAINT chk_confidence_range
      CHECK (confidence IS NULL OR (confidence >= 0.00 AND confidence <= 1.00))
) ENGINE=InnoDB;

CREATE UNIQUE INDEX uq_dep_relation
ON equipment_dependency(from_equipment_id, to_equipment_id, dependency_type, link_type, direction, valid_from);

CREATE INDEX idx_dep_from_equipment ON equipment_dependency(from_equipment_id);
CREATE INDEX idx_dep_to_equipment   ON equipment_dependency(to_equipment_id);
CREATE INDEX idx_dep_validity       ON equipment_dependency(valid_to, valid_from);
CREATE INDEX idx_dep_type           ON equipment_dependency(dependency_type);
CREATE INDEX idx_dep_source         ON equipment_dependency(source);
```

---

### **✅**

### **event**

### **테이블 (그대로, 단 FK 없이)**

(이벤트는 Vector DB “chunk 단위”로 쓰기 좋아서 유지. FK는 일단 제거.)

```
USE skaka_db_2;

CREATE TABLE IF NOT EXISTS event (
    event_id              VARCHAR(50) NOT NULL,
    event_type            ENUM('LOG','TICKET','CHANGE') NOT NULL,
    severity              VARCHAR(10) NOT NULL, -- '1'~'5' 또는 'S1'~'S4'
    date                  TIMESTAMP   NOT NULL,

    factory_id            VARCHAR(50) NOT NULL,
    line_id               VARCHAR(50) NULL,
    primary_equipment_id  VARCHAR(50) NULL,

    title                 VARCHAR(200) NOT NULL,
    summary               TEXT NULL,

    source_table          VARCHAR(50) NOT NULL,
    source_pk             VARCHAR(50) NOT NULL,
    created_ts            TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (event_id)
) ENGINE=InnoDB;

CREATE INDEX idx_event_date              ON event(date);
CREATE INDEX idx_event_type_date         ON event(event_type, date);
CREATE INDEX idx_event_factory_line_date ON event(factory_id, line_id, date);
CREATE INDEX idx_event_primary_eq_date   ON event(primary_equipment_id, date);
CREATE INDEX idx_event_source            ON event(source_table, source_pk);
```

---

## **2) NoSQL Document 예시 (MongoDB)**

### **✅**

### **log_details**

### **컬렉션 (value에 정보 집중)**

RDB에서 뺀 event_code, has_metrics, created_at까지 **문서에 포함**시키는 버전이야.

```
{
  "_id": "log_12345",
  "schema_version": "1.0",

  "message": "장비 온도 임계값 초과",

  "metrics": {
    "temperature_c": 85.5,
    "humidity_pct": 60.2,
    "power_kw": 150.8
  },

  "context": {
    "equipment_id": "EQ001",
    "log_source": "TOOL",
    "severity": "CRIT",
    "event_code": "ALARM_TEMP_HIGH",
    "factory_id": "F001",
    "line_id": "L2",
    "operator": "admin",
    "location": "Server Room A",
    "tags": ["temperature", "overheat", "threshold"]
  },

  "metadata": {
    "has_metrics": true,
    "raw_data": "...원본 payload...",
    "stack_trace": null,
    "data_size": 2048,
    "encoding": "utf-8",
    "ingest_pipeline": "kafka->normalizer->mongo",
    "producer_version": "collector-2.3.1"
  },

  "timestamps": {
    "log_ts": "2026-02-12T02:49:09Z",
    "rdb_indexed_at": "2026-02-12T02:49:10Z",
    "created_at": "2026-02-12T02:49:10Z",
    "updated_at": "2026-02-12T02:49:10Z"
  }
}
```

> 포인트: RDB에는 log_ts가 있고, NoSQL에도 timestamps.log_ts를 중복으로 들고 가는 게 일반적이야.
> 

> (이중화가 아니라 “독립 조회/재처리/백필” 때문에 오히려 운영이 편해짐.)
> 

---

## **3) (옵션) Vector DB에 넣을 “임베딩 텍스트” 예시**

너가 나중에 Vector DB에 넣을 때는 보통 NoSQL에서 아래처럼 “문서화”해서 넣어:

```
{
  "id": "log_12345",
  "text": "[CRIT][TOOL][EQ001] 장비 온도 임계값 초과. temperature_c=85.5, humidity_pct=60.2. tags=temperature,overheat",
  "metadata": {
    "equipment_id": "EQ001",
    "log_source": "TOOL",
    "severity": "CRIT",
    "factory_id": "F001",
    "line_id": "L2",
    "log_ts": "2026-02-12T02:49:09Z",
    "event_code": "ALARM_TEMP_HIGH"
  }
}
```

---

원하면 다음 중 하나로도 바로 이어서 설계해줄게(질문 안 받고 내가 베스트로 정리 가능):

1. MongoDB에서 log_details에 걸 인덱스(예: context.equipment_id + timestamps.log_ts, context.severity, context.event_code)
2. RDB log_index와 NoSQL log_details의 정합성 체크 쿼리(누락 탐지)
3. “RDB 인서트 → Mongo 업서트” 트랜잭션/재시도 패턴(Outbox 방식 포함)

- [x]  pain point&solution 쪽에 서비스 가치에 대한 설명 2줄
- [x]  solution에 넘버링
- [ ]  서비스 플로우 (각 solution에 매핑되도록)
- [x]  시스템 아키텍처 (각 solution에 매핑되도록)
- [ ]  legacy DB의 문제점 같이 정리 (어떤 문제점이 있는지 매핑하기)
- [x]  반정규화 대신 통합 모델링
- [x]  knowledge graph에 포커스
- [ ]  knowledge graph 이후에는 AI를 붙인다는 설명 추가
- [ ]  팀원 소개 수정

이러한 시스템을 하는 웹 페이지를 개발하려고해 관리자 화면을 만들어주는데 반도체 제조 공정에서 공장, 공정, 장비별 로그를 분석하다가 에러 및 장애 발생시 Alert를 뛰워주는 UI를 만들어줘. SK hynix에서 사용할 것 처럼 주황색과 빨강색을 사용하면 좋겠어.