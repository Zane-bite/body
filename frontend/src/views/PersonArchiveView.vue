<template>
  <div v-loading="loading">
    <el-breadcrumb separator=">" class="crumb">
      <el-breadcrumb-item :to="{ path: '/library' }">人物库</el-breadcrumb-item>
      <el-breadcrumb-item>人物档案</el-breadcrumb-item>
    </el-breadcrumb>

    <template v-if="person">
      <div class="profile-card">
        <div class="profile-top">
          <div class="profile-left">
            <div class="avatar">{{ (person.name || '?').charAt(0) }}</div>
            <div class="profile-main">
              <div class="profile-name">{{ person.name }}</div>
              <div class="profile-sub">{{ subLine }}</div>
            </div>
          </div>
          <div class="profile-tags">
            <span
              class="tag tag-focus"
              :class="{ 'tag-focus-off': !focused }"
              role="button"
              tabindex="0"
              :title="focused ? '点击取消重点关注' : '点击设为重点关注'"
              @click="toggleFocus"
            >{{ focused ? '重点关注' : '设为关注' }}</span>
            <span v-if="person.status === 'confirmed'" class="tag tag-ok">档案已确认</span>
            <span v-else class="tag tag-draft">档案更新中</span>
          </div>
        </div>
        <div class="metrics">
          <div class="metric">
            <div class="metric-label">观点记录</div>
            <div class="metric-value">{{ opinionCount }}</div>
          </div>
          <div class="metric">
            <div class="metric-label">关联人物</div>
            <div class="metric-value">{{ relatedCount }}</div>
          </div>
          <div class="metric">
            <div class="metric-label">来源文献</div>
            <div class="metric-value">{{ materialCount }}</div>
          </div>
          <div class="metric">
            <div class="metric-label">立场倾向</div>
            <div class="metric-value metric-stance">{{ person.political_positioning || '未标注' }}</div>
          </div>
        </div>
      </div>

      <div class="detail-grid">
        <div class="panel">
          <div class="panel-title">
            <el-icon><ChatSquare /></el-icon>最新观点摘录
          </div>
          <template v-if="latestOpinion">
            <div class="quote">"{{ latestOpinion.key_quote || latestOpinion.summary }}"</div>
            <div class="quote-source">
              来源：{{ latestOpinion.source_platform || '未记录' }}
              <template v-if="latestOpinion.source_published_at"> · {{ latestOpinion.source_published_at }}</template>
              · {{ reviewLabel(latestOpinion.review_status) }}
            </div>
          </template>
          <div v-else class="empty-text">暂无观点记录</div>
          <el-button link type="primary" class="panel-link" @click="$router.push(`/opinions/${person.id}`)">
            查看全部观点<el-icon><ArrowRight /></el-icon>
          </el-button>
        </div>

        <div class="panel panel-network" @click="$router.push(`/network?person_id=${person.id}`)">
          <div class="panel-title">
            <el-icon><Share /></el-icon>关系网络
          </div>
          <svg v-if="miniNodes.length" viewBox="0 0 180 100" class="mini-net" aria-hidden="true">
            <line
              v-for="node in miniNodes"
              :key="'l' + node.id"
              :x1="90" :y1="50" :x2="node.x" :y2="node.y"
              stroke="#B8C7DC" stroke-width="1"
            />
            <circle cx="90" cy="50" r="13" fill="#0C2340" />
            <circle
              v-for="node in miniNodes"
              :key="'c' + node.id"
              :cx="node.x" :cy="node.y" r="8"
              fill="#E4E9F0" stroke="#1D4E89" stroke-width="1"
            />
            <text x="90" y="54" text-anchor="middle" fill="#F5F3EC" font-size="9">{{ (person.name || '?').charAt(0) }}</text>
          </svg>
          <div v-else class="empty-text">暂无关系记录</div>
          <div class="panel-link">
            共 {{ relatedCount }} 位关联人物，点击查看完整网络
          </div>
        </div>
      </div>

      <div class="actions">
        <el-button @click="$router.push(`/persons/${person.id}`)">编辑完整档案</el-button>
        <el-button @click="$router.push(`/report/${person.id}`)">画像与报告</el-button>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getPerson, getOpinions, getOpinionMaterials, getEgoNetwork, updatePerson } from '@/api'

