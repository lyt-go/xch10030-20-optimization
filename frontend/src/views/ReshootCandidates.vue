<template>
  <section class="page" data-module="reshoot-candidates">
    <header class="page-head">
      <div>
        <h2>复拍候选清单</h2>
        <p class="page-desc">按用途一次查清可继续引用与仍需补拍的图像，不必反复翻查采集任务记录。</p>
      </div>
    </header>

    <form class="filter-bar" @submit.prevent="reload">
      <label class="filter-item">
        <span>关联藏品</span>
        <input v-model="query.artifact" data-testid="filter-artifact" placeholder="如：青花瓷瓶" />
      </label>
      <label class="filter-item">
        <span>所需视角</span>
        <input v-model="query.view" data-testid="filter-view" placeholder="如：正面" />
      </label>
      <label class="filter-item">
        <span>用途目的</span>
        <input v-model="query.purpose" data-testid="filter-purpose" placeholder="如：刊用" />
      </label>
      <label class="filter-item">
        <span>研究角色</span>
        <select v-model="query.role" data-testid="filter-role">
          <option value="master">授权研究员（可看母版）</option>
          <option value="thumbnail">缩略图研究者（仅预览）</option>
        </select>
      </label>
      <button class="btn" data-testid="query" type="submit">查询</button>
    </form>

    <form class="filter-bar" @submit.prevent="loadPublicationSources">
      <label class="filter-item">
        <span>学术成果选图源（成果ID）</span>
        <input v-model="researchId" data-testid="filter-research-id" placeholder="如：2" />
      </label>
      <button class="btn" data-testid="query-research" type="submit">读成果候选清单</button>
      <span v-if="researchTitle" class="muted">{{ researchTitle }}</span>
    </form>

    <p v-if="errorMessage" class="error-text">{{ errorMessage }}</p>

    <template v-if="result">
      <div class="stat-row">
        <article class="stat-card">
          <span class="stat-label">可继续引用</span>
          <strong class="stat-value">{{ result.summary.citable_count }}</strong>
        </article>
        <article class="stat-card">
          <span class="stat-label">仍需补拍</span>
          <strong class="stat-value" style="color:#d97706">{{ result.summary.need_reshoot_count }}</strong>
        </article>
        <article class="stat-card">
          <span class="stat-label">未确认申请</span>
          <strong class="stat-value">{{ result.summary.open_request_count }}</strong>
        </article>
        <article class="stat-card">
          <span class="stat-label">需补拍任务</span>
          <strong class="stat-value">{{ result.summary.pending_task_count }}</strong>
        </article>
      </div>

      <section class="dash-section">
        <h3>可继续引用</h3>
        <div class="table-scroll"><table class="data-table">
          <thead>
            <tr>
              <th>ID</th><th>关联藏品</th><th>视角</th><th>图像级别</th><th>刊用状态</th>
              <th>采集设备</th><th>采集日期</th><th>设备现状</th><th>存储路径</th><th>证明材料</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in result.citable" :key="String(item.id)" :data-testid="`citable-${item.id}`">
              <td>{{ item.id }}</td>
              <td>{{ item.关联藏品 }}</td>
              <td>{{ item.视角 }}</td>
              <td>{{ item.图像级别 }}</td>
              <td>{{ item.刊用状态 }}</td>
              <td>{{ item.出处.采集设备 }}</td>
              <td>{{ item.出处.采集日期 || '—' }}</td>
              <td>
                {{ item.出处.设备现状 }}
                <span v-if="item.出处.出处说明" class="muted" :title="item.出处.出处说明">（出处有效）</span>
              </td>
              <td>{{ item.存储路径 }}</td>
              <td>{{ item.证明材料 || '—' }}</td>
            </tr>
            <tr v-if="!result.citable.length">
              <td colspan="10" class="empty-state">当前条件下暂无可继续引用的图像</td>
            </tr>
          </tbody>
        </table></div>
      </section>

      <section class="dash-section">
        <h3>仍需补拍</h3>
        <div class="table-scroll"><table class="data-table">
          <thead>
            <tr>
              <th>ID</th><th>关联藏品</th><th>视角</th><th>图像级别</th><th>合规标记</th><th>复拍原因</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(item, index) in result.need_reshoot" :key="item.id ?? `gap-${index}`" :data-testid="`need-${item.id ?? index}`">
              <td>{{ item.id ?? '—' }}</td>
              <td>{{ item.关联藏品 }}</td>
              <td>{{ item.视角 }}</td>
              <td>{{ item.图像级别 || '—' }}</td>
              <td>{{ item.合规标记 || '—' }}</td>
              <td>{{ item.复拍原因 }}</td>
            </tr>
            <tr v-if="!result.need_reshoot.length">
              <td colspan="6" class="empty-state">当前条件下没有仍需补拍的图像</td>
            </tr>
          </tbody>
        </table></div>
      </section>

      <section class="dash-section">
        <h3>未确认的复拍申请</h3>
        <div class="table-scroll"><table class="data-table">
          <thead>
            <tr>
              <th>ID</th><th>申请人</th><th>用途目的</th><th>所需视角</th><th>关联计划</th>
              <th>状态</th><th>预约状态</th><th>开柜时段</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="req in result.open_requests" :key="req.id" :data-testid="`request-${req.id}`">
              <td>{{ req.id }}</td>
              <td>{{ req.申请人 }}</td>
              <td>{{ req.用途目的 }}</td>
              <td>{{ req.所需视角 }}</td>
              <td>{{ req.关联计划 }}</td>
              <td>{{ req.status }}</td>
              <td>{{ req.预约状态 }}</td>
              <td>{{ req.开柜时段 }}</td>
            </tr>
            <tr v-if="!result.open_requests.length">
              <td colspan="8" class="empty-state">暂无未确认的复拍申请</td>
            </tr>
          </tbody>
        </table></div>
      </section>
    </template>
  </section>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'

