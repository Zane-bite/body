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
                <a v-if="person.source_url" :href="person.source_url" target="_blank" style="color:#409EFF">
                  {{ person.source_url }}
                </a>
                <span v-else style="color:#f56c6c">⚠ 未记录来源</span>
              </el-descriptions-item>
            </el-descriptions>
          </template>

          <!-- Tags -->
          <div v-if="person.tags" style="margin-top:16px;">
            <div style="font-size:13px; color:#666; margin-bottom:8px;">人物标签</div>
            <el-tag
              v-for="tag in person.tags.split(',')"
              :key="tag"
              style="margin-right:6px; margin-bottom:6px;"
              effect="light"
            >{{ tag.trim() }}</el-tag>
          </div>
        </el-card>

        <!-- Relationships -->
        <el-card shadow="never" style="margin-top:16px;">
          <template #header>
            <div style="display:flex; justify-content:space-between; align-items:center;">
              <span class="card-title"><el-icon><Share /></el-icon> 关系网络</span>
              <el-button size="small" @click="showAddRel = true">添加关系</el-button>
            </div>
          </template>
          <el-table :data="person.relationships || []" size="small">
            <el-table-column prop="related_name" label="关联人物" width="140" />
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
            <el-table-column prop="description" label="说明" show-overflow-tooltip />
            <el-table-column label="操作" width="70">
              <template #default="{ row }">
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

        <!-- Notes -->
        <el-card shadow="never" style="margin-top:16px;">
          <template #header><span class="card-title">操作员备注</span></template>
          <div style="white-space:pre-line; font-size:13px; color:#555; min-height:60px;">
            {{ person.notes || '暂无备注' }}
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Add Relationship Dialog -->
    <el-dialog v-model="showAddRel" title="添加关系" width="420px">
      <el-form :model="relForm" label-position="top">
        <el-form-item label="关联人物姓名">
          <el-input v-model="relForm.related_name" placeholder="人物姓名" />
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
      </el-form>
      <template #footer>
        <el-button @click="showAddRel = false">取消</el-button>
        <el-button type="primary" @click="submitRel">添加</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  getPerson, updatePerson, confirmPerson,
  addRelationship, deleteRelationship, downloadReport as dlReport
} from '@/api'

const route = useRoute()
const router = useRouter()
const person = ref<any>(null)
const loading = ref(false)
const editing = ref(false)
const saving = ref(false)
const showAddRel = ref(false)

const form = reactive<Record<string, string>>({})
const relForm = reactive({
  related_name: '',
  target_type: 'person',
  relation_type: 'colleague',
  confidence: 0.8,
  description: '',
  source_url: ''
})
const relTypeOptions = [
  { label: '同事', value: 'colleague' },
  { label: '盟友', value: 'ally' },
  { label: '对手', value: 'opponent' },
  { label: '捐助者', value: 'donor' },
  { label: '导师/学生', value: 'mentor_student' },
  { label: '家庭', value: 'family' },
]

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

async function load() {
  loading.value = true
  try {
    const res = await getPerson(Number(route.params.id))
    person.value = res.data
    Object.assign(form, res.data)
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

async function doConfirm() {
  await confirmPerson(person.value.id)
  person.value.status = 'confirmed'
  ElMessage.success('已确认入库')
}

async function submitRel() {
  if (!relForm.related_name.trim()) return ElMessage.warning('请填写关联人物姓名')
  const res = await addRelationship(person.value.id, relForm)
  person.value.relationships.push(res.data)
  showAddRel.value = false
  Object.assign(relForm, { related_name: '', target_type: 'person', relation_type: 'colleague', confidence: 0.8, description: '', source_url: '' })
  ElMessage.success('已添加')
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
</style>
