<template>
  <div class="kg-wrap" ref="wrapRef">
    <!-- SVG 캔버스 -->
    <svg
      ref="svgRef"
      :viewBox="`0 0 ${W} ${H}`"
      class="kg-canvas w-100"
      @mousemove.prevent="onSvgMove"
      @mouseup="onSvgUp"
      @mouseleave="onSvgUp"
    >
      <defs>
        <!-- 글로우 필터 -->
        <filter id="glo-lg" x="-60%" y="-60%" width="220%" height="220%">
          <feGaussianBlur stdDeviation="4" result="b"/>
          <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
        </filter>
        <filter id="glo-sm" x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="2" result="b"/>
          <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
        </filter>
        <filter id="glo-edge" x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="1.5" result="b"/>
          <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
        </filter>

        <!-- 노드 그라디언트 -->
        <radialGradient id="gc" cx="38%" cy="32%" r="65%">
          <stop offset="0%" stop-color="#FFAB60"/>
          <stop offset="100%" stop-color="#BB3300"/>
        </radialGradient>
        <radialGradient id="gs" cx="38%" cy="32%" r="65%">
          <stop offset="0%" stop-color="#90CFFF"/>
          <stop offset="100%" stop-color="#1055A0"/>
        </radialGradient>
        <radialGradient id="gconn" cx="38%" cy="32%" r="65%">
          <stop offset="0%" stop-color="#3080C0"/>
          <stop offset="100%" stop-color="#0A2A4A"/>
        </radialGradient>
        <radialGradient id="gnorm" cx="38%" cy="32%" r="65%">
          <stop offset="0%" stop-color="#1E3C5A"/>
          <stop offset="100%" stop-color="#060E1C"/>
        </radialGradient>

        <!-- 화살표 마커 -->
        <marker id="arr-n"   markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto">
          <path d="M0,0 L0,6 L7,3 z" fill="rgba(74,158,255,0.45)"/>
        </marker>
        <marker id="arr-hl"  markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto">
          <path d="M0,0 L0,6 L7,3 z" fill="#FF8830"/>
        </marker>
        <marker id="arr-dim" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto">
          <path d="M0,0 L0,6 L7,3 z" fill="rgba(40,40,60,0.4)"/>
        </marker>
      </defs>

      <!-- 도트 그리드 배경 -->
      <pattern id="dotgrid" width="28" height="28" patternUnits="userSpaceOnUse">
        <circle cx="14" cy="14" r="0.75" fill="rgba(255,255,255,0.04)"/>
      </pattern>
      <rect width="100%" height="100%" fill="url(#dotgrid)" rx="8"/>

      <!-- 중심 노드 펄스 링 -->
      <template v-if="ctrNode">
        <circle :cx="ctrNode.x" :cy="ctrNode.y" r="46"
          fill="none" stroke="rgba(255,109,0,0.15)" stroke-width="1.5" class="pulse1"/>
        <circle :cx="ctrNode.x" :cy="ctrNode.y" r="38"
          fill="none" stroke="rgba(255,109,0,0.08)" stroke-width="1" class="pulse2"/>
      </template>

      <!-- 엣지 레이어 -->
      <g v-for="e in computedEdges" :key="`e-${e.sid}-${e.tid}`">
        <line
          :x1="e.x1" :y1="e.y1" :x2="e.x2" :y2="e.y2"
          :stroke="e.hl ? '#FF8830' : e.dim ? '#111122' : '#2a5080'"
          :stroke-width="e.hl ? 2.5 : 1.2"
          :stroke-opacity="e.hl ? 0.95 : e.dim ? 0.18 : 0.5"
          :marker-end="`url(#${e.hl ? 'arr-hl' : e.dim ? 'arr-dim' : 'arr-n'})`"
          :filter="e.hl ? 'url(#glo-edge)' : 'none'"
        />
        <!-- 하이라이트된 엣지 관계 라벨 -->
        <text v-if="e.hl && e.relation && e.relation !== 'CONTAINS'"
          :x="(e.x1+e.x2)/2" :y="(e.y1+e.y2)/2 - 7"
          fill="#FF9D50" font-size="8" text-anchor="middle"
          filter="url(#glo-sm)"
          style="pointer-events:none; user-select:none;"
        >{{ e.relation }}</text>
      </g>

      <!-- 노드 레이어 -->
      <g
        v-for="n in simNodes" :key="`n-${n.id}`"
        :transform="`translate(${n.x},${n.y})`"
        :style="{ cursor: dragging === n.id ? 'grabbing' : 'pointer' }"
        @mouseenter="hovered = n.id"
        @mouseleave="hovered = null"
        @mousedown.prevent="startDrag(n, $event)"
        @click.stop="onClickNode(n)"
      >
        <!-- 호버/선택 시 확대 애니메이션 wrapper -->
        <g :style="{
          transform: (hovered === n.id && dragging !== n.id) ? 'scale(1.3)' : 'scale(1)',
          transition: 'transform 0.22s cubic-bezier(0.34,1.56,0.64,1)',
          transformBox: 'fill-box',
          transformOrigin: 'center',
        }">
          <!-- 외곽 글로우 링 -->
          <circle
            v-if="n.id === hovered || n.id === selected || n.id === centerId"
            :r="nR(n) + 9"
            :fill="n.id === centerId
              ? 'rgba(255,109,0,0.07)'
              : n.id === selected
                ? 'rgba(74,158,255,0.07)'
                : 'rgba(74,158,255,0.04)'"
            :stroke="n.id === centerId
              ? 'rgba(255,109,0,0.4)'
              : 'rgba(74,158,255,0.4)'"
            stroke-width="1"
          />

          <!-- 메인 노드 원 -->
          <circle
            :r="nR(n)"
            :fill="nFill(n)"
            :stroke="nStroke(n)"
            :stroke-width="nStrokeW(n)"
            :opacity="nOpacity(n)"
            :filter="(n.id === centerId || n.id === selected)
              ? 'url(#glo-lg)'
              : n.id === hovered
                ? 'url(#glo-sm)'
                : 'none'"
          />

          <!-- 장비명 -->
          <text
            y="3.5" fill="white" text-anchor="middle"
            :font-size="n.id === centerId || n.id === selected ? 9 : 7.5"
            font-weight="700"
            :opacity="nOpacity(n)"
            style="pointer-events:none; user-select:none;"
          >{{ shortName(n.name) }}</text>

          <!-- 장비 ID (원 아래) -->
          <text
            :y="nR(n) + 13"
            fill="#7a8aaa" text-anchor="middle" font-size="6.5"
            :opacity="nOpacity(n) * 0.75"
            style="pointer-events:none; user-select:none;"
          >{{ n.id }}</text>
        </g>
      </g>
    </svg>

    <!-- 우측 슬라이드인 정보 패널 -->
    <transition name="slide">
      <div v-if="panelNode" class="kg-panel">
        <div class="d-flex align-items-center gap-2 mb-2">
          <span class="badge text-dark fw-bold" style="background:#FF6D00; font-size:0.65rem;">선택된 장비</span>
          <button class="kg-close ms-auto" @click="clearSel">
            <i class="bi bi-x"></i>
          </button>
        </div>
        <div class="fw-bold text-warning" style="font-size:0.8rem; line-height:1.4;">{{ panelNode.name }}</div>
        <div class="text-secondary mb-2" style="font-size:0.68rem; font-family:monospace;">{{ panelNode.id }}</div>

        <div v-if="panelConns.length" class="mt-1">
          <div class="mb-1" style="font-size:0.68rem; color:#888;">
            <i class="bi bi-diagram-3 me-1"></i>연결 장비 {{ panelConns.length }}개
          </div>
          <button
            v-for="c in panelConns" :key="c.nodeId"
            class="kg-conn-btn"
            @click="onClickNodeById(c.nodeId)"
          >
            <i class="bi me-1"
              :class="c.dir === 'out' ? 'bi-arrow-right' : 'bi-arrow-left'"
              :style="{ color: c.dir === 'out' ? '#FF9D50' : '#80C0FF', fontSize:'0.65rem' }">
            </i>
            <span class="text-light" style="font-size:0.7rem; flex:1; text-align:left; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">
              {{ c.name }}
            </span>
            <span class="text-secondary ms-1" style="font-size:0.6rem; flex-shrink:0;">{{ c.relation }}</span>
          </button>
        </div>
      </div>
    </transition>

    <!-- 컨트롤 바 -->
    <div class="kg-ctrl">
      <button @click="resetSim" class="kg-btn" title="레이아웃 재시작">
        <i class="bi bi-arrow-counterclockwise"></i>
      </button>
      <button @click="toggleSim" class="kg-btn" :class="{ on: simRunning }" title="물리 시뮬레이션 토글">
        <i class="bi" :class="simRunning ? 'bi-pause-fill' : 'bi-play-fill'"></i>
      </button>
      <span style="font-size:0.65rem; color:#555; margin-left:6px;">
        {{ simNodes.length }}N · {{ computedEdges.length }}E
      </span>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onUnmounted } from 'vue'