import { fetchJson } from '@/api/client'

interface Provenance {
  采集设备: string
  采集日期: string
  设备现状: string
  出处有效: boolean
  出处说明: string
}

interface CandidateItem {
  id: number | null
  关联藏品: string
  视角: string
  图像级别: string
  合规标记: string
  刊用状态: string
  存储路径?: string
  证明材料?: string
  复拍原因?: string
  出处: Provenance
}

interface OpenRequest {
  id: number
  申请人: string
  用途目的: string
  所需视角: string
  关联计划: string
  status: string
  预约状态: string
  开柜时段: string
}

interface CandidateResult {
  citable: CandidateItem[]
  need_reshoot: CandidateItem[]
  open_requests: OpenRequest[]
  summary: {
    citable_count: number
    need_reshoot_count: number
    open_request_count: number
    pending_task_count: number
  }
}

const query = reactive({ artifact: '青花瓷瓶', view: '正面', purpose: '刊用', role: 'master' })
const result = ref<CandidateResult | null>(null)
const errorMessage = ref('')
const researchId = ref('')
const researchTitle = ref('')

async function reload() {
  errorMessage.value = ''
  try {
    const params = new URLSearchParams()
    if (query.artifact) params.set('artifact', query.artifact)
    if (query.view) params.set('view', query.view)
    if (query.purpose) params.set('purpose', query.purpose)
    params.set('role', query.role)
    result.value = await fetchJson<CandidateResult>(`/api/cross/reshoot-candidates?${params}`)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '复拍候选清单读取失败'
  }
}

async function loadPublicationSources() {
  errorMessage.value = ''
  researchTitle.value = ''
  if (!researchId.value.trim()) {
    errorMessage.value = '请先填写成果ID'
    return
  }
  try {
    const payload = await fetchJson<{
      research?: { 成果标题?: string }
      sources?: CandidateResult
      error?: string
    }>(`/api/cross/publication-sources?research_id=${encodeURIComponent(researchId.value.trim())}`)
    if (payload.error || !payload.sources) throw new Error(payload.error || '成果不存在')
    researchTitle.value = `成果：${payload.research?.成果标题 ?? ''}`
    result.value = payload.sources
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '成果图源读取失败'
  }
}

onMounted(reload)
</script>

<style scoped>
.dash-section {
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 16px;
  margin-bottom: 20px;
}
.dash-section h3 { margin: 0 0 12px; font-size: 16px; }
.muted { color: var(--muted); font-size: 12px; }
</style>
