<template>
  <div v-loading="loading">
    <el-page-header @back="router.back()" :content="`模块四：${person?.name || ''} · 人物画像与报告生成`" class="page-header" />

    <el-row v-if="person" :gutter="20" style="margin-top:16px;">
      <el-col :span="9">
        <el-card shadow="never">
          <template #header>
            <div class="panel-header">
              <span class="card-title"><el-icon><PriceTag /></el-icon> AI人物画像标签</span>
              <el-button size="small" type="primary" :loading="generatingPortrait" @click="doGeneratePortrait">AI 提炼</el-button>
            </div>
          </template>

          <el-form label-position="top">
            <el-form-item label="政治定位">
              <el-select v-model="portraitForm.political_positioning" style="width:100%">
                <el-option label="保守派" value="保守派" />
                <el-option label="温和派" value="温和派" />
                <el-option label="进步派" value="进步派" />
                <el-option label="中间派" value="中间派" />
              </el-select>
            </el-form-item>

            <el-form-item label="核心议题（3-5个）">
              <el-select v-model="portraitForm.core_issue_tags" multiple filterable allow-create default-first-option style="width:100%">
                <el-option v-for="item in issueVocabulary" :key="item" :label="item" :value="item" />
              </el-select>
            </el-form-item>

            <el-form-item label="从政风格">
              <el-select v-model="portraitForm.governing_style" style="width:100%">
                <el-option label="党内忠诚型" value="党内忠诚型" />
                <el-option label="跨党合作型" value="跨党合作型" />
                <el-option label="独立路线型" value="独立路线型" />
              </el-select>
            </el-form-item>

            <el-form-item label="背景特征">
              <el-select v-model="portraitForm.background_tags" multiple filterable allow-create default-first-option style="width:100%">
                <el-option v-for="item in backgroundVocabulary" :key="item" :label="item" :value="item" />
              </el-select>
            </el-form-item>

            <el-form-item label="校对说明">
              <el-input v-model="portraitForm.tags_summary" type="textarea" :rows="3" placeholder="人工校对依据，可选" />
            </el-form-item>

            <el-button type="success" @click="savePortrait" style="width:100%">保存画像标签</el-button>
          </el-form>

          <div class="tag-cloud" v-if="allPortraitTags.length">
            <el-tag v-for="tag in allPortraitTags" :key="tag" style="margin:4px 6px 0 0;">{{ tag }}</el-tag>
          </div>
        </el-card>

        <el-card shadow="never" style="margin-top:16px;">
          <template #header>
            <div class="panel-header">
              <span class="card-title"><el-icon><Share /></el-icon> 关系网络图</span>
              <el-select v-model="selectedRelationTypes" multiple collapse-tags collapse-tags-tooltip placeholder="筛选关系类型" style="width:220px" @change="initNetwork">
                <el-option v-for="item in relationTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </div>
          </template>
          <div id="network-container" class="network-container" />
          <div class="legend">
            <span v-for="item in relationTypeOptions" :key="item.value" class="legend-item">
              <span class="dot" :style="{ background: item.color }"></span>{{ item.label }}
            </span>
          </div>
          <el-alert type="info" :closable="false" style="margin-top:12px;">
            点击“人物”节点可直接跳转至对应人物详情页；已按关系强度动态调整节点间距。
          </el-alert>
        </el-card>
      </el-col>

      <el-col :span="15">
        <el-card shadow="never">
          <template #header>
            <div class="panel-header">
              <span class="card-title"><el-icon><Document /></el-icon> 报告生成工作台</span>
              <div class="header-actions">
                <el-select v-model="selectedTemplateId" placeholder="选择报告模板" style="width:220px">
                  <el-option v-for="item in templates" :key="item.id" :label="item.name" :value="item.id" />
                </el-select>
                <el-button type="primary" :disabled="!selectedTemplateId" @click="createReport">AI 生成报告</el-button>
                <el-button @click="showTemplateDialog = true">模板管理</el-button>
              </div>
            </div>
          </template>

          <div class="report-toolbar">
            <div>当前人物：<strong>{{ person.name }}</strong></div>
            <div>政策主张：{{ approvedOpinions }} 条已审定 / {{ opinions.length }} 条总记录</div>
            <div>关系记录：{{ person.relationships?.length || 0 }} 条</div>
          </div>

          <el-alert
            v-if="currentReport && !allSectionsReviewed"
            type="warning"
            :closable="false"
            :title="`当前报告尚有 ${unreviewedCount} 个章节未审核，未全部审核前不可导出。`"
            style="margin-bottom:12px;"
          />

          <el-empty v-if="!currentReport" description="请选择模板并生成报告" :image-size="72" />

          <template v-else>
            <div class="report-meta">
              <el-tag :type="currentReport.status === 'approved' ? 'success' : 'warning'">{{ currentReport.status === 'approved' ? '已完成审核' : '审核中' }}</el-tag>
              <span>{{ currentReport.title }}</span>
            </div>

            <el-collapse v-model="activeSectionIds">
              <el-collapse-item v-for="section in currentReport.sections" :key="section.id" :name="section.id">
                <template #title>
                  <div class="section-title-row">
                    <span>{{ section.section_title }}</span>
                    <el-tag size="small" :type="section.reviewed ? 'success' : 'info'">{{ section.reviewed ? '已审核' : '待审核' }}</el-tag>
                  </div>
                </template>
                <el-form label-position="top">
                  <el-form-item label="章节内容">
                    <el-input v-model="section.content" type="textarea" :rows="6" />
                  </el-form-item>
                  <el-form-item label="审核备注">
                    <el-input v-model="section.reviewer_notes" type="textarea" :rows="2" placeholder="逐段审核说明" />
                  </el-form-item>
                  <div class="section-actions">
                    <el-button @click="saveSection(section, false)">保存草稿</el-button>
                    <el-button type="success" @click="saveSection(section, true)">标记已审核</el-button>
                  </div>
                  <div v-if="section.footnotes?.length" class="footnote-block">
                    <div class="footnote-title">自动脚注</div>
                    <div v-for="(item, index) in section.footnotes" :key="index" class="footnote-item">
                      [{{ index + 1 }}] {{ item.label }}，{{ item.platform }}，{{ item.published_at || '日期未标注' }}，[{{ item.url }}]({{ item.url }})
                    </div>
                  </div>
                </el-form>
              </el-collapse-item>
            </el-collapse>

            <div class="export-actions">
              <el-button type="primary" :disabled="!allSectionsReviewed" :loading="exportingDocx" @click="exportReport('docx')">
                导出 Word(.docx)
              </el-button>
              <el-button type="success" :disabled="!allSectionsReviewed" :loading="exportingPdf" @click="exportReport('pdf')">
                导出 PDF
              </el-button>
            </div>
          </template>
        </el-card>

        <el-card shadow="never" style="margin-top:16px;">
          <template #header>
            <span class="card-title"><el-icon><Tickets /></el-icon> 已生成报告列表</span>
          </template>
          <el-table :data="reports" size="small">
            <el-table-column prop="title" label="报告标题" min-width="220" />
            <el-table-column prop="report_type" label="类型" width="140" />
            <el-table-column prop="status" label="状态" width="120">
              <template #default="{ row }">
                <el-tag :type="row.status === 'approved' ? 'success' : 'warning'" size="small">
                  {{ row.status === 'approved' ? '已审核完成' : '审核中' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="updated_at" label="更新时间" width="180" />
            <el-table-column label="操作" width="140">
              <template #default="{ row }">
                <el-button link type="primary" @click="selectReport(row)">查看</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <el-dialog v-model="showTemplateDialog" title="模板管理" width="760px">
      <el-table :data="templates" size="small">
        <el-table-column prop="name" label="模板名称" min-width="180" />
        <el-table-column prop="report_type" label="模板类型" width="160" />
        <el-table-column label="模板章节" min-width="260">
          <template #default="{ row }">
            {{ row.sections.map((item: any) => item.title).join(' / ') }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="140">
          <template #default="{ row }">
            <el-button link @click="editTemplate(row)" :disabled="!row.is_custom">编辑</el-button>
            <el-button link type="danger" @click="removeTemplate(row)" :disabled="!row.is_custom">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-divider />
      <el-form label-position="top">
        <el-row :gutter="12">
          <el-col :span="10">
            <el-form-item label="模板名称">
              <el-input v-model="templateForm.name" />
            </el-form-item>
          </el-col>
          <el-col :span="10">
            <el-form-item label="模板类型">
              <el-input v-model="templateForm.report_type" placeholder="如：custom_profile" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="章节配置（JSON数组）">
          <el-input v-model="templateForm.sectionsText" type="textarea" :rows="8" />
        </el-form-item>
        <div class="section-actions">
          <el-button @click="resetTemplateForm">重置</el-button>
          <el-button type="primary" @click="saveTemplate">{{ editingTemplateId ? '保存模板' : '新增模板' }}</el-button>
        </div>
      </el-form>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Network } from 'vis-network'
import {
  createReportTemplate,
  deleteReportTemplate,
  downloadGeneratedReportDocx,
  downloadGeneratedReportPdf,
  generateManagedReport,
  generatePortrait,
  getGeneratedReport,
  getNetworkData,
  getOpinions,
  getPerson,
  getPortrait,
  listGeneratedReports,
  listReportTemplates,
  updatePortrait,
  updateReportSection,
  updateReportTemplate,
} from '@/api'

const route = useRoute()
const router = useRouter()
const personId = computed(() => Number(route.params.id))
const loading = ref(false)
const generatingPortrait = ref(false)
const exportingDocx = ref(false)
const exportingPdf = ref(false)
const person = ref<any>(null)
const opinions = ref<any[]>([])
const templates = ref<any[]>([])
const reports = ref<any[]>([])
const currentReport = ref<any>(null)
const selectedTemplateId = ref<number | undefined>(undefined)
const selectedRelationTypes = ref<string[]>([])
const activeSectionIds = ref<any[]>([])
const showTemplateDialog = ref(false)
const editingTemplateId = ref<number | null>(null)

const portraitForm = reactive({
  political_positioning: '',
  core_issue_tags: [] as string[],
  governing_style: '',
  background_tags: [] as string[],
  tags_summary: '',
})

const templateForm = reactive({
  name: '',
  report_type: '',
  sectionsText: JSON.stringify([
    { key: 'basic_info', title: '基本信息' },
    { key: 'political_career', title: '从政履历' },
    { key: 'education', title: '教育背景' },
    { key: 'policy_positions', title: '政策主张' },
    { key: 'network', title: '关系网络' },
    { key: 'editorial_notes', title: '编辑评注' },
  ], null, 2),
})

const relationTypeOptions = [
  { label: '同事', value: 'colleague', color: '#1D4E89' },
  { label: '盟友', value: 'ally', color: '#67C23A' },
  { label: '对手', value: 'opponent', color: '#F56C6C' },
  { label: '捐助者', value: 'donor', color: '#909399' },
  { label: '导师/学生', value: 'mentor_student', color: '#9C6ADE' },
  { label: '家庭', value: 'family', color: '#E6A23C' },
]

const issueVocabulary = ['税收政策', '财政预算', '债务', '贸易', '医疗', '教育', '移民', '枪支管制', '堕胎', '国防预算', '盟友关系', '特定地区政策', '气候变化', '新能源政策', '碳排放']
const backgroundVocabulary = ['法律背景', '商业背景', '学术背景', '军事背景', '律师', '法官', '商人', '企业家', '教授', '研究员', '军官', '退伍军人', '医生', '媒体', '公务员']

const allPortraitTags = computed(() => [
  portraitForm.political_positioning,
  portraitForm.governing_style,
  ...portraitForm.core_issue_tags,
  ...portraitForm.background_tags,
].filter(Boolean))

const approvedOpinions = computed(() => opinions.value.filter(item => item.review_status === 'approved').length)
const allSectionsReviewed = computed(() => !!currentReport.value?.sections?.length && currentReport.value.sections.every((item: any) => item.reviewed))
const unreviewedCount = computed(() => currentReport.value?.sections?.filter((item: any) => !item.reviewed).length || 0)

function resetViewState() {
  person.value = null
  opinions.value = []
  reports.value = []
  currentReport.value = null
  activeSectionIds.value = []
  Object.assign(portraitForm, {
    political_positioning: '',
    core_issue_tags: [],
    governing_style: '',
    background_tags: [],
    tags_summary: '',
  })
}

async function load() {
  loading.value = true
  try {
    const currentPersonId = personId.value
    const [personRes, opinionsRes, portraitRes, templatesRes, reportsRes] = await Promise.all([
      getPerson(currentPersonId),
      getOpinions(currentPersonId),
      getPortrait(currentPersonId),
      listReportTemplates(),
      listGeneratedReports(currentPersonId),
    ])
    person.value = personRes.data
    opinions.value = opinionsRes.data
    templates.value = templatesRes.data
    reports.value = reportsRes.data
    Object.assign(portraitForm, {
      political_positioning: portraitRes.data.political_positioning || '',
      core_issue_tags: portraitRes.data.core_issue_tags || [],
      governing_style: portraitRes.data.governing_style || '',
      background_tags: portraitRes.data.background_tags || [],
      tags_summary: '',
    })
    if (templates.value.length && !selectedTemplateId.value) selectedTemplateId.value = templates.value[0].id
    if (reports.value.length) {
      currentReport.value = reports.value[0]
      activeSectionIds.value = currentReport.value.sections.map((item: any) => item.id)
    } else {
      currentReport.value = null
      activeSectionIds.value = []
    }
    await nextTick()
    await initNetwork()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '模块四加载失败')
  } finally {
    loading.value = false
  }
}

async function doGeneratePortrait() {
  generatingPortrait.value = true
  try {
    const res = await generatePortrait(personId.value)
    Object.assign(portraitForm, {
      political_positioning: res.data.political_positioning || '',
      core_issue_tags: res.data.core_issue_tags || [],
      governing_style: res.data.governing_style || '',
      background_tags: res.data.background_tags || [],
      tags_summary: res.data.tags_summary || '',
    })
    ElMessage.success('画像标签已生成，可人工校对后保存')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '画像生成失败')
  } finally {
    generatingPortrait.value = false
  }
}