const props = defineProps({
  /** kg_paths: [{from_id, to_id, relation, from_name, to_name}] */
  paths:    { type: Array,  default: () => [] },
  /** 분석 중심 장비 ID */
  centerId: { type: String, default: '' },
})

// ── 상수 ──────────────────────────────────────────────────────
const W      = 440
const H      = 320
const REPEL  = 4500   // 노드 반발력
const ATTRACT = 0.028  // 스프링 인력
const REST   = 125    // 스프링 자연 길이
const GRAV   = 0.018  // 중심 인력
const DAMP   = 0.83   // 속도 감쇠

// ── 반응형 상태 ───────────────────────────────────────────────
const svgRef    = ref(null)
const simNodes  = ref([])    // [{id, name, x, y, vx, vy}]
const hovered   = ref(null)
const selected  = ref(null)
const dragging  = ref(null)
const simRunning = ref(true)

let _animId       = null
let _dragNodeRef  = null   // 드래그 중인 노드 객체 참조

// ── Raw 엣지 (props → 내부 형식) ─────────────────────────────
const rawEdges = computed(() =>
  props.paths.map(p => ({
    sid:      p.from_id,
    tid:      p.to_id,
    relation: p.relation || '',
  }))
)

// ── 활성(hover|selected) 노드의 연결 ID 집합 ──────────────────
const activeId = computed(() => selected.value || hovered.value)