const route = useRoute()
const personId = computed(() => Number(route.params.id))
const loading = ref(false)
const person = ref<any>(null)
const opinionCount = ref(0)
const latestOpinion = ref<any>(null)
const materialCount = ref(0)
const relatedCount = ref(0)
const miniNodes = ref<any[]>([])

const subLine = computed(() =>
  [person.value?.nationality, person.value?.current_position, person.value?.party]
    .filter(Boolean).join(' · ') || '暂无基础信息'
)

const focused = computed(() =>
  (person.value?.tags || '').split(',').map((t: string) => t.trim()).includes('重点关注')
)

function reviewLabel(status: string) {
  return { approved: '已审核通过', source_verified: '来源已核实', ai_draft: 'AI 草稿待审' }[status] || status || '未审核'
}

async function toggleFocus() {
  if (!person.value) return
  const tags = (person.value.tags || '').split(',').map((t: string) => t.trim()).filter(Boolean)
  const next = focused.value ? tags.filter((t: string) => t !== '重点关注') : [...tags, '重点关注']
  try {
    await updatePerson(person.value.id, { name: person.value.name, tags: next.join(',') })
    person.value.tags = next.join(',')
    ElMessage.success(focused.value ? '已设为重点关注' : '已取消重点关注')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '操作失败')
  }
}

function layoutMiniNodes(neighbors: any[]) {
  const shown = neighbors.slice(0, 6)
  return shown.map((node, index) => {
    const angle = (Math.PI * 2 * index) / shown.length - Math.PI / 2
    return {
      id: node.id,
      x: Math.round(90 + Math.cos(angle) * 55),
      y: Math.round(50 + Math.sin(angle) * 34),
    }
  })
}

async function load() {
  loading.value = true
  try {
    const [personRes, opinionsRes, materialsRes, networkRes] = await Promise.all([
      getPerson(personId.value),
      getOpinions(personId.value),
      getOpinionMaterials(personId.value).catch(() => ({ data: [] })),
      getEgoNetwork(personId.value, { include_external: true }).catch(() => ({ data: null })),
    ])
    person.value = personRes.data
    const opinions = opinionsRes.data || []
    opinionCount.value = opinions.length
    latestOpinion.value = opinions[0] || null
    materialCount.value = (materialsRes.data || []).length
    if (networkRes.data?.nodes) {
      const neighbors = networkRes.data.nodes.filter((n: any) => n.node_type !== 'center')
      relatedCount.value = neighbors.length
      miniNodes.value = layoutMiniNodes(neighbors)
    }
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '人物档案加载失败')
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.crumb { margin-bottom: 14px; font-size: 12px; }

.profile-card {
  background: #FFFFFF;
  border: 0.5px solid var(--tt-border);
  border-radius: 6px;
  padding: 16px 18px;
  margin-bottom: 12px;
}
.profile-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  flex-wrap: wrap;
}
.profile-left {
  display: flex;
  gap: 12px;
  flex: 1 1 280px;
  min-width: min(100%, 280px);
}
.avatar {
  width: 46px;
  height: 46px;
  flex-shrink: 0;
  border-radius: 4px;
  background: var(--tt-navy-tint);
  color: var(--tt-navy);
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: var(--tt-font-serif);
  font-size: 18px;
}
.profile-main {
  min-width: 0;
  flex: 1;
}
.profile-name {
  font-family: var(--tt-font-serif);
  font-size: 18px;
  line-height: 1.35;
  color: var(--tt-ink);
  overflow-wrap: anywhere;
}
.profile-sub {
  font-size: 12px;
  line-height: 1.5;
  color: var(--tt-ink-muted);
  margin-top: 3px;
  overflow-wrap: anywhere;
}

