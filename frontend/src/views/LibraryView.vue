<template>
  <div>
    <div class="library-header">
      <h2 class="library-title">人物库</h2>
      <div class="library-tools">
        <el-input
          v-model="keyword"
          class="library-search"
          placeholder="搜索姓名、国籍、党派、职务"
          clearable
          @input="onSearch"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-button :type="showAdvanced ? 'primary' : 'default'" plain @click="showAdvanced = !showAdvanced">
          <el-icon><Operation /></el-icon>高级筛选
        </el-button>
      </div>
    </div>

    <el-card v-show="showAdvanced" shadow="never" class="advanced-card">
      <div class="advanced-grid">
        <el-form-item label="国家 / 地区">
          <el-input v-model="filters.nationality" clearable placeholder="如：美国、欧盟、俄罗斯" @change="applyAdvanced" />
        </el-form-item>
        <el-form-item label="政党 / 派系">
          <el-input v-model="filters.party" clearable placeholder="如：共和党、民主党、保守派" @change="applyAdvanced" />
        </el-form-item>
        <el-form-item label="职务 / 身份">
          <el-input v-model="filters.position_type" clearable placeholder="如：参议员、顾问、部长" @change="applyAdvanced" />
        </el-form-item>
        <el-form-item label="委员会 / 机构">
          <el-input v-model="filters.committee_keyword" clearable placeholder="如：外交委员会、司法部" @change="applyAdvanced" />
        </el-form-item>
        <el-form-item label="所属组织">
          <el-input v-model="filters.organization" clearable placeholder="智库、企业、基金会等" @change="applyAdvanced" />
        </el-form-item>
        <el-form-item label="政治定位">
          <el-select v-model="filters.political_positioning" clearable filterable allow-create default-first-option placeholder="选择或输入" @change="applyAdvanced">
            <el-option label="保守派" value="保守派" />
            <el-option label="温和派" value="温和派" />
            <el-option label="进步派" value="进步派" />
            <el-option label="中间派" value="中间派" />
          </el-select>
        </el-form-item>
        <el-form-item label="治理 / 行动风格">
          <el-select v-model="filters.governing_style" clearable filterable allow-create default-first-option placeholder="选择或输入" @change="applyAdvanced">
            <el-option label="党内忠诚型" value="党内忠诚型" />
            <el-option label="跨党合作型" value="跨党合作型" />
            <el-option label="独立路线型" value="独立路线型" />
            <el-option label="安全鹰派" value="安全鹰派" />
            <el-option label="多边主义者" value="多边主义者" />
          </el-select>
        </el-form-item>
        <el-form-item label="核心议题">
          <el-select v-model="filters.core_issue_tag" clearable filterable allow-create default-first-option placeholder="如：对华政策、贸易、国防" @change="applyAdvanced">
            <el-option v-for="item in issueOptions" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
        <el-form-item label="背景标签">
          <el-select v-model="filters.background_tag" clearable filterable allow-create default-first-option placeholder="如：法律背景、智库、军方" @change="applyAdvanced">
            <el-option v-for="item in backgroundOptions" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
        <el-form-item label="研究标签组合">
          <el-select
            v-model="filters.research_tags"
            multiple
            filterable
            allow-create
            default-first-option
            collapse-tags
            collapse-tags-tooltip
            placeholder="如：对华强硬、对俄鹰派、多边主义者"
            @change="applyAdvanced"
          >
            <el-option v-for="item in researchTagOptions" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
      </div>
      <div class="advanced-footer">
        <div class="active-filters" v-if="activeFilterLabels.length">
          <span class="active-label">已筛选</span>
          <el-tag v-for="item in activeFilterLabels" :key="item" size="small">{{ item }}</el-tag>
        </div>
        <div class="advanced-actions">
          <el-button size="small" @click="resetAdvanced">重置筛选</el-button>
          <el-button size="small" type="primary" @click="applyAdvanced">应用筛选</el-button>
        </div>
      </div>
    </el-card>

    <div v-loading="loading">
      <el-empty
        v-if="!loading && !persons.length"
        class="library-empty"
        description="人物库暂无记录，可先到「录入与提取」添加人物"
      />
      <div v-else class="person-grid">
        <div
          v-for="person in persons"
          :key="person.id"
          class="person-card"
          @click="$router.push(`/library/${person.id}`)"
        >
          <div class="person-card-top">
            <div class="avatar">{{ (person.name || '?').charAt(0) }}</div>
            <div class="person-card-info">
              <div class="person-name">{{ person.name }}</div>
              <div class="person-sub">{{ subLine(person) }}</div>
            </div>
          </div>
          <div class="person-card-tags">
            <span v-if="isFocused(person)" class="tag tag-focus">重点关注</span>
            <span v-if="person.status === 'confirmed'" class="tag tag-ok">档案已确认</span>
            <span v-else class="tag tag-draft">档案更新中</span>
            <span v-for="tag in displayTags(person)" :key="tag" class="tag tag-research">{{ tag }}</span>
          </div>
        </div>
      </div>

      <div class="pager" v-if="total > pageSize">
        <el-pagination
          layout="prev, pager, next, total"
          :total="total"
          :page-size="pageSize"
          :current-page="page"
          @current-change="onPageChange"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { listPersons } from '@/api'

const keyword = ref('')
const showAdvanced = ref(false)
const persons = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = 24
const loading = ref(false)
let searchTimer: ReturnType<typeof setTimeout> | null = null

const issueOptions = ['对华政策', '对俄政策', '国防预算', '盟友关系', '贸易', '移民', '气候变化', '能源政策', '财政预算']
const backgroundOptions = ['法律背景', '商业背景', '学术背景', '军事背景', '智库', '企业', '基金会', '媒体']
const researchTagOptions = ['对华强硬', '对俄鹰派', '安全鹰派', '经济自由派', '多边主义者', '孤立主义者', '跨党合作型', '党内忠诚型']