const connectedIds = computed(() => {
  if (!activeId.value) return new Set()
  const s = new Set()
  rawEdges.value.forEach(e => {
    if (e.sid === activeId.value) s.add(e.tid)
    if (e.tid === activeId.value) s.add(e.sid)
  })
  return s
})

// ── 엣지 렌더링 데이터 ────────────────────────────────────────
const computedEdges = computed(() => {
  const posMap = {}
  simNodes.value.forEach(n => { posMap[n.id] = { x: n.x, y: n.y } })
  const aid = activeId.value

  return rawEdges.value.map(e => {
    const s = posMap[e.sid], t = posMap[e.tid]
    if (!s || !t) return null

    const dx   = t.x - s.x
    const dy   = t.y - s.y
    const dist = Math.sqrt(dx * dx + dy * dy) || 1
    const rS   = e.sid === props.centerId ? 26 : 18
    const rT   = e.tid === props.centerId ? 26 : 18

    const hl  = !!aid && (e.sid === aid || e.tid === aid)
    const dim = !!aid && !hl

    return {
      sid: e.sid, tid: e.tid, relation: e.relation,
      x1: s.x + (dx / dist) * rS,
      y1: s.y + (dy / dist) * rS,
      x2: t.x - (dx / dist) * (rT + 8),
      y2: t.y - (dy / dist) * (rT + 8),
      hl, dim,
    }
  }).filter(Boolean)
})