async function savePortrait() {
  await updatePortrait(personId.value, portraitForm)
  ElMessage.success('画像标签已保存')
}

async function initNetwork() {
  try {
    const params = selectedRelationTypes.value.length ? { relation_types: selectedRelationTypes.value.join(',') } : undefined
    const currentPersonId = personId.value
    const res = await getNetworkData(currentPersonId, params)
    const container = document.getElementById('network-container')
    if (!container) return
    const network = new Network(container, {
      nodes: res.data.nodes.map((node: any) => ({
        id: node.id,
        label: node.label,
        color: { background: node.color, border: node.node_type === 'person' ? '#0C2340' : node.color },
        shape: node.id === `person_${currentPersonId}` ? 'star' : 'dot',
        size: node.size,
        font: { color: node.id === `person_${currentPersonId}` ? '#fff' : '#333', size: node.id === `person_${currentPersonId}` ? 16 : 13 },
      })),
      edges: res.data.edges.map((edge: any) => ({
        from: edge.from,
        to: edge.to,
        label: edge.label,
        color: { color: edge.color, opacity: 0.85 },
        length: edge.length,
        width: 1 + edge.confidence * 4,
        smooth: { type: 'continuous' },
      })),
    }, {
      physics: {
        stabilization: true,
        barnesHut: {
          springLength: 160,
          avoidOverlap: 0.7,
        },
      },
      interaction: { hover: true },
    })
    network.on('click', (params: any) => {
      const nodeId = params.nodes?.[0]
      if (!nodeId) return
      const clicked = res.data.nodes.find((item: any) => item.id === nodeId)
      if (clicked?.route) router.push(clicked.route)
    })
  } catch {
    ElMessage.warning('关系网络图加载失败')
  }
}

