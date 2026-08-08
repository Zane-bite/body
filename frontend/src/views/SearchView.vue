<template>
  <div>
    <el-page-header content="模块二：结构化检索与筛选" :icon="null" class="page-header" />

    <el-card shadow="never" style="margin-top:16px;">
      <el-form label-position="top" :model="filters" @submit.prevent="applyFilters">
        <div class="filter-grid">
          <div class="filter-group">
            <div class="filter-group-title">通用检索</div>
            <el-form-item label="关键词">
              <el-input v-model="filters.search" placeholder="姓名/国籍/党派/职务/关系" clearable />
            </el-form-item>
          </div>

          <div class="filter-group">
            <div class="filter-group-title">人口属性</div>
            <el-form-item label="年龄范围">
              <div class="range-row">
                <el-input-number v-model="filters.age_min" :min="0" :max="120" controls-position="right" placeholder="最小" />
                <span class="range-sep">-</span>
                <el-input-number v-model="filters.age_max" :min="0" :max="120" controls-position="right" placeholder="最大" />
              </div>
            </el-form-item>
            <el-form-item label="性别">
              <el-select v-model="filters.gender" clearable placeholder="全部">
                <el-option label="男" value="男" />
                <el-option label="女" value="女" />
              </el-select>
            </el-form-item>
            <el-form-item label="国籍">
              <el-input v-model="filters.nationality" clearable placeholder="如：美国" />
            </el-form-item>
            <el-form-item label="族裔">
              <el-input v-model="filters.ethnicity" clearable placeholder="如：华裔" />
            </el-form-item>
          </div>

          <div class="filter-group">
            <div class="filter-group-title">政治属性</div>
            <el-form-item label="党派">
              <el-input v-model="filters.party" clearable placeholder="如：民主党" />
            </el-form-item>
            <el-form-item label="职务类型">
              <el-select v-model="filters.position_type" clearable filterable allow-create default-first-option placeholder="如：众议员 / 参议员 / 州长">
                <el-option label="众议员" value="众议员" />
                <el-option label="参议员" value="参议员" />
                <el-option label="州长" value="州长" />
                <el-option label="总统" value="总统" />
                <el-option label="部长" value="部长" />
              </el-select>
            </el-form-item>
            <el-form-item label="选区 / 州">
              <el-input v-model="filters.constituency" clearable placeholder="如：加州第12选区" />
            </el-form-item>
            <el-form-item label="所属院 / 机构">
              <el-input v-model="filters.chamber" clearable placeholder="如：参议院" />
            </el-form-item>
            <el-form-item label="所属委员会">
              <el-input v-model="filters.committee_keyword" clearable placeholder="如：外交委员会" />
            </el-form-item>
          </div>

          <div class="filter-group">
            <div class="filter-group-title">任期属性</div>
            <el-form-item label="首次当选年份">
              <div class="range-row">
                <el-input-number v-model="filters.first_elected_year_min" :min="1900" :max="2100" controls-position="right" placeholder="起始" />
                <span class="range-sep">-</span>
                <el-input-number v-model="filters.first_elected_year_max" :min="1900" :max="2100" controls-position="right" placeholder="结束" />
              </div>
            </el-form-item>
            <el-form-item label="连任次数">
              <div class="range-row">
                <el-input-number v-model="filters.reelection_count_min" :min="0" :max="20" controls-position="right" placeholder="最小" />
                <span class="range-sep">-</span>
                <el-input-number v-model="filters.reelection_count_max" :min="0" :max="20" controls-position="right" placeholder="最大" />
              </div>
            </el-form-item>
            <el-form-item label="任职状态">
              <el-select v-model="filters.incumbent_status" clearable placeholder="全部">
                <el-option label="现任" value="incumbent" />
                <el-option label="前任" value="former" />
              </el-select>
            </el-form-item>
          </div>

          <div class="filter-group">
            <div class="filter-group-title">教育属性</div>
            <el-form-item label="最高学历">
              <el-select v-model="filters.education_degree" clearable filterable allow-create default-first-option placeholder="如：博士 / 硕士 / 学士">
                <el-option label="博士" value="博士" />
                <el-option label="硕士" value="硕士" />
                <el-option label="学士" value="学士" />
                <el-option label="法学博士" value="法学博士" />
                <el-option label="医学博士" value="医学博士" />
              </el-select>
            </el-form-item>
            <el-form-item label="毕业院校">
              <el-input v-model="filters.education_institution" clearable placeholder="如：哈佛大学" />
            </el-form-item>
          </div>

          <div class="filter-group">
            <div class="filter-group-title">数据完整度</div>
            <el-form-item label="字段完整率">
              <div class="range-row">
                <el-input-number v-model="filters.completeness_min" :min="0" :max="100" controls-position="right" placeholder="最小%" />
                <span class="range-sep">-</span>
                <el-input-number v-model="filters.completeness_max" :min="0" :max="100" controls-position="right" placeholder="最大%" />
              </div>
            </el-form-item>
            <el-form-item label="任职机构">
              <el-input v-model="filters.organization" clearable placeholder="如：司法部" />
            </el-form-item>
          </div>
        </div>

        <div class="filter-actions">
          <el-button type="primary" @click="applyFilters"><el-icon><Search /></el-icon> 搜索</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </div>
      </el-form>
    </el-card>

    <el-card shadow="never" style="margin-top:16px;">
      <div class="config-toolbar">
        <div class="toolbar-left">
          <div class="toolbar-stat">
            共 <strong>{{ total }}</strong> 条记录
            <span v-if="selectedIds.length" class="selected-stat">已选 {{ selectedIds.length }} 条</span>
          </div>
          <div v-if="sortSummary" class="sort-summary">
            当前排序：{{ sortSummary }}
          </div>
        </div>
        <div class="toolbar-right">
          <el-button size="small" @click="showColumnDialog = true">
            <el-icon><Operation /></el-icon> 显示列
          </el-button>
          <el-button size="small" @click="showSortDialog = true">
            <el-icon><Sort /></el-icon> 联合排序
          </el-button>
          <el-select v-model="selectedSnapshotName" clearable filterable size="small" placeholder="选择快照" style="width:180px">
            <el-option v-for="item in snapshots" :key="item.name" :label="item.name" :value="item.name" />
          </el-select>
          <el-button size="small" @click="applySnapshot" :disabled="!selectedSnapshotName">应用快照</el-button>
          <el-button size="small" @click="saveSnapshot">
            <el-icon><CollectionTag /></el-icon> 保存快照
          </el-button>
          <el-button size="small" type="danger" plain @click="deleteSnapshot" :disabled="!selectedSnapshotName">删除快照</el-button>
          <el-button
            :disabled="selectedIds.length < 2 || selectedIds.length > 10"
            @click="goCompare"
            type="primary"
            plain
            size="small"
          >
            <el-icon><ScaleToOriginal /></el-icon> 对比选中人物
          </el-button>
          <el-dropdown>
            <el-button type="success" plain size="small">
              <el-icon><Download /></el-icon> 导出 <el-icon><ArrowDown /></el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item @click="doExport('csv')">导出 CSV</el-dropdown-item>
                <el-dropdown-item @click="doExport('excel')">导出 Excel</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>

      <el-table
        :data="persons"
        v-loading="loading"
        @selection-change="onSelectionChange"
        @sort-change="onSortChange"
        stripe
        style="width:100%; margin-top:12px;"
      >
        <el-table-column type="selection" width="40" />
        <el-table-column
          v-for="col in visibleColumnsMeta"
          :key="col.key"
          :prop="col.key"
          :label="col.label"
          :width="col.width"
          :min-width="col.minWidth"
          :sortable="col.sortable ? 'custom' : false"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <template v-if="col.key === 'name'">
              <el-link type="primary" @click="router.push(`/persons/${row.id}`)">{{ row.name }}</el-link>
              <div class="sub-text">{{ row.name_en || '—' }}</div>
            </template>
            <template v-else-if="col.key === 'term_info'">
              <div class="cell-multi">
                <div>首次当选：{{ row.first_elected_year || '—' }}</div>
                <div>连任次数：{{ row.reelection_count ?? '—' }}</div>
                <div>任职状态：{{ incumbentLabel(row.incumbent_status) }}</div>
              </div>
            </template>
            <template v-else-if="col.key === 'profile_info'">
              <div class="cell-multi">
                <div>族裔：{{ row.ethnicity || '—' }}</div>
                <div>选区/机构：{{ row.constituency || '—' }} / {{ row.chamber || '—' }}</div>
                <div>委员会：{{ compactText(row.committee_seats) }}</div>
                <div>教育：{{ row.education_degree || '—' }} / {{ row.education_institution || '—' }}</div>
              </div>
            </template>
            <template v-else-if="col.key === 'social_info'">
              <div class="cell-multi">
                <div>配偶：{{ row.spouse || '—' }}</div>
                <div>盟友：{{ compactText(row.allies) }}</div>
                <div>对手：{{ compactText(row.opponents) }}</div>
              </div>
            </template>
            <template v-else-if="col.key === 'status'">
              <el-tag :type="row.status === 'confirmed' ? 'success' : 'info'" size="small">
                {{ row.status === 'confirmed' ? '已确认' : '草稿' }}
              </el-tag>
            </template>
            <template v-else-if="col.key === 'completeness_rate'">
              <el-tag :type="completenessTagType(row.completeness_rate)" size="small">
                {{ row.completeness_rate }}%
              </el-tag>
            </template>
            <template v-else>
              {{ displayValue(row, col.key) }}
            </template>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="router.push(`/persons/${row.id}`)">
              <el-icon><View /></el-icon> 详情
            </el-button>
            <el-button link type="primary" size="small" @click="router.push(`/opinions/${row.id}`)">
              <el-icon><Document /></el-icon> 观点
            </el-button>
            <el-button link type="danger" size="small" @click="confirmDelete(row)">
              <el-icon><Delete /></el-icon>
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next"
        style="margin-top: 16px; justify-content: flex-end;"
        @change="search"
      />
    </el-card>

    <el-dialog v-model="showColumnDialog" title="自定义显示列" width="520px">
      <el-checkbox-group v-model="visibleColumnKeys" class="column-checks">
        <el-checkbox v-for="col in selectableColumns" :key="col.key" :label="col.key">
          {{ col.label }}
        </el-checkbox>
      </el-checkbox-group>
      <template #footer>
        <el-button @click="resetColumns">恢复默认</el-button>
        <el-button type="primary" @click="showColumnDialog = false">完成</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showSortDialog" title="多字段联合排序" width="560px">
      <div class="sort-builder">
        <div v-for="(item, index) in sortConfigs" :key="index" class="sort-row">
          <el-select v-model="item.field" placeholder="选择字段" style="flex:1">
            <el-option v-for="field in sortableFields" :key="field.key" :label="field.label" :value="field.key" />
          </el-select>
          <el-select v-model="item.order" placeholder="顺序" style="width:120px">
            <el-option label="升序" value="asc" />
            <el-option label="降序" value="desc" />
          </el-select>
          <el-button link type="danger" @click="removeSortConfig(index)" :disabled="sortConfigs.length === 1">删除</el-button>
        </div>
      </div>
      <div class="sort-actions">
        <el-button @click="addSortConfig" :disabled="sortConfigs.length >= 3">新增排序字段</el-button>
        <el-button @click="resetSortConfigs">恢复默认排序</el-button>
      </div>
      <template #footer>
        <el-button @click="showSortDialog = false">取消</el-button>
        <el-button type="primary" @click="applySortConfigs">应用排序</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { comparePersons, deletePerson, exportCsv, exportExcel, listPersons } from '@/api'