// ── 중심 노드 위치 ────────────────────────────────────────────
const ctrNode = computed(() =>
  simNodes.value.find(n => n.id === props.centerId) || null
)

// ── 정보 패널 ─────────────────────────────────────────────────
const panelNode = computed(() =>
  selected.value
    ? simNodes.value.find(n => n.id === selected.value) || null
    : null
)

const panelConns = computed(() => {
  if (!selected.value) return []
  const nm = {}
  simNodes.value.forEach(n => { nm[n.id] = n.name || n.id })
  const result = []
  props.paths.forEach(p => {
    if (p.from_id === selected.value)
      result.push({ nodeId: p.to_id,   name: nm[p.to_id]   || p.to_id,   relation: p.relation, dir: 'out' })
    else if (p.to_id === selected.value)
      result.push({ nodeId: p.from_id, name: nm[p.from_id] || p.from_id, relation: p.relation, dir: 'in' })
  })
  return result
})

// ── 노드 스타일 헬퍼 ─────────────────────────────────────────
const nR = (n) => n.id === props.centerId ? 26 : 18

const nFill = (n) => {
  if (n.id === props.centerId)  return 'url(#gc)'
  if (n.id === selected.value)  return 'url(#gs)'
  if (connectedIds.value.has(n.id)) return 'url(#gconn)'
  return 'url(#gnorm)'
}

const nStroke = (n) => {
  if (n.id === props.centerId) return '#FF7D20'
  if (n.id === selected.value || n.id === hovered.value) return '#80C0FF'
  if (connectedIds.value.has(n.id)) return 'rgba(74,158,255,0.6)'
  return 'rgba(74,158,255,0.18)'
}

const nStrokeW = (n) => {
  if (n.id === props.centerId || n.id === selected.value) return 2.5
  if (n.id === hovered.value || connectedIds.value.has(n.id)) return 1.8
  return 1
}

const nOpacity = (n) => {
  if (!activeId.value) return 1
  if (n.id === activeId.value || n.id === props.centerId || connectedIds.value.has(n.id)) return 1
  return 0.3
}

// ── 텍스트 단축 ──────────────────────────────────────────────
const shortName = (name) => {
  if (!name) return '?'
  const w = name.trim().split(/\s+/)
  return w.length <= 2 ? name : w[0] + ' ' + w[1]
}

// ── 물리 시뮬레이션 ───────────────────────────────────────────
function _step() {
  const nodes = simNodes.value
  if (!nodes.length || !simRunning.value) return

  const cx = W / 2, cy = H / 2

  // 반발력 (O(n²))
  for (let i = 0; i < nodes.length; i++) {
    for (let j = i + 1; j < nodes.length; j++) {
      const a = nodes[i], b = nodes[j]
      const dx = a.x - b.x, dy = a.y - b.y
      const d2 = Math.max(dx * dx + dy * dy, 100)
      const d  = Math.sqrt(d2)
      const f  = REPEL / d2
      a.vx += (dx / d) * f;  a.vy += (dy / d) * f
      b.vx -= (dx / d) * f;  b.vy -= (dy / d) * f
    }
  }

  // 스프링 인력 (엣지)
  const nm = {}; nodes.forEach(n => { nm[n.id] = n })
  rawEdges.value.forEach(e => {
    const s = nm[e.sid], t = nm[e.tid]
    if (!s || !t) return
    const dx = t.x - s.x, dy = t.y - s.y
    const d  = Math.sqrt(dx * dx + dy * dy) || 1
    const f  = (d - REST) * ATTRACT
    s.vx += (dx / d) * f;  s.vy += (dy / d) * f
    t.vx -= (dx / d) * f;  t.vy -= (dy / d) * f
  })

  // 중심 인력
  nodes.forEach(n => {
    n.vx += (cx - n.x) * GRAV
    n.vy += (cy - n.y) * GRAV
  })

  // 위치 적분
  nodes.forEach(n => {
    if (n.id === dragging.value) return
    n.vx *= DAMP;  n.vy *= DAMP
    n.x = Math.max(38, Math.min(W - 38, n.x + n.vx))
    n.y = Math.max(38, Math.min(H - 38, n.y + n.vy))
  })

  _animId = requestAnimationFrame(_step)
}

