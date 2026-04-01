<template>
  <div class="card aiops-card h-100">
    <div class="card-header fw-bold">
      <i class="bi bi-clock-history me-2"></i>이벤트 타임라인
    </div>
    <div class="card-body p-3 aiops-scroll">
      <div class="aiops-timeline">
        <div v-for="event in timelineEvents" :key="event.id" class="aiops-timeline-item">
          <div class="aiops-timeline-dot" :class="dotClass(event)"></div>
          <div class="aiops-timeline-content">
            <div class="d-flex align-items-center gap-2 mb-1">
              <span class="badge" :class="typeBadge(event)">{{ event.type }}</span>
              <span v-if="event.severity" class="badge" :class="severityBadge(event.severity)">{{ event.severity }}</span>
              <span class="small text-secondary ms-auto">{{ event.timestamp }}</span>
            </div>
            <div class="small text-light">{{ event.title }}</div>
            <div v-if="event.assignee || event.engineer" class="small text-secondary mt-1">
              <i class="bi bi-person me-1"></i>{{ event.assignee || event.engineer }}
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useAiOps } from '../../stores/aiops'

const props = defineProps({ selectedFactory: { type: String, default: 'ALL' } })
const { tickets, changes } = useAiOps()

const timelineEvents = computed(() => {
  let all = [
    ...tickets.value.map(t => ({ ...t, type: 'TICKET' })),
    ...changes.value.map(c => ({ ...c, type: 'CHANGE' })),
  ]
  if (props.selectedFactory !== 'ALL') {
    // incident_ticket에는 factory_id 없음 → 티켓은 공장 필터 무관하게 항상 표시
    all = all.filter(e =>
      e.type === 'TICKET' ||
      (e.factory_id || e.factory) === props.selectedFactory
    )
  }
  return all.sort((a, b) => {
    const ta = a.timestamp || a.date || ''
    const tb = b.timestamp || b.date || ''
    return tb.localeCompare(ta)
  })
})

const dotClass = (event) => ({
  'dot-ticket': event.type === 'TICKET',
  'dot-change': event.type === 'CHANGE',
})

const typeBadge = (event) => ({
  'bg-danger': event.type === 'TICKET',
  'bg-warning text-dark': event.type === 'CHANGE',
})

const severityBadge = (severity) => ({
  // incident_ticket: S1-S4
  'bg-danger':          severity === 'CRIT' || severity === 'S1',
  'bg-warning text-dark': severity === 'WARN' || severity === 'S2',
  'bg-info text-dark':  severity === 'INFO'  || severity === 'S3',
  'bg-secondary':       severity === 'S4',
})
</script>

<style scoped>
.aiops-card {
  background: var(--hynix-dark-card, #16213E);
  border: 1px solid var(--hynix-dark-surface, #0F3460);
}
.aiops-card .card-header {
  background: var(--hynix-dark-surface, #0F3460);
  border-bottom: 1px solid rgba(255, 109, 0, 0.3);
  color: #fff;
}
.aiops-scroll {
  max-height: 420px;
  overflow-y: auto;
}
.aiops-timeline {
  position: relative;
  padding-left: 24px;
}
.aiops-timeline::before {
  content: '';
  position: absolute;
  left: 8px;
  top: 0;
  bottom: 0;
  width: 2px;
  background: var(--hynix-dark-surface, #0F3460);
}
.aiops-timeline-item {
  position: relative;
  padding-bottom: 16px;
}
.aiops-timeline-dot {
  position: absolute;
  left: -20px;
  top: 4px;
  width: 12px;
  height: 12px;
  border-radius: 50%;
  border: 2px solid var(--hynix-dark-card, #16213E);
}
.dot-ticket {
  background: var(--hynix-red, #D32F2F);
}
.dot-change {
  background: var(--hynix-orange, #FF6D00);
}
.aiops-timeline-content {
  padding: 8px 12px;
  background: rgba(255, 255, 255, 0.03);
  border-radius: 6px;
  border-left: 3px solid transparent;
}
.aiops-timeline-item:hover .aiops-timeline-content {
  background: rgba(255, 109, 0, 0.06);
}
</style>