.profile-tags {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  justify-content: flex-end;
  flex: 0 1 auto;
  max-width: 100%;
}
.tag {
  display: inline-flex;
  align-items: center;
  min-height: 22px;
  font-size: 11px;
  line-height: 1.2;
  padding: 3px 10px;
  border-radius: 3px;
  white-space: nowrap;
}
.tag-focus {
  background: var(--tt-navy-tint);
  color: var(--tt-navy-light);
  cursor: pointer;
  transition: border-color 0.15s ease, background-color 0.15s ease, color 0.15s ease;
}
.tag-focus:hover {
  background: #D7E0EA;
  color: var(--tt-navy);
}
.tag-focus-off { background: transparent; border: 1px dashed var(--tt-border-dark); color: var(--tt-ink-muted); }
.tag-ok { background: #EAF3DE; color: #3B6D11; }
.tag-draft { background: var(--tt-amber-tint); color: var(--tt-amber-text); }

.metrics {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(132px, 1fr));
  gap: 10px;
  margin-top: 14px;
  border-top: 0.5px solid var(--tt-border);
  padding-top: 12px;
}
.metric {
  min-width: 0;
}
.metric-label { font-size: 11px; color: var(--tt-ink-muted); }
.metric-value {
  font-family: var(--tt-font-serif);
  font-size: 19px;
  line-height: 1.25;
  color: var(--tt-navy);
  margin-top: 2px;
  overflow-wrap: anywhere;
}
.metric-stance { font-size: 15px; color: var(--tt-ochre); margin-top: 5px; }

.detail-grid {
  display: grid;
  grid-template-columns: 1.4fr 1fr;
  gap: 12px;
}
@media (max-width: 700px) {
  .detail-grid { grid-template-columns: 1fr; }
}
.panel {
  background: #FFFFFF;
  border: 0.5px solid var(--tt-border);
  border-radius: 6px;
  padding: 14px 16px;
  min-width: 0;
}
.panel-network {
  cursor: pointer;
  transition: border-color 0.15s ease, background-color 0.15s ease;
}
.panel-network:hover {
  border-color: var(--tt-navy-light);
  background: #FEFDF9;
}
.panel-title {
  font-size: 12px;
  color: var(--tt-navy);
  letter-spacing: 1px;
  margin-bottom: 10px;
  display: flex;
  align-items: center;
  gap: 6px;
}
.quote {
  font-family: var(--tt-font-serif);
  font-size: 13px;
  line-height: 1.7;
  color: #3A382F;
  border-left: 2px solid var(--tt-navy);
  padding-left: 10px;
  overflow-wrap: anywhere;
}
.quote-source {
  font-size: 11px;
  line-height: 1.5;
  color: var(--tt-ink-muted);
  margin-top: 8px;
  overflow-wrap: anywhere;
}
.empty-text {
  font-size: 13px;
  color: var(--tt-ink-muted);
  padding: 12px 0;
}
.panel-link {
  margin-top: 10px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--tt-ink-muted);
  padding: 0;
}
.mini-net { width: 100%; height: auto; display: block; }

.actions {
  margin-top: 12px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

@media (max-width: 768px) {
  .profile-left {
    flex-basis: 100%;
  }
  .profile-tags {
    justify-content: flex-start;
    width: 100%;
  }
  .metrics {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .detail-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 430px) {
  .profile-card {
    padding: 14px;
  }
  .profile-top {
    gap: 14px;
  }
  .profile-left {
    align-items: flex-start;
    min-width: 0;
  }
  .profile-name {
    font-size: 17px;
  }
  .metrics {
    grid-template-columns: 1fr;
  }
  .panel {
    padding: 13px 14px;
  }
  .actions .el-button {
    flex: 1 1 150px;
    margin-left: 0;
  }
}
</style>
