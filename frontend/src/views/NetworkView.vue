<template>
  <div>
    <el-page-header :icon="null" style="margin-bottom: 16px;">
      <template #content>
        <span>关系网络分析</span>
      </template>
    </el-page-header>

    <el-card shadow="never" style="margin-bottom: 12px;">
      <div class="toolbar">
        <div class="toolbar-item">
          <span class="toolbar-label">中心人物</span>
          <el-select
            v-model="selectedPersonId"
            filterable
            remote
            :remote-method="searchPersons"
            :loading="searching"
            placeholder="搜索并选择人物"
            style="width: 240px;"
            @change="loadNetwork"
          >
            <el-option
              v-for="item in personOptions"
              :key="item.id"
              :label="item.name"
              :value="item.id"
            >
              <span>{{ item.name }}</span>
              <span class="option-sub">{{ item.current_position || item.party || '' }}</span>
            </el-option>
          </el-select>
        </div>
        <div class="toolbar-item">
          <span class="toolbar-label">关系类型</span>
          <el-select
            v-model="selectedRelationTypes"
            multiple
            collapse-tags
            clearable
            placeholder="全部类型"
            style="width: 220px;"
            @change="loadNetwork"
          >
            <el-option
              v-for="(meta, key) in relationMeta"
              :key="key"
              :label="meta.label"
              :value="key"
            />
          </el-select>
        </div>
        <el-checkbox v-model="includeNeighborLinks" @change="loadNetwork">显示关联人物之间的关系</el-checkbox>
        <el-checkbox v-model="includeExternal" @change="loadNetwork">显示库外实体</el-checkbox>
      </div>
    </el-card>

    <el-row :gutter="12" v-loading="loading">
      <el-col :span="17">
        <el-card shadow="never">
          <template #header>
            <div class="graph-header">
              <span>{{ centerName ? centerName + ' 的关系网络' : '关系网络图' }}</span>
              <span class="graph-stats" v-if="stats">
                库内人物 {{ stats.person_count }} · 关系 {{ stats.edge_count }}
              </span>
            </div>
          </template>
          <div v-if="!selectedPersonId" class="empty-hint">
            <el-icon size="42"><Connection /></el-icon>
            <p>从上方选择一位人物，查看其在人物库中的关系网络</p>
          </div>
          <div v-show="selectedPersonId" id="ego-network-container" class="network-canvas"></div>
          <div class="legend" v-if="selectedPersonId">
            <span class="legend-item" v-for="(meta, key) in relationMeta" :key="key">
              <span class="legend-line" :style="{ background: meta.color }"></span>{{ meta.label }}
            </span>
            <span class="legend-item">
              <span class="legend-dot" style="background:#0C2340"></span>中心人物
            </span>
            <span class="legend-item">
              <span class="legend-dot" style="background:#1D4E89"></span>库内人物
            </span>
            <span class="legend-item" v-if="includeExternal">
              <span class="legend-dot" style="background:#888780"></span>库外实体
            </span>
          </div>
        </el-card>
      </el-col>
      <el-col :span="7">
        <el-card shadow="never" v-if="clickedNode" style="margin-bottom: 12px;">
          <template #header>节点信息</template>
          <div class="node-name">{{ clickedNode.label }}</div>
          <div class="node-sub">{{ clickedNode.title || '暂无职务信息' }}</div>
          <div class="node-actions" v-if="clickedNode.person_id && clickedNode.person_id !== selectedPersonId">
            <el-button size="small" type="primary" @click="recenter(clickedNode.person_id)">设为中心</el-button>
            <el-button size="small" @click="$router.push(`/persons/${clickedNode.person_id}`)">查看档案</el-button>
          </div>
          <div class="node-actions" v-else-if="clickedNode.person_id">
            <el-button size="small" @click="$router.push(`/persons/${clickedNode.person_id}`)">查看档案</el-button>
          </div>
        </el-card>
        <el-card shadow="never">
          <template #header>关系明细（{{ relations.length }}）</template>
          <div v-if="!relations.length" class="empty-list">暂无关系记录</div>
          <div v-for="rel in relations" :key="rel.relation_id" class="relation-item">
            <div class="relation-line">
              <span>{{ rel.from_label }}</span>
              <el-tag size="small" :style="tagStyle(rel.relation_type)">{{ rel.relation_label }}</el-tag>
              <span>{{ rel.to_label }}</span>
            </div>
            <div class="relation-meta">
              可信度 {{ Math.round(rel.confidence * 100) }}%
              <template v-if="rel.description"> · {{ rel.description }}</template>
            </div>
            <a v-if="rel.source_url" :href="rel.source_url" target="_blank" class="relation-source">来源链接</a>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Network } from 'vis-network'
import { listPersons, getEgoNetwork } from '@/api'

const route = useRoute()
const searching = ref(false)
const loading = ref(false)
const personOptions = ref<any[]>([])
const selectedPersonId = ref<number | null>(null)
const selectedRelationTypes = ref<string[]>([])
const includeNeighborLinks = ref(true)
const includeExternal = ref(false)
const relationMeta = ref<Record<string, { label: string; color: string }>>({})
const relations = ref<any[]>([])
const stats = ref<any>(null)
const centerName = ref('')
const clickedNode = ref<any>(null)
let network: Network | null = null

function tagStyle(relationType: string) {
  const color = relationMeta.value[relationType]?.color || '#8A8577'
  return { background: 'transparent', border: `1px solid ${color}`, color }
}

