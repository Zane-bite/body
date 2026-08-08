<template>
  <div v-loading="loading">
    <el-page-header @back="router.back()" :content="person?.name || '人物详情'" class="page-header" />

    <el-row :gutter="20" style="margin-top:16px;" v-if="person">
      <el-col :span="16">
        <el-card shadow="never">
          <template #header>
            <div style="display:flex; justify-content:space-between; align-items:center;">
              <span class="card-title"><el-icon><User /></el-icon> 基本信息</span>
              <div style="display:flex; gap:8px;">
                <el-tag :type="person.status === 'confirmed' ? 'success' : 'warning'">
                  {{ person.status === 'confirmed' ? '✓ 已入库' : '草稿' }}
                </el-tag>
                <el-button size="small" @click="editing = !editing">
                  <el-icon><Edit /></el-icon> {{ editing ? '取消编辑' : '编辑' }}
                </el-button>
                <el-button v-if="person.status !== 'confirmed'" size="small" type="primary" @click="doConfirm">
                  确认入库
                </el-button>
              </div>
            </div>
          </template>

          <!-- Edit mode -->
          <el-form :model="form" label-position="top" v-if="editing">
            <template v-for="group in fieldGroups" :key="group.title">
              <el-divider content-position="left">
                <span style="font-size:12px;color:#909399;font-weight:600">{{ group.title }}</span>
              </el-divider>
              <el-row :gutter="16">
                <el-col v-for="f in group.fields" :key="f.key" :span="f.full ? 24 : 12">
                  <el-form-item :label="f.label">
                    <el-input v-if="!f.textarea" v-model="form[f.key]" clearable />
                    <el-input v-else v-model="form[f.key]" type="textarea" :rows="f.rows || 3" />
                  </el-form-item>
                </el-col>
              </el-row>
            </template>
            <el-divider content-position="left">
              <span style="font-size:12px;color:#909399;font-weight:600">溯源与备注</span>
            </el-divider>
            <el-form-item label="来源 URL">
              <el-input v-model="form.source_url" />
            </el-form-item>
            <el-form-item label="备注">
              <el-input v-model="form.notes" type="textarea" :rows="2" />
            </el-form-item>
            <el-button type="primary" @click="saveEdit" :loading="saving">保存修改</el-button>
          </el-form>

          <!-- View mode -->
          <template v-else>
            <template v-for="group in fieldGroups" :key="group.title">
              <el-divider content-position="left" style="margin:12px 0 8px">
                <span style="font-size:12px;color:#909399;font-weight:600">{{ group.title }}</span>
              </el-divider>
              <el-descriptions :column="2" border size="small">
                <el-descriptions-item
                  v-for="f in group.fields" :key="f.key"
                  :label="f.label" :span="f.full ? 2 : 1"
                >
                  <div :style="f.textarea ? 'white-space:pre-line;font-size:13px' : ''">
                    {{ person[f.key] || '—' }}
                  </div>
                </el-descriptions-item>
              </el-descriptions>
            </template>
            <el-descriptions :column="1" border size="small" style="margin-top:8px">
              <el-descriptions-item label="来源 URL">
                <a v-if="person.source_url" :href="person.source_url" target="_blank" style="color:#1D4E89">
                  {{ person.source_url }}
                </a>
                <span v-else style="color:#f56c6c">⚠ 未记录来源</span>
              </el-descriptions-item>
            </el-descriptions>
          </template>

          <!-- Tags -->
          <div class="tag-summary" v-if="allResearchTags.length">
            <div class="tag-summary-title">研究标签</div>
            <el-tag
              v-for="tag in allResearchTags"
              :key="tag"
              class="research-tag"
              effect="light"
            >{{ tag }}</el-tag>
          </div>
        </el-card>

        <!-- Relationships -->
        <el-card shadow="never" style="margin-top:16px;">
          <template #header>
            <div style="display:flex; justify-content:space-between; align-items:center;">
              <span class="card-title"><el-icon><Share /></el-icon> 关系网络</span>
              <el-button size="small" @click="openAddRel">添加关系</el-button>
            </div>
          </template>
          <el-table :data="person.relationships || []" size="small">
            <el-table-column prop="related_name" label="关联人物" width="140" />
            <el-table-column prop="target_person_id" label="库内ID" width="80">
              <template #default="{ row }">
                {{ row.target_person_id || '—' }}
              </template>
            </el-table-column>
            <el-table-column prop="target_type" label="节点类型" width="100">
              <template #default="{ row }">
                {{ ({ person: '人物', organization: '机构', region: '地区' } as any)[row.target_type] || '人物' }}
              </template>
            </el-table-column>
            <el-table-column prop="relation_type" label="关系类型" width="100">
              <template #default="{ row }">
                <el-tag :type="relTypeColor(row.relation_type)" size="small">{{ relTypeLabel(row.relation_type) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="confidence" label="可信度" width="110">
              <template #default="{ row }">
                {{ Math.round((row.confidence || 0) * 100) }}%
              </template>
            </el-table-column>
            <el-table-column prop="review_status" label="审核状态" width="110">
              <template #default="{ row }">
                <el-tag :type="reviewStatusType(row.review_status)" size="small">
                  {{ reviewStatusLabel(row.review_status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="description" label="说明" show-overflow-tooltip />
            <el-table-column label="来源" width="76">
              <template #default="{ row }">
                <a v-if="row.source_url" :href="row.source_url" target="_blank" class="rel-source">来源</a>
                <span v-else>—</span>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="150" fixed="right">
              <template #default="{ row }">
                <el-button link size="small" @click="openEditRel(row)">编辑</el-button>
                <el-button
                  v-if="row.review_status !== 'confirmed'"
                  link
                  type="primary"
                  size="small"
                  @click="doConfirmRel(row)"
                >确认</el-button>
                <el-button link type="danger" size="small" @click="delRel(row)"><el-icon><Delete /></el-icon></el-button>
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!person.relationships?.length" description="暂无关系记录" :image-size="60" />
        </el-card>
      </el-col>

      <el-col :span="8">
        <!-- Quick Actions -->
        <el-card shadow="never">
          <template #header><span class="card-title">快捷操作</span></template>
          <div style="display:flex; flex-direction:column; gap:10px;">
            <el-button @click="router.push(`/opinions/${person.id}`)" type="primary" plain>
              <el-icon><ChatLineRound /></el-icon> 政策观点分析 (模块三)
            </el-button>
            <el-button @click="router.push(`/report/${person.id}`)" type="success" plain>
              <el-icon><Document /></el-icon> 画像与报告生成 (模块四)
            </el-button>
            <el-button @click="downloadReport" type="warning" plain>
              <el-icon><Download /></el-icon> 下载 Word 报告
            </el-button>
          </div>
        </el-card>

        <el-card shadow="never" style="margin-top:16px;">
          <template #header>
            <div style="display:flex; justify-content:space-between; align-items:center;">
              <span class="card-title">研究标签体系</span>
              <el-button size="small" type="primary" plain @click="saveResearchTags" :loading="savingTags">保存标签</el-button>
            </div>
          </template>
          <el-form label-position="top" class="tag-form">
            <el-form-item label="关键标签">
              <el-select
                v-model="tagForm.tags"
                multiple
                filterable
                allow-create
                default-first-option
                collapse-tags
                collapse-tags-tooltip
                placeholder="如：重点关注、对华强硬"
              >
                <el-option v-for="item in researchTagOptions" :key="item" :label="item" :value="item" />
              </el-select>
            </el-form-item>
            <el-form-item label="政治定位">
              <el-select v-model="tagForm.political_positioning" clearable filterable allow-create default-first-option placeholder="选择或输入">
                <el-option label="保守派" value="保守派" />
                <el-option label="温和派" value="温和派" />
                <el-option label="进步派" value="进步派" />
                <el-option label="中间派" value="中间派" />
              </el-select>
            </el-form-item>
            <el-form-item label="治理 / 行动风格">
              <el-select v-model="tagForm.governing_style" clearable filterable allow-create default-first-option placeholder="选择或输入">
                <el-option v-for="item in governingStyleOptions" :key="item" :label="item" :value="item" />
              </el-select>
            </el-form-item>
            <el-form-item label="核心议题">
              <el-select
                v-model="tagForm.core_issue_tags"
                multiple
                filterable
                allow-create
                default-first-option
                collapse-tags
                collapse-tags-tooltip
                placeholder="如：对华政策、国防预算"
              >
                <el-option v-for="item in issueOptions" :key="item" :label="item" :value="item" />
              </el-select>
            </el-form-item>
            <el-form-item label="背景标签">
              <el-select
                v-model="tagForm.background_tags"
                multiple
                filterable
                allow-create
                default-first-option
                collapse-tags
                collapse-tags-tooltip
                placeholder="如：法律背景、智库"
              >
                <el-option v-for="item in backgroundOptions" :key="item" :label="item" :value="item" />
              </el-select>
            </el-form-item>
          </el-form>
        </el-card>

        <!-- Notes -->
        <el-card shadow="never" style="margin-top:16px;">
          <template #header><span class="card-title">操作员备注</span></template>
          <div style="white-space:pre-line; font-size:13px; color:#555; min-height:60px;">
            {{ person.notes || '暂无备注' }}
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Relationship Dialog -->
    <el-dialog v-model="showRelDialog" :title="editingRelId ? '编辑关系' : '添加关系'" width="520px">
      <el-form :model="relForm" label-position="top">
        <el-form-item label="选择库内人物（可选）">
          <el-select
            v-model="selectedTargetPersonId"
            filterable
            remote
            clearable
            reserve-keyword
            :remote-method="loadRelationPersonOptions"
            :loading="relationPersonLoading"
            placeholder="点击选择或输入姓名搜索人物库"
            style="width:100%"
            @visible-change="onRelationPersonDropdown"
            @change="onRelationPersonSelect"
          >
            <el-option
              v-for="item in relationPersonOptions"
              :key="item.id"
              :label="personOptionLabel(item)"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="关联对象名称">
          <el-input v-model="relForm.related_name" placeholder="选择库内人物后自动填写；库外对象可手动输入" />
        </el-form-item>
        <el-form-item label="关系类型">
          <el-select v-model="relForm.relation_type" style="width:100%">
            <el-option v-for="item in relTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="节点类型">
          <el-select v-model="relForm.target_type" style="width:100%">
            <el-option label="人物" value="person" />
            <el-option label="机构" value="organization" />
            <el-option label="地区" value="region" />
          </el-select>
        </el-form-item>
        <el-form-item label="可信度">
          <el-slider v-model="relForm.confidence" :min="0" :max="1" :step="0.05" show-input />
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="relForm.description" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="来源 URL">
          <el-input v-model="relForm.source_url" placeholder="https://..." />
        </el-form-item>
        <el-form-item label="审核备注">
          <el-input v-model="relForm.reviewer_notes" type="textarea" :rows="2" placeholder="可记录人工判断依据或待核实问题" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showRelDialog = false">取消</el-button>
        <el-button type="primary" @click="submitRel">{{ editingRelId ? '保存' : '添加' }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, reactive, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  getPerson, updatePerson, confirmPerson,
  addRelationship, updateRelationship, confirmRelationship,
  deleteRelationship, downloadReport as dlReport, listPersons
} from '@/api'

const route = useRoute()
const router = useRouter()
const person = ref<any>(null)
const loading = ref(false)
const editing = ref(false)
const saving = ref(false)
const savingTags = ref(false)
const showRelDialog = ref(false)
const editingRelId = ref<number | null>(null)
const selectedTargetPersonId = ref<number | null>(null)
const relationPersonOptions = ref<any[]>([])
const relationPersonLoading = ref(false)

const form = reactive<Record<string, string>>({})
const tagForm = reactive({
  tags: [] as string[],
  political_positioning: '',
  governing_style: '',
  core_issue_tags: [] as string[],
  background_tags: [] as string[],
})
const relForm = reactive({
  related_name: '',
  target_type: 'person',
  relation_type: 'colleague',
  confidence: 0.8,
  description: '',
  source_url: '',
  reviewer_notes: ''
})
const relTypeOptions = [
  { label: '同事', value: 'colleague' },
  { label: '盟友', value: 'ally' },
  { label: '对手', value: 'opponent' },
  { label: '捐助者', value: 'donor' },
  { label: '导师/学生', value: 'mentor_student' },
  { label: '家庭', value: 'family' },
]
const researchTagOptions = ['重点关注', '对华强硬', '对俄鹰派', '安全鹰派', '经济自由派', '多边主义者', '孤立主义者', '跨党合作型', '党内忠诚型']
const governingStyleOptions = ['党内忠诚型', '跨党合作型', '独立路线型', '安全鹰派', '经济自由派', '多边主义者', '孤立主义者']
const issueOptions = ['对华政策', '对俄政策', '国防预算', '盟友关系', '贸易', '移民', '气候变化', '能源政策', '财政预算']
const backgroundOptions = ['法律背景', '商业背景', '学术背景', '军事背景', '智库', '企业', '基金会', '媒体']

const fieldGroups = [
  {
    title: '基本信息',
    fields: [
      { key: 'name', label: '姓名' },
      { key: 'name_en', label: '英文姓名' },
      { key: 'birth_date', label: '出生日期' },
      { key: 'age', label: '年龄' },
      { key: 'birth_place', label: '出生地/籍贯' },
      { key: 'gender', label: '性别' },
      { key: 'nationality', label: '国籍' },
      { key: 'ethnicity', label: '族裔/民族' },
    ],
  },
  {
    title: '政治信息',
    fields: [
      { key: 'current_position', label: '当前职务' },
      { key: 'party', label: '所属党派' },
      { key: 'constituency', label: '选区' },
      { key: 'first_elected_year', label: '首次当选年份' },
      { key: 'reelection_count', label: '连任次数' },
      { key: 'incumbent_status', label: '任职状态' },
      { key: 'term_start', label: '任期开始' },
      { key: 'term_end', label: '任期结束' },
      { key: 'chamber', label: '所属院/机构' },
      { key: 'committee_seats', label: '委员会席位' },
      { key: 'past_positions', label: '历任重要职务', textarea: true, rows: 3, full: true },
    ],
  },
  {
    title: '教育背景',
    fields: [
      { key: 'education_institution', label: '就读院校' },
      { key: 'education_degree', label: '最高学位' },
      { key: 'education_major', label: '专业/方向' },
      { key: 'education_year', label: '毕业年份' },
      { key: 'education', label: '教育背景（完整）', textarea: true, rows: 3, full: true },
    ],
  },
  {
    title: '职业履历',
    fields: [
      { key: 'pre_political_career', label: '从政前职业', textarea: true, rows: 2, full: true },
      { key: 'organizations', label: '曾任职机构', textarea: true, rows: 2, full: true },
      { key: 'career_history', label: '完整从政履历', textarea: true, rows: 4, full: true },
    ],
  },
  {
    title: '社会关系',
    fields: [
      { key: 'spouse', label: '配偶' },
      { key: 'children', label: '子女' },
      { key: 'allies', label: '重要盟友' },
      { key: 'opponents', label: '主要对手' },
      { key: 'tags', label: '关键标签', full: true },
    ],
  },
]

const relTypeColor = (t: string) => ({ colleague: '', ally: 'success', opponent: 'danger', family: 'warning', donor: 'info', mentor_student: 'primary' }[t] || '')
const relTypeLabel = (t: string) => ({ colleague: '同事', ally: '盟友', opponent: '对手', family: '家庭', donor: '捐助者', mentor_student: '导师/学生' }[t] || t)
const reviewStatusType = (s: string) => s === 'confirmed' ? 'success' : 'warning'
const reviewStatusLabel = (s: string) => s === 'confirmed' ? '人工确认' : 'AI 草稿'
const allResearchTags = computed(() => [
  ...tagForm.tags,
  tagForm.political_positioning,
  tagForm.governing_style,
  ...tagForm.core_issue_tags,
  ...tagForm.background_tags,
].filter(Boolean))

function splitTags(value?: string) {
  return (value || '').split(',').map((tag: string) => tag.trim()).filter(Boolean)
}

function joinTags(tags: string[]) {
  return Array.from(new Set(tags.map(tag => tag.trim()).filter(Boolean))).join(',')
}

function syncTagForm(data: any) {
  tagForm.tags = splitTags(data.tags)
  tagForm.political_positioning = data.political_positioning || ''
  tagForm.governing_style = data.governing_style || ''
  tagForm.core_issue_tags = splitTags(data.core_issue_tags)
  tagForm.background_tags = splitTags(data.background_tags)
}

function resetRelForm() {
  selectedTargetPersonId.value = null
  Object.assign(relForm, {
    related_name: '',
    target_type: 'person',
    relation_type: 'colleague',
    confidence: 0.8,
    description: '',
    source_url: '',
    reviewer_notes: ''
  })
}

function buildRelPayload() {
  return {
    related_name: relForm.related_name.trim(),
    target_person_id: selectedTargetPersonId.value || null,
    target_type: relForm.target_type,
    relation_type: relForm.relation_type,
    confidence: relForm.confidence,
    description: relForm.description,
    source_url: relForm.source_url,
    reviewer_notes: relForm.reviewer_notes,
  }
}

function personOptionLabel(item: any) {
  return [item.name, item.current_position, item.party].filter(Boolean).join(' · ')
}

async function loadRelationPersonOptions(query = '') {
  relationPersonLoading.value = true
  try {
    const res = await listPersons({ search: query || undefined, page: 1, page_size: 20 })
    const currentId = person.value?.id
    const items = (res.data.items || []).filter((item: any) => item.id !== currentId)
    const selectedId = selectedTargetPersonId.value
    const selectedOption = relationPersonOptions.value.find((item: any) => item.id === selectedId)
    relationPersonOptions.value = selectedOption && !items.some((item: any) => item.id === selectedOption.id)
      ? [selectedOption, ...items]
      : items
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '库内人物选项加载失败')
  } finally {
    relationPersonLoading.value = false
  }
}

function onRelationPersonDropdown(visible: boolean) {
  if (visible) loadRelationPersonOptions()
}

function onRelationPersonSelect(value: number | string | null) {
  if (!value) {
    selectedTargetPersonId.value = null
    return
  }
  const numericId = Number(value)
  if (!Number.isFinite(numericId)) return
  selectedTargetPersonId.value = numericId
  const selected = relationPersonOptions.value.find((item: any) => item.id === numericId)
  if (selected) {
    relForm.related_name = selected.name
    relForm.target_type = 'person'
  }
}

function openAddRel() {
  editingRelId.value = null
  resetRelForm()
  loadRelationPersonOptions()
  showRelDialog.value = true
}

function openEditRel(row: any) {
  editingRelId.value = row.id
  selectedTargetPersonId.value = row.target_person_id || null
  if (row.target_person_id) {
    relationPersonOptions.value = [{
      id: row.target_person_id,
      name: row.related_name,
      current_position: '',
      party: ''
    }]
  }
  Object.assign(relForm, {
    related_name: row.related_name || '',
    target_type: row.target_type || 'person',
    relation_type: row.relation_type || 'colleague',
    confidence: row.confidence ?? 0.5,
    description: row.description || '',
    source_url: row.source_url || '',
    reviewer_notes: row.reviewer_notes || ''
  })
  loadRelationPersonOptions(row.related_name || '')
  showRelDialog.value = true
}

async function load() {
  loading.value = true
  try {
    const res = await getPerson(Number(route.params.id))
    person.value = res.data
    Object.assign(form, res.data)
    syncTagForm(res.data)
  } catch { ElMessage.error('加载失败') }
  finally { loading.value = false }
}

async function saveEdit() {
  saving.value = true
  try {
    const res = await updatePerson(person.value.id, form)
    person.value = { ...res.data, opinions: person.value.opinions, relationships: person.value.relationships }
    editing.value = false
    ElMessage.success('已保存')
  } catch { ElMessage.error('保存失败') }
  finally { saving.value = false }
}

async function saveResearchTags() {
  savingTags.value = true
  try {
    const payload = {
      name: person.value.name,
      tags: joinTags(tagForm.tags),
      political_positioning: tagForm.political_positioning,
      governing_style: tagForm.governing_style,
      core_issue_tags: joinTags(tagForm.core_issue_tags),
      background_tags: joinTags(tagForm.background_tags),
    }
    const res = await updatePerson(person.value.id, payload)
    person.value = { ...res.data, opinions: person.value.opinions, relationships: person.value.relationships }
    Object.assign(form, res.data)
    syncTagForm(res.data)
    ElMessage.success('研究标签已保存')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '研究标签保存失败')
  } finally {
    savingTags.value = false
  }
}

async function doConfirm() {
  await confirmPerson(person.value.id)
  person.value.status = 'confirmed'
  ElMessage.success('已确认入库')
}

async function submitRel() {
  if (!relForm.related_name.trim()) return ElMessage.warning('请填写关联人物姓名')
  const payload = buildRelPayload()
  if (editingRelId.value) {
    const res = await updateRelationship(person.value.id, editingRelId.value, payload)
    person.value.relationships = person.value.relationships.map((r: any) => r.id === editingRelId.value ? res.data : r)
    ElMessage.success('关系已保存')
  } else {
    const res = await addRelationship(person.value.id, payload)
    person.value.relationships.push(res.data)
    ElMessage.success('关系已添加并人工确认')
  }
  showRelDialog.value = false
  editingRelId.value = null
  resetRelForm()
}

async function doConfirmRel(row: any) {
  const res = await confirmRelationship(person.value.id, row.id)
  person.value.relationships = person.value.relationships.map((r: any) => r.id === row.id ? res.data : r)
  ElMessage.success('关系已人工确认')
}

async function delRel(row: any) {
  await ElMessageBox.confirm(`删除与「${row.related_name}」的关系记录？`, '确认', { type: 'warning' })
  await deleteRelationship(person.value.id, row.id)
  person.value.relationships = person.value.relationships.filter((r: any) => r.id !== row.id)
  ElMessage.success('已删除')
}

async function downloadReport() {
  try {
    const res = await dlReport(person.value.id)
    const url = URL.createObjectURL(new Blob([res.data]))
    const a = document.createElement('a')
    a.href = url
    a.download = `report_${person.value.name}.docx`
    a.click()
    URL.revokeObjectURL(url)
  } catch { ElMessage.error('报告生成失败') }
}

onMounted(load)
</script>

<style scoped>
.page-header { margin-bottom: 4px; }
.card-title { display: flex; align-items: center; gap: 6px; font-weight: 600; }
.rel-source { color: var(--tt-navy-light); text-decoration: none; }
.rel-source:hover { text-decoration: underline; }
.tag-summary {
  margin-top: 16px;
}
.tag-summary-title {
  font-size: 13px;
  color: var(--tt-ink-soft);
  margin-bottom: 8px;
}
.research-tag {
  margin-right: 6px;
  margin-bottom: 6px;
}
.tag-form :deep(.el-select) {
  width: 100%;
}
</style>