async function createReport() {
  try {
    const res = await generateManagedReport(personId.value, { template_id: selectedTemplateId.value })
    currentReport.value = res.data
    activeSectionIds.value = res.data.sections.map((item: any) => item.id)
    await refreshReports()
    ElMessage.success('报告已生成，请逐段审核后导出')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '报告生成失败')
  }
}

async function refreshReports() {
  const res = await listGeneratedReports(personId.value)
  reports.value = res.data
}

async function saveSection(section: any, reviewed: boolean) {
  const res = await updateReportSection(currentReport.value.id, section.id, {
    content: section.content,
    reviewed,
    reviewer_notes: section.reviewer_notes,
  })
  currentReport.value = res.data
  await refreshReports()
  ElMessage.success(reviewed ? '章节已标记审核完成' : '章节草稿已保存')
}

async function selectReport(row: any) {
  const res = await getGeneratedReport(row.id)
  currentReport.value = res.data
  activeSectionIds.value = res.data.sections.map((item: any) => item.id)
}

function downloadBlob(data: BlobPart, filename: string) {
  const url = URL.createObjectURL(new Blob([data]))
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

async function exportReport(type: 'docx' | 'pdf') {
  if (!currentReport.value) return
  const loadingRef = type === 'docx' ? exportingDocx : exportingPdf
  loadingRef.value = true
  try {
    const res = type === 'docx'
      ? await downloadGeneratedReportDocx(currentReport.value.id)
      : await downloadGeneratedReportPdf(currentReport.value.id)
    downloadBlob(res.data, `${currentReport.value.title}.${type}`)
    ElMessage.success(`已导出 ${type.toUpperCase()} 报告`)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '报告导出失败')
  } finally {
    loadingRef.value = false
  }
}