async function searchPersons(keyword: string) {
  searching.value = true
  try {
    const res = await listPersons({ search: keyword || undefined, page: 1, page_size: 20 })
    personOptions.value = res.data.items || []
  } catch {
    personOptions.value = []
  } finally {
    searching.value = false
  }
}

async function loadNetwork() {
  if (!selectedPersonId.value) return
  loading.value = true
  clickedNode.value = null
  try {
    const res = await getEgoNetwork(selectedPersonId.value, {
      relation_types: selectedRelationTypes.value.join(',') || undefined,
      include_neighbor_links: includeNeighborLinks.value,
      include_external: includeExternal.value,
    })
    if (!res.data || typeof res.data !== 'object' || !Array.isArray(res.data.nodes)) {
      throw new Error('接口返回格式异常')
    }
    relationMeta.value = res.data.relation_meta || {}
    relations.value = res.data.relations || []
    stats.value = res.data.stats || null
    centerName.value = res.data.center?.name || ''
    await nextTick()
    renderGraph(res.data)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || e.message || '关系网络加载失败')
  } finally {
    loading.value = false
  }
}

function renderGraph(data: any) {
  const container = document.getElementById('ego-network-container')
  if (!container) return
  network?.destroy()
  network = new Network(container, {
    nodes: data.nodes.map((node: any) => ({
      id: node.id,
      label: node.label,
      color: {
        background: node.node_type === 'center' ? node.color : '#E4E9F0',
        border: node.color,
        highlight: { background: node.color, border: '#0C2340' },
      },
      shape: node.node_type === 'center' ? 'star' : 'dot',
      size: node.size,
      borderWidth: 2,
      font: {
        color: node.node_type === 'center' ? '#0C2340' : '#3A382F',
        size: node.node_type === 'center' ? 16 : 13,
        face: 'PingFang SC, Microsoft YaHei, sans-serif',
      },
    })),
    edges: data.edges.map((edge: any) => ({
      id: edge.id,
      from: edge.from,
      to: edge.to,
      label: edge.label,
      color: { color: edge.color, opacity: 0.8 },
      length: edge.length,
      width: 1 + edge.confidence * 3,
      font: { size: 11, color: '#8A8577', strokeWidth: 3, strokeColor: '#FFFFFF' },
      smooth: { type: 'continuous' },
    })),
  }, {
    physics: {
      stabilization: true,
      barnesHut: { springLength: 170, avoidOverlap: 0.6 },
    },
    interaction: { hover: true },
  })
  network.on('click', (params: any) => {
    const nodeId = params.nodes?.[0]
    if (!nodeId) {
      clickedNode.value = null
      return
    }
    clickedNode.value = data.nodes.find((item: any) => item.id === nodeId) || null
  })
  network.on('doubleClick', (params: any) => {
    const nodeId = params.nodes?.[0]
    if (!nodeId) return
    const node = data.nodes.find((item: any) => item.id === nodeId)
    if (node?.person_id && node.person_id !== selectedPersonId.value) {
      recenter(node.person_id)
    }
  })
}

async function recenter(personId: number) {
  if (!personOptions.value.some(item => item.id === personId)) {
    await searchPersons('')
  }
  selectedPersonId.value = personId
  await loadNetwork()
}

onMounted(async () => {
  await searchPersons('')
  const initialId = Number(route.query.person_id)
  if (initialId) {
    selectedPersonId.value = initialId
    await loadNetwork()
  }
})

onBeforeUnmount(() => {
  network?.destroy()
  network = null
})
</script>

<style scoped>
.toolbar { display: flex; align-items: center; gap: 20px; flex-wrap: wrap; }
.toolbar-item { display: flex; align-items: center; gap: 8px; }
.toolbar-label { font-size: 13px; color: var(--tt-ink-soft); white-space: nowrap; }
.option-sub { float: right; font-size: 12px; color: var(--tt-ink-muted); }

.graph-header { display: flex; align-items: center; justify-content: space-between; }
.graph-stats { font-size: 12px; color: var(--tt-ink-muted); font-family: var(--tt-font-sans); }

.network-canvas { height: 520px; }
.empty-hint {
  height: 520px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  color: var(--tt-ink-muted);
  font-size: 14px;
}

.legend { display: flex; flex-wrap: wrap; gap: 14px; padding-top: 10px; border-top: 0.5px solid var(--tt-border); }
.legend-item { display: inline-flex; align-items: center; gap: 5px; font-size: 12px; color: var(--tt-ink-soft); }
.legend-line { width: 16px; height: 3px; border-radius: 2px; display: inline-block; }
.legend-dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }

.node-name { font-family: var(--tt-font-serif); font-size: 16px; color: var(--tt-navy); }
.node-sub { font-size: 12px; color: var(--tt-ink-muted); margin: 4px 0 10px; }
.node-actions { display: flex; gap: 8px; }

.empty-list { font-size: 13px; color: var(--tt-ink-muted); padding: 8px 0; }
.relation-item { padding: 10px 0; border-bottom: 0.5px solid var(--tt-border); }
.relation-item:last-child { border-bottom: none; }
.relation-line { display: flex; align-items: center; gap: 6px; font-size: 13px; color: var(--tt-ink); flex-wrap: wrap; }
.relation-meta { font-size: 12px; color: var(--tt-ink-muted); margin-top: 4px; }
.relation-source { font-size: 12px; color: var(--tt-navy-light); }
</style>