const router = useRouter()
const loading = ref(false)
const persons = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const selectedIds = ref<number[]>([])

const SNAPSHOT_KEY = 'person-search-snapshots-v1'

type SortConfig = { field: string; order: 'asc' | 'desc' }
type SnapshotItem = {
  name: string
  filters: Record<string, any>
  visibleColumnKeys: string[]
  sortConfigs: SortConfig[]
}

const allColumns = [
  { key: 'name', label: '姓名', minWidth: 140, sortable: true, required: true, default: true },
  { key: 'gender', label: '性别', width: 80, sortable: true, default: true },
  { key: 'age', label: '年龄', width: 80, sortable: true, default: true },
  { key: 'nationality', label: '国籍', width: 100, sortable: true, default: true },
  { key: 'current_position', label: '当前职务', minWidth: 180, sortable: true, default: true },
  { key: 'party', label: '党派', minWidth: 140, sortable: true, default: true },
  { key: 'birth_date', label: '出生日期', width: 120, sortable: true, default: true },
  { key: 'term_info', label: '任期属性', minWidth: 220, sortable: false, default: true },
  { key: 'profile_info', label: '个人信息', minWidth: 280, sortable: false, default: true },
  { key: 'social_info', label: '社会关系', minWidth: 240, sortable: false, default: true },
  { key: 'status', label: '状态', width: 90, sortable: true, default: true },
  { key: 'completeness_rate', label: '完整率', width: 110, sortable: true, default: true },
  { key: 'first_elected_year', label: '首次当选年份', width: 130, sortable: true, default: false },
  { key: 'reelection_count', label: '连任次数', width: 110, sortable: true, default: false },
  { key: 'incumbent_status', label: '任职状态', width: 110, sortable: true, default: false },
  { key: 'ethnicity', label: '族裔', width: 120, sortable: true, default: false },
  { key: 'constituency', label: '选区/州', minWidth: 160, sortable: true, default: false },
  { key: 'chamber', label: '所属院/机构', minWidth: 140, sortable: true, default: false },
  { key: 'committee_seats', label: '所属委员会', minWidth: 200, sortable: true, default: false },
  { key: 'education_degree', label: '最高学历', width: 120, sortable: true, default: false },
  { key: 'education_institution', label: '毕业院校', minWidth: 180, sortable: true, default: false },
  { key: 'organizations', label: '任职机构', minWidth: 180, sortable: true, default: false },
  { key: 'spouse', label: '配偶', minWidth: 140, sortable: true, default: false },
  { key: 'created_at', label: '录入时间', minWidth: 160, sortable: true, default: false },
] as const