function resetTemplateForm() {
  editingTemplateId.value = null
  Object.assign(templateForm, {
    name: '',
    report_type: '',
    sectionsText: JSON.stringify([
      { key: 'basic_info', title: '基本信息' },
      { key: 'political_career', title: '从政履历' },
      { key: 'education', title: '教育背景' },
      { key: 'policy_positions', title: '政策主张' },
      { key: 'network', title: '关系网络' },
      { key: 'editorial_notes', title: '编辑评注' },
    ], null, 2),
  })
}

function editTemplate(row: any) {
  editingTemplateId.value = row.id
  Object.assign(templateForm, {
    name: row.name,
    report_type: row.report_type,
    sectionsText: JSON.stringify(row.sections, null, 2),
  })
}

async function saveTemplate() {
  try {
    const payload = {
      name: templateForm.name,
      report_type: templateForm.report_type,
      sections: JSON.parse(templateForm.sectionsText),
    }
    if (editingTemplateId.value) await updateReportTemplate(editingTemplateId.value, payload)
    else await createReportTemplate(payload)
    await loadTemplates()
    resetTemplateForm()
    ElMessage.success('模板已保存')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '模板保存失败，请检查 JSON 配置')
  }
}

async function loadTemplates() {
  const res = await listReportTemplates()
  templates.value = res.data
}