// ── 초기 레이아웃 (방사형) ────────────────────────────────────
function initNodes() {
  const nm  = {}
  const ids = new Set()
  props.paths.forEach(p => {
    ids.add(p.from_id); ids.add(p.to_id)
    if (!nm[p.from_id]) nm[p.from_id] = p.from_name || p.from_id
    if (!nm[p.to_id])   nm[p.to_id]   = p.to_name   || p.to_id
  })
  if (props.centerId && !nm[props.centerId])
    nm[props.centerId] = props.centerId

  // BFS 레벨 할당
  const adj   = {}
  props.paths.forEach(p => {
    ;(adj[p.from_id] = adj[p.from_id] || []).push(p.to_id)
    ;(adj[p.to_id]   = adj[p.to_id]   || []).push(p.from_id)
  })
  const levels = {}
  const start  = props.centerId || [...ids][0] || ''
  if (start) {
    levels[start] = 0
    const q = [start]
    while (q.length) {
      const cur = q.shift()
      for (const nb of (adj[cur] || [])) {
        if (levels[nb] === undefined) { levels[nb] = levels[cur] + 1; q.push(nb) }
      }
    }
  }
  ids.forEach(id => { if (levels[id] === undefined) levels[id] = 3 })

  // 레벨별 그룹화 → 방사형 배치
  const byLevel = {}
  ids.forEach(id => {
    const lvl = Math.min(levels[id], 3)
    ;(byLevel[lvl] = byLevel[lvl] || []).push(id)
  })
  const cx    = W / 2, cy = H / 2
  const radii = [0, 95, 175, 230]
  const result = []

  Object.entries(byLevel)
    .sort((a, b) => +a[0] - +b[0])
    .forEach(([lvl, nodeIds]) => {
      const r = radii[+lvl]
      nodeIds.forEach((id, i) => {
        const angle = (2 * Math.PI * i / Math.max(nodeIds.length, 1)) - Math.PI / 2
        result.push({
          id, name: nm[id] || id,
          x:  cx + r * Math.cos(angle) + (Math.random() - 0.5) * 12,
          y:  cy + r * Math.sin(angle) + (Math.random() - 0.5) * 12,
          vx: 0, vy: 0,
        })
      })
    })

  simNodes.value = result
}

// ── SVG 좌표 변환 (viewBox 대응) ─────────────────────────────
function getSvgPt(e) {
  const svg  = svgRef.value
  if (!svg) return { x: 0, y: 0 }
  const rect = svg.getBoundingClientRect()
  return {
    x: ((e.clientX - rect.left) / rect.width)  * W,
    y: ((e.clientY - rect.top)  / rect.height) * H,
  }
}

// ── 드래그 핸들러 ─────────────────────────────────────────────
function startDrag(n, e) {
  dragging.value = n.id
  _dragNodeRef   = n
}

function onSvgMove(e) {
  if (!_dragNodeRef) return
  const pt = getSvgPt(e)
  _dragNodeRef.x  = Math.max(38, Math.min(W - 38, pt.x))
  _dragNodeRef.y  = Math.max(38, Math.min(H - 38, pt.y))
  _dragNodeRef.vx = 0;  _dragNodeRef.vy = 0
}

function onSvgUp() {
  dragging.value = null
  _dragNodeRef   = null
}