const sortableFields = allColumns.filter(col => col.sortable).map(col => ({ key: col.key, label: col.label }))
const selectableColumns = allColumns.filter(col => !col.required)

const showColumnDialog = ref(false)
const showSortDialog = ref(false)
const visibleColumnKeys = ref<string[]>(allColumns.filter(col => col.default || col.required).map(col => col.key))
const sortConfigs = ref<SortConfig[]>([{ field: 'created_at', order: 'desc' }])
const snapshots = ref<SnapshotItem[]>([])
const selectedSnapshotName = ref('')

const filters = reactive({
  search: '',
  gender: '',
  age_min: undefined as number | undefined,
  age_max: undefined as number | undefined,
  nationality: '',
  ethnicity: '',
  party: '',
  position_type: '',
  constituency: '',
  chamber: '',
  committee_keyword: '',
  first_elected_year_min: undefined as number | undefined,
  first_elected_year_max: undefined as number | undefined,
  reelection_count_min: undefined as number | undefined,
  reelection_count_max: undefined as number | undefined,
  incumbent_status: '',
  education_degree: '',
  education_institution: '',
  organization: '',
  spouse: '',
  ally: '',
  opponent: '',
  completeness_min: undefined as number | undefined,
  completeness_max: undefined as number | undefined,
})