async function removeTemplate(row: any) {
  await ElMessageBox.confirm(`删除模板「${row.name}」？`, '提示', { type: 'warning' })
  await deleteReportTemplate(row.id)
  await loadTemplates()
  ElMessage.success('模板已删除')
}

onMounted(load)

watch(
  () => route.params.id,
  async (newId, oldId) => {
    if (!newId || newId === oldId) return
    resetViewState()
    await load()
  }
)
</script>

<style scoped>
.page-header { margin-bottom: 4px; }
.card-title { display: flex; align-items: center; gap: 6px; font-weight: 600; }
.panel-header {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}
.header-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.tag-cloud { padding-top: 10px; }
.network-container {
  height: 380px;
  border: 1px solid #e8e8e8;
  border-radius: 6px;
}
.legend {
  display: flex;
  gap: 14px;
  margin-top: 12px;
  font-size: 12px;
  color: #666;
  flex-wrap: wrap;
}
.legend-item { display: flex; align-items: center; gap: 4px; }
.dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
.report-toolbar {
  display: flex;
  gap: 18px;
  flex-wrap: wrap;
  margin-bottom: 14px;
  color: #606266;
  font-size: 13px;
}
.report-meta {
  margin-bottom: 12px;
  display: flex;
  gap: 10px;
  align-items: center;
}
.section-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.section-actions {
  display: flex;
  gap: 8px;
}
.export-actions {
  margin-top: 16px;
  display: flex;
  gap: 10px;
}
.footnote-block {
  margin-top: 12px;
  background: #fafafa;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  padding: 10px;
}
.footnote-title {
  margin-bottom: 8px;
  font-size: 12px;
  color: #909399;
  font-weight: 600;
}
.footnote-item {
  font-size: 12px;
  color: #606266;
  line-height: 1.7;
}
</style>
