<template>
  <nav class="navbar navbar-dark aiops-navbar px-3">
    <div class="container-fluid">
      <span class="navbar-brand fw-bold">
        <i class="bi bi-cpu me-2"></i>AIOps 반도체 관리자 대시보드
      </span>
      <div class="d-flex align-items-center gap-3">
        <select v-model="selectedFactory" class="form-select form-select-sm aiops-select">
          <option value="ALL">전체 공장</option>
          <option v-for="f in factories" :key="f.id" :value="f.id">{{ f.name }}</option>
        </select>
        <span class="position-relative">
          <i class="bi bi-bell-fill text-warning fs-5"></i>
          <span v-if="critCount > 0" class="position-absolute top-0 start-100 translate-middle badge rounded-pill bg-danger">
            {{ critCount }}
          </span>
        </span>
        <span class="text-light small opacity-75" style="white-space: nowrap;">{{ currentTime }}</span>
      </div>
    </div>
  </nav>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useAiOps } from '../../stores/aiops'

const { factories, critCount } = useAiOps()

const selectedFactory = defineModel('selectedFactory', { default: 'ALL' })
const currentTime = ref('')
let timer = null

const updateTime = () => {
  const now = new Date()
  const yyyy = now.getFullYear()
  const mm   = String(now.getMonth() + 1).padStart(2, '0')
  const dd   = String(now.getDate()).padStart(2, '0')
  const hh   = String(now.getHours()).padStart(2, '0')
  const mi   = String(now.getMinutes()).padStart(2, '0')
  const ss   = String(now.getSeconds()).padStart(2, '0')
  currentTime.value = `${yyyy}년 ${Number(mm)}월 ${Number(dd)}일 ${hh}시 ${mi}분 ${ss}초`
}

onMounted(() => {
  updateTime()
  timer = setInterval(updateTime, 1000)
})

onUnmounted(() => {
  clearInterval(timer)
})
</script>

<style scoped>
.aiops-navbar {
  background: var(--hynix-dark, #1A1A2E);
  border-bottom: 3px solid var(--hynix-orange, #FF6D00);
}
.aiops-select {
  background-color: var(--hynix-dark-card, #16213E);
  color: #fff;
  border-color: var(--hynix-dark-surface, #0F3460);
  min-width: 140px;
}
.aiops-select:focus {
  border-color: var(--hynix-orange, #FF6D00);
  box-shadow: 0 0 0 0.2rem rgba(255, 109, 0, 0.25);
}
</style>