// ── 클릭 핸들러 ───────────────────────────────────────────────
function onClickNode(n) {
  selected.value = selected.value === n.id ? null : n.id
}

function onClickNodeById(id) {
  const n = simNodes.value.find(x => x.id === id)
  if (n) onClickNode(n)
}

function clearSel() { selected.value = null }

// ── 컨트롤 ───────────────────────────────────────────────────
function resetSim() {
  cancelAnimationFrame(_animId)
  selected.value  = null
  hovered.value   = null
  simRunning.value = true
  initNodes()
  _animId = requestAnimationFrame(_step)
}

function toggleSim() {
  simRunning.value = !simRunning.value
  if (simRunning.value) _animId = requestAnimationFrame(_step)
}

// ── 라이프사이클 ─────────────────────────────────────────────
watch(
  () => props.paths,
  () => {
    cancelAnimationFrame(_animId)
    selected.value  = null
    simRunning.value = true
    initNodes()
    _animId = requestAnimationFrame(_step)
  },
  { immediate: true }
)

onUnmounted(() => cancelAnimationFrame(_animId))
</script>

<style scoped>
/* ── 컨테이너 ────────────────────────────────────────── */
.kg-wrap {
  position: relative;
  background: rgba(0, 0, 0, 0.35);
  border-radius: 10px;
  overflow: hidden;
}

/* ── SVG 캔버스 ──────────────────────────────────────── */
.kg-canvas {
  display: block;
  max-height: 320px;
  user-select: none;
}

/* ── 중심 노드 펄스 애니메이션 ───────────────────────── */
.pulse1 {
  animation: pulse 2.8s ease-out infinite;
}
.pulse2 {
  animation: pulse 2.8s ease-out infinite 1.4s;
}
@keyframes pulse {
  0%   { r: 38; opacity: 0.7; }
  100% { r: 60; opacity: 0; }
}

/* ── 우측 정보 패널 ──────────────────────────────────── */
.kg-panel {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 158px;
  background: rgba(8, 14, 30, 0.92);
  border: 1px solid rgba(255, 109, 0, 0.3);
  border-radius: 8px;
  padding: 10px;
  backdrop-filter: blur(8px);
  z-index: 10;
}

.slide-enter-active,
.slide-leave-active { transition: all 0.22s ease; }
.slide-enter-from   { opacity: 0; transform: translateX(16px); }
.slide-leave-to     { opacity: 0; transform: translateX(16px); }

/* ── 닫기 버튼 ───────────────────────────────────────── */
.kg-close {
  background: none;
  border: none;
  color: #888;
  padding: 0;
  font-size: 0.85rem;
  cursor: pointer;
  line-height: 1;
}
.kg-close:hover { color: #ccc; }

/* ── 연결 장비 버튼 ──────────────────────────────────── */
.kg-conn-btn {
  display: flex;
  align-items: center;
  width: 100%;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.06);
  border-radius: 4px;
  padding: 4px 6px;
  margin-bottom: 3px;
  cursor: pointer;
  transition: background 0.15s;
  gap: 2px;
}
.kg-conn-btn:hover { background: rgba(255, 109, 0, 0.1); border-color: rgba(255, 109, 0, 0.3); }

/* ── 컨트롤 바 ───────────────────────────────────────── */
.kg-ctrl {
  display: flex;
  align-items: center;
  padding: 5px 8px;
  gap: 4px;
  border-top: 1px solid rgba(255, 255, 255, 0.05);
}

.kg-btn {
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 4px;
  color: #aaa;
  font-size: 0.72rem;
  padding: 2px 6px;
  cursor: pointer;
  transition: background 0.15s;
}
.kg-btn:hover { background: rgba(255, 109, 0, 0.15); color: #FF9D50; }
.kg-btn.on    { background: rgba(255, 109, 0, 0.2);  color: #FF7D20; border-color: rgba(255, 109, 0, 0.4); }
</style>