const visibleColumnsMeta = computed(() =>
  allColumns.filter(col => col.required || visibleColumnKeys.value.includes(col.key))
)

const sortSummary = computed(() =>
  sortConfigs.value
    .map(item => {
      const meta = sortableFields.find(field => field.key === item.field)
      return meta ? `${meta.label}${item.order === 'asc' ? '↑' : '↓'}` : ''
    })
    .filter(Boolean)
    .join(' → ')
)

function buildQueryParams() {
  const params: Record<string, any> = {
    page: page.value,
    page_size: pageSize.value,
    sort_by: sortConfigs.value[0]?.field || 'created_at',
    sort_order: sortConfigs.value[0]?.order || 'desc',
    sort_fields: JSON.stringify(sortConfigs.value),
  }
  for (const [key, value] of Object.entries(filters)) {
    if (value !== '' && value !== undefined && value !== null) {
      params[key] = value
    }
  }
  return params
}

async function search() {
  loading.value = true
  try {
    const res = await listPersons(buildQueryParams())
    persons.value = res.data.items
    total.value = res.data.total
  } catch {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

function applyFilters() {
  page.value = 1
  search()
}

function resetFilters() {
  Object.assign(filters, {
    search: '',
    gender: '',
    age_min: undefined,
    age_max: undefined,
    nationality: '',
    ethnicity: '',
    party: '',
    position_type: '',
    constituency: '',
    chamber: '',
    committee_keyword: '',
    first_elected_year_min: undefined,
    first_elected_year_max: undefined,
    reelection_count_min: undefined,
    reelection_count_max: undefined,
    incumbent_status: '',
    education_degree: '',
    education_institution: '',
    organization: '',
    spouse: '',
    ally: '',
    opponent: '',
    completeness_min: undefined,
    completeness_max: undefined,
  })
  page.value = 1
  search()
}

function resetColumns() {
  visibleColumnKeys.value = allColumns.filter(col => col.default || col.required).map(col => col.key)
}

function addSortConfig() {
  sortConfigs.value.push({ field: 'name', order: 'asc' })
}

function removeSortConfig(index: number) {
  sortConfigs.value.splice(index, 1)
}

function resetSortConfigs() {
  sortConfigs.value = [{ field: 'created_at', order: 'desc' }]
}

function applySortConfigs() {
  sortConfigs.value = sortConfigs.value
    .filter(item => item.field)
    .slice(0, 3)
  if (!sortConfigs.value.length) {
    resetSortConfigs()
  }
  page.value = 1
  showSortDialog.value = false
  search()
}

function compactText(value?: string) {
  if (!value) return '—'
  return value.length > 24 ? `${value.slice(0, 24)}...` : value
}

function displayValue(row: any, key: string) {
  const value = row[key]
  if (key === 'incumbent_status') return incumbentLabel(value)
  return value ?? '—'
}

function incumbentLabel(value?: string) {
  if (value === 'incumbent') return '现任'
  if (value === 'former') return '前任'
  return '—'
}

function completenessTagType(rate?: number) {
  if ((rate ?? 0) >= 80) return 'success'
  if ((rate ?? 0) >= 50) return 'warning'
  return 'danger'
}

function onSelectionChange(rows: any[]) {
  selectedIds.value = rows.map(r => r.id)
}

function onSortChange({ prop, order }: any) {
  if (!prop || !order) {
    resetSortConfigs()
  } else {
    sortConfigs.value = [{ field: prop, order: order === 'ascending' ? 'asc' : 'desc' }]
  }
  page.value = 1
  search()
}

async function goCompare() {
  if (selectedIds.value.length < 2 || selectedIds.value.length > 10) {
    ElMessage.warning('请选择 2 到 10 人进行对比')
    return
  }
  try {
    await comparePersons(selectedIds.value.join(','))
    router.push({ path: '/compare', query: { ids: selectedIds.value.join(',') } })
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '对比数据加载失败')
  }
}

async function confirmDelete(row: any) {
  await ElMessageBox.confirm(`确认删除「${row.name}」的记录？`, '删除确认', {
    type: 'warning',
    confirmButtonText: '删除',
    cancelButtonText: '取消',
  })
  await deletePerson(row.id)
  ElMessage.success('已删除')
  search()
}

async function doExport(type: 'csv' | 'excel') {
  try {
    const fn = type === 'csv' ? exportCsv : exportExcel
    const res = await fn(buildQueryParams())
    const url = URL.createObjectURL(new Blob([res.data]))
    const a = document.createElement('a')
    a.href = url
    a.download = type === 'csv' ? 'persons.csv' : 'persons.xlsx'
    a.click()
    URL.revokeObjectURL(url)
  } catch {
    ElMessage.error('导出失败')
  }
}

function loadSnapshots() {
  try {
    const raw = localStorage.getItem(SNAPSHOT_KEY)
    snapshots.value = raw ? JSON.parse(raw) : []
  } catch {
    snapshots.value = []
  }
}

function persistSnapshots() {
  localStorage.setItem(SNAPSHOT_KEY, JSON.stringify(snapshots.value))
}

async function saveSnapshot() {
  const { value } = await ElMessageBox.prompt('请输入快照名称', '保存筛选快照', {
    confirmButtonText: '保存',
    cancelButtonText: '取消',
    inputValidator: (input) => !!input.trim(),
    inputErrorMessage: '快照名称不能为空',
  })
  const snapshot: SnapshotItem = {
    name: value.trim(),
    filters: JSON.parse(JSON.stringify(filters)),
    visibleColumnKeys: [...visibleColumnKeys.value],
    sortConfigs: JSON.parse(JSON.stringify(sortConfigs.value)),
  }
  const index = snapshots.value.findIndex(item => item.name === snapshot.name)
  if (index >= 0) snapshots.value.splice(index, 1, snapshot)
  else snapshots.value.unshift(snapshot)
  persistSnapshots()
  selectedSnapshotName.value = snapshot.name
  ElMessage.success('快照已保存')
}

function applySnapshot() {
  const snapshot = snapshots.value.find(item => item.name === selectedSnapshotName.value)
  if (!snapshot) return
  Object.assign(filters, JSON.parse(JSON.stringify(snapshot.filters)))
  visibleColumnKeys.value = [...snapshot.visibleColumnKeys]
  sortConfigs.value = JSON.parse(JSON.stringify(snapshot.sortConfigs))
  page.value = 1
  search()
  ElMessage.success(`已应用快照：${snapshot.name}`)
}

async function deleteSnapshot() {
  if (!selectedSnapshotName.value) return
  await ElMessageBox.confirm(`删除快照「${selectedSnapshotName.value}」？`, '删除快照', {
    type: 'warning',
  })
  snapshots.value = snapshots.value.filter(item => item.name !== selectedSnapshotName.value)
  persistSnapshots()
  selectedSnapshotName.value = ''
  ElMessage.success('快照已删除')
}

onMounted(() => {
  loadSnapshots()
  search()
})
</script>

<style scoped>
.page-header { margin-bottom: 4px; }
.filter-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 14px;
}
.filter-group {
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 12px;
  background: #fafafa;
}
.filter-group-title {
  margin-bottom: 10px;
  font-size: 13px;
  font-weight: 600;
  color: #606266;
}
.range-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.range-row :deep(.el-input-number) {
  width: 100%;
}
.range-sep {
  color: #909399;
}
.filter-actions {
  margin-top: 14px;
  display: flex;
  gap: 8px;
}
.config-toolbar {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}
.toolbar-left {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.toolbar-right {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
}
.toolbar-stat {
  color: #666;
  font-size: 14px;
}
.selected-stat {
  margin-left: 12px;
  color: #1D4E89;
}
.sort-summary {
  font-size: 12px;
  color: #909399;
}
.sub-text {
  font-size: 11px;
  color: #999;
}
.cell-multi {
  font-size: 12px;
  line-height: 1.6;
}
.column-checks {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px 8px;
}
.sort-builder {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.sort-row {
  display: flex;
  gap: 10px;
  align-items: center;
}
.sort-actions {
  margin-top: 12px;
  display: flex;
  gap: 8px;
}
</style>