const filters = reactive({
  nationality: '',
  party: '',
  position_type: '',
  committee_keyword: '',
  organization: '',
  political_positioning: '',
  governing_style: '',
  core_issue_tag: '',
  background_tag: '',
  research_tags: [] as string[],
})

const activeFilterLabels = computed(() => {
  const labels: string[] = []
  const mapping: Record<string, string> = {
    nationality: '国家/地区',
    party: '政党/派系',
    position_type: '职务',
    committee_keyword: '委员会',
    organization: '组织',
    political_positioning: '政治定位',
    governing_style: '风格',
    core_issue_tag: '议题',
    background_tag: '背景',
  }
  for (const [key, label] of Object.entries(mapping)) {
    const value = (filters as any)[key]
    if (value) labels.push(`${label}: ${value}`)
  }
  if (filters.research_tags.length) labels.push(`研究标签: ${filters.research_tags.join(' / ')}`)
  return labels
})

function subLine(person: any) {
  return [person.nationality, person.current_position, person.party]
    .filter(Boolean).join(' · ') || '暂无基础信息'
}

function isFocused(person: any) {
  return (person.tags || '').split(',').map((t: string) => t.trim()).includes('重点关注')
}

function splitTags(value?: string) {
  return (value || '').split(',').map((tag: string) => tag.trim()).filter(Boolean)
}

function displayTags(person: any) {
  return [
    person.political_positioning,
    person.governing_style,
    ...splitTags(person.core_issue_tags),
    ...splitTags(person.background_tags),
    ...splitTags(person.tags).filter((tag: string) => tag !== '重点关注'),
  ].filter(Boolean).slice(0, 4)
}

function buildParams() {
  const params: Record<string, any> = {
    search: keyword.value || undefined,
    page: page.value,
    page_size: pageSize,
  }
  for (const [key, value] of Object.entries(filters)) {
    if (Array.isArray(value)) {
      if (value.length) params[key] = value.join(',')
    } else if (value) {
      params[key] = value
    }
  }
  return params
}

async function load() {
  loading.value = true
  try {
    const res = await listPersons(buildParams())
    persons.value = res.data.items || []
    total.value = res.data.total || 0
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '人物库加载失败')
  } finally {
    loading.value = false
  }
}

function onSearch() {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    page.value = 1
    load()
  }, 300)
}

function onPageChange(p: number) {
  page.value = p
  load()
}

function applyAdvanced() {
  page.value = 1
  load()
}

function resetAdvanced() {
  Object.assign(filters, {
    nationality: '',
    party: '',
    position_type: '',
    committee_keyword: '',
    organization: '',
    political_positioning: '',
    governing_style: '',
    core_issue_tag: '',
    background_tag: '',
    research_tags: [],
  })
  applyAdvanced()
}

onMounted(load)
</script>

<style scoped>
.library-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 18px;
}
.library-tools {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
  min-width: 0;
  flex: 1;
}
.library-title {
  margin: 0;
  flex-shrink: 0;
  font-size: 20px;
  line-height: 1.3;
}
.library-search {
  width: min(360px, 100%);
  flex-shrink: 1;
}
.advanced-card {
  margin-bottom: 16px;
}
.advanced-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 2px 14px;
}
.advanced-grid :deep(.el-form-item) {
  margin-bottom: 14px;
}
.advanced-grid :deep(.el-select) {
  width: 100%;
}
.advanced-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-top: 8px;
  border-top: 0.5px solid var(--tt-border);
}
.active-filters {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  min-width: 0;
}
.active-label {
  font-size: 12px;
  color: var(--tt-ink-muted);
}
.advanced-actions {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}

.person-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 12px;
}
.person-card {
  background: #FFFFFF;
  border: 0.5px solid var(--tt-border);
  border-radius: 6px;
  padding: 16px;
  cursor: pointer;
  min-width: 0;
  transition: border-color 0.15s ease, background-color 0.15s ease;
}
.person-card:hover {
  border-color: var(--tt-navy-light);
  background: #FEFDF9;
}

.person-card-top { display: flex; gap: 12px; align-items: center; }
.avatar {
  width: 44px;
  height: 44px;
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
.person-card-info { min-width: 0; flex: 1; }
.person-name {
  font-family: var(--tt-font-serif);
  font-size: 16px;
  line-height: 1.4;
  color: var(--tt-ink);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.person-sub {
  font-size: 12px;
  color: var(--tt-ink-muted);
  margin-top: 3px;
  line-height: 1.45;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.person-card-tags {
  margin-top: 12px;
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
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
.tag-focus { background: var(--tt-navy-tint); color: var(--tt-navy-light); }
.tag-ok { background: #EAF3DE; color: #3B6D11; }
.tag-draft { background: var(--tt-amber-tint); color: var(--tt-amber-text); }
.tag-research { background: #F6F4EC; color: var(--tt-ink-soft); }

.pager { margin-top: 18px; display: flex; justify-content: center; }
.library-empty {
  background: #FFFFFF;
  border: 0.5px solid var(--tt-border);
  border-radius: 6px;
  padding: 34px 12px;
}

@media (max-width: 700px) {
  .library-header {
    align-items: stretch;
    flex-direction: column;
  }
  .library-tools {
    align-items: stretch;
    flex-direction: column;
  }
  .library-search {
    width: 100%;
  }
  .advanced-footer {
    align-items: stretch;
    flex-direction: column;
  }
  .advanced-actions {
    justify-content: flex-end;
  }
  .person-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 430px) {
  .library-title {
    font-size: 19px;
  }
  .person-card {
    padding: 14px;
  }
}
</style>
