<template>
  <div class="card aiops-card h-100">
    <div class="card-header fw-bold">
      <i class="bi bi-building me-2"></i>공장 현황
    </div>
    <div class="card-body">
      <div class="row g-3">
        <div v-for="f in factoryStats" :key="f.id" class="col-12 col-md-4">
          <div class="aiops-factory-card p-3 rounded-3">
            <div class="d-flex align-items-center justify-content-between mb-2">
              <span class="fw-bold text-light">{{ f.name }}</span>
              <span class="badge" :class="f.statusClass">{{ f.status }}</span>
            </div>
            <div class="row g-2 mb-2 text-center">
              <div class="col-4">
                <div class="fs-5 fw-bold text-info">{{ f.eqCount }}</div>
                <div class="small text-secondary">장비</div>
              </div>
              <div class="col-4">
                <div class="fs-5 fw-bold text-warning">{{ f.alertCount }}</div>
                <div class="small text-secondary">알림</div>
              </div>
              <div class="col-4">
                <div class="fs-5 fw-bold" :class="f.downCount > 0 ? 'text-danger' : 'text-success'">{{ f.downCount }}</div>
                <div class="small text-secondary">장애</div>
              </div>
            </div>
            <div class="small text-secondary mb-1">평균 가동률</div>
            <div class="progress" style="height: 8px;">
              <div class="progress-bar"
                :class="f.avgUptime != null ? (f.avgUptime >= 90 ? 'bg-success' : f.avgUptime >= 70 ? 'bg-warning' : 'bg-danger') : 'bg-secondary'"
                :style="{ width: (f.avgUptime ?? 0) + '%' }"></div>
            </div>
            <div class="small text-end text-secondary mt-1">
              {{ f.avgUptime != null ? f.avgUptime.toFixed(1) + '%' : 'N/A' }}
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

const { factories, equipment, logs } = useAiOps()

const factoryStats = computed(() =>
  factories.value.map(f => {
    const fid = f.factory_id || f.id
    const eqs = equipment.value.filter(e => (e.factory_id || e.factory) === fid)
    const alertCount = logs.value.filter(l => (l.factory_id || l.factory) === fid && (l.severity === 'CRIT' || l.severity === 'WARN')).length
    const downCount = eqs.filter(e => e.status === 'DOWN').length
    // uptime은 API에서 null 반환 — 데이터 있는 장비만 평균 계산
    const withUptime = eqs.filter(e => e.uptime != null)
    const avgUptime = withUptime.length > 0
      ? withUptime.reduce((s, e) => s + e.uptime, 0) / withUptime.length
      : null
    const statusClass = downCount > 0 ? 'bg-danger' : alertCount > 3 ? 'bg-warning text-dark' : 'bg-success'
    const status = downCount > 0 ? '장애' : alertCount > 3 ? '경고' : '정상'
    return { ...f, id: fid, name: f.factory_name || f.name, eqCount: eqs.length, alertCount, downCount, avgUptime, statusClass, status }
  })
)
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
.aiops-factory-card {
  background: rgba(15, 52, 96, 0.5);
  border: 1px solid rgba(255, 109, 0, 0.15);
}
.progress {
  background: rgba(255, 255, 255, 0.1);
}
</style>
