<template>
  <div>
    <el-page-header @back="router.push('/opinions-center')" :content="`模块三：${personName} · 政策主张与观点分析`" class="page-header" />

    <el-row :gutter="20" style="margin-top:16px;">
      <el-col :span="8">
        <el-card shadow="never">
          <template #header>
            <span class="card-title"><el-icon><Files /></el-icon> 原始素材录入</span>
          </template>
          <el-form label-position="top">
            <el-form-item label="素材标题">
              <el-input v-model="materialForm.title" placeholder="如：2025年竞选演讲" />
            </el-form-item>
            <el-form-item label="素材类型">
              <el-select v-model="materialForm.material_type" style="width:100%">
                <el-option label="演讲文本" value="演讲文本" />
                <el-option label="投票记录" value="投票记录" />
                <el-option label="政策声明" value="政策声明" />
                <el-option label="采访发言" value="采访发言" />
              </el-select>
            </el-form-item>
            <el-form-item label="原始素材正文">
              <el-input
                v-model="materialForm.raw_text"
                type="textarea"
                :rows="12"
                placeholder="仅支持操作员手工粘贴或上传的原始公开材料，不开放自动爬取。"
                resize="none"
              />
            </el-form-item>
            <el-alert type="warning" :closable="false" style="margin-bottom:12px;">
              仅允许手工录入原始素材。AI 不会自动填写来源链接、发布平台、发布时间。
            </el-alert>
            <div class="material-actions">
              <el-button type="primary" @click="saveMaterial" :disabled="!materialForm.title.trim() || !materialForm.raw_text.trim()">保存素材</el-button>
              <el-button type="success" plain @click="generateOpinions" :loading="generating" :disabled="!activeMaterialText.trim()">AI 生成草稿</el-button>
            </div>
          </el-form>
        </el-card>

        <el-card shadow="never" style="margin-top:16px;">
          <template #header>
            <div class="panel-header">
              <span class="card-title"><el-icon><Collection /></el-icon> 议题分类体系</span>
              <el-button size="small" @click="showTopicDialog = true">管理类目</el-button>
            </div>
          </template>
          <div class="topic-tree">
            <div v-for="category in topicCategories" :key="category.id" class="topic-category">
              <div class="topic-category-title">{{ category.name }}</div>
              <div class="topic-tags">
                <el-tag v-for="topic in category.topics" :key="topic.id" size="small" :type="topic.is_custom ? 'warning' : 'info'">
                  {{ topic.name }}
                </el-tag>
              </div>
            </div>
          </div>
        </el-card>

        <el-card shadow="never" style="margin-top:16px;">
          <template #header>
            <span class="card-title"><el-icon><Document /></el-icon> 操作留痕</span>
          </template>
          <el-timeline>
            <el-timeline-item
              v-for="log in auditLogs"
              :key="log.id"
              :timestamp="log.created_at"
              placement="top"
            >
              <div class="audit-action">{{ auditActionLabel(log.action) }}</div>
              <div class="audit-detail">{{ log.detail || '—' }}</div>
            </el-timeline-item>
          </el-timeline>
        </el-card>
      </el-col>

      <el-col :span="16">
        <el-card shadow="never">
          <template #header>
            <div class="panel-header">
              <span class="card-title"><el-icon><MagicStick /></el-icon> AI 结构化草稿与人工审定</span>
              <el-tag type="info" size="small">
                已审定 {{ opinions.filter(o => o.review_status === 'approved').length }}/{{ opinions.length }}
              </el-tag>
            </div>
          </template>

          <div v-if="materials.length" class="material-list">
            <div class="section-subtitle">已保存素材</div>
            <el-radio-group v-model="activeMaterialId">
              <el-radio-button v-for="item in materials" :key="item.id" :label="item.id">
                {{ item.title }}
              </el-radio-button>
            </el-radio-group>
          </div>

          <div v-if="drafts.length" style="margin-top:16px;">
            <el-alert title="AI 已完成议题分类、200字内立场摘要与关键引用候选，请先补全来源后再保存入库" type="warning" :closable="false" />
            <div v-for="(draft, index) in drafts" :key="index" class="draft-item">
              <div class="draft-header">
                <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
                  <el-tag type="warning">AI 草稿</el-tag>
                  <strong>{{ draft.topic }}</strong>
                  <el-tag size="small">{{ draft.category_name }}</el-tag>
                </div>
              </div>

              <el-form label-position="top" class="draft-form">
                <el-row :gutter="12">
                  <el-col :span="12">
                    <el-form-item label="议题类目">
                      <el-select v-model="draft.topic_category_id" style="width:100%" @change="onDraftCategoryChange(draft)">
                        <el-option v-for="category in topicCategories" :key="category.id" :label="category.name" :value="category.id" />
                      </el-select>
                    </el-form-item>
                  </el-col>
                  <el-col :span="12">
                    <el-form-item label="子议题">
                      <el-select v-model="draft.topic_id" clearable filterable allow-create default-first-option style="width:100%" @change="syncDraftTopicName(draft)">
                        <el-option v-for="topic in draftTopicOptions(draft.topic_category_id)" :key="topic.id" :label="topic.name" :value="topic.id" />
                      </el-select>
                    </el-form-item>
                  </el-col>
                </el-row>

                <el-form-item label="立场摘要（200字以内）">
                  <el-input v-model="draft.summary" type="textarea" :rows="4" maxlength="200" show-word-limit />
                </el-form-item>

                <el-form-item label="关键引用候选">
                  <el-radio-group v-model="draft.key_quote" class="quote-candidates">
                    <el-radio v-for="quote in draft.quote_candidates" :key="quote" :label="quote">
                      {{ quote }}
                    </el-radio>
                  </el-radio-group>
                </el-form-item>

                <el-row :gutter="12">
                  <el-col :span="8">
                    <el-form-item label="来源链接">
                      <el-input v-model="draft.source_url" placeholder="人工填写" />
                    </el-form-item>
                  </el-col>
                  <el-col :span="8">
                    <el-form-item label="发布平台">
                      <el-input v-model="draft.source_platform" placeholder="如：官网 / YouTube / 国会记录" />
                    </el-form-item>
                  </el-col>
                  <el-col :span="8">
                    <el-form-item label="发布时间">
                      <el-input v-model="draft.source_published_at" placeholder="如：2025-04-21" />
                    </el-form-item>
                  </el-col>
                </el-row>

                <el-form-item label="审核备注">
                  <el-input v-model="draft.reviewer_notes" type="textarea" :rows="2" placeholder="人工核查说明，可选" />
                </el-form-item>

                <div class="draft-buttons">
                  <el-button type="success" @click="saveDraft(index)" :disabled="!canSubmitOpinion(draft)">保存草稿入库</el-button>
                  <el-button type="danger" plain @click="drafts.splice(index, 1)">移除</el-button>
                </div>
              </el-form>
            </div>

            <el-button type="primary" plain style="width:100%; margin-top:10px;" @click="saveAllDrafts">
              一键保存全部已补全来源的草稿
            </el-button>
          </div>

          <el-divider v-if="drafts.length && opinions.length" />

          <div v-for="op in opinions" :key="op.id" class="opinion-item">
            <div class="opinion-header">
              <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
                <el-tag :type="statusTagType(op.review_status)" size="small">
                  {{ statusLabel(op.review_status) }}
                </el-tag>
                <strong>{{ op.topic }}</strong>
                <el-tag size="small">{{ topicCategoryName(op.topic_category_id) }}</el-tag>
              </div>
              <div style="display:flex; gap:6px; flex-wrap:wrap;">
                <el-button v-if="op.review_status === 'ai_draft'" size="small" type="warning" plain @click="verifySource(op)">来源核查</el-button>
                <el-button v-if="op.review_status !== 'approved'" size="small" type="success" plain @click="approve(op)">人工审定</el-button>
                <el-button size="small" @click="op._editing = !op._editing">{{ op._editing ? '取消' : '编辑' }}</el-button>
                <el-button size="small" type="danger" plain @click="doDelete(op)">删除</el-button>
              </div>
            </div>

            <div v-if="!op._editing" class="opinion-readonly">
              <div class="opinion-summary">{{ op.summary }}</div>
              <div class="source-grid">
                <div>来源链接：<a :href="op.source_url" target="_blank" class="source-link">{{ op.source_url || '—' }}</a></div>
                <div>发布平台：{{ op.source_platform || '—' }}</div>
                <div>发布时间：{{ op.source_published_at || '—' }}</div>
                <div>关键引用：{{ op.key_quote || '—' }}</div>
              </div>
              <div class="review-notes">审核备注：{{ op.reviewer_notes || '—' }}</div>
            </div>

            <div v-else>
              <el-form label-position="top">
                <el-row :gutter="12">
                  <el-col :span="12">
                    <el-form-item label="主题">
                      <el-input v-model="op.topic" />
                    </el-form-item>
                  </el-col>
                  <el-col :span="12">
                    <el-form-item label="关键引用">
                      <el-input v-model="op.key_quote" />
                    </el-form-item>
                  </el-col>
                </el-row>
                <el-form-item label="摘要">
                  <el-input v-model="op.summary" type="textarea" :rows="4" maxlength="200" show-word-limit />
                </el-form-item>
                <el-row :gutter="12">
                  <el-col :span="8"><el-form-item label="来源链接"><el-input v-model="op.source_url" /></el-form-item></el-col>
                  <el-col :span="8"><el-form-item label="发布平台"><el-input v-model="op.source_platform" /></el-form-item></el-col>
                  <el-col :span="8"><el-form-item label="发布时间"><el-input v-model="op.source_published_at" /></el-form-item></el-col>
                </el-row>
                <el-form-item label="审核备注">
                  <el-input v-model="op.reviewer_notes" type="textarea" :rows="2" />
                </el-form-item>
                <el-button type="primary" size="small" @click="saveEdit(op)" :disabled="!canSubmitOpinion(op)">保存</el-button>
              </el-form>
            </div>
          </div>

          <el-empty v-if="!opinions.length && !drafts.length" description="暂无观点记录，可先保存素材后让 AI 生成结构化草稿" :image-size="80" />
        </el-card>
      </el-col>
    </el-row>

    <el-dialog v-model="showTopicDialog" title="议题分类管理" width="720px">
      <div class="topic-manage">
        <div v-for="category in topicCategories" :key="category.id" class="topic-manage-item">
          <div class="topic-manage-header">
            <div>
              <strong>{{ category.name }}</strong>
              <el-tag v-if="category.is_custom" size="small" type="warning" style="margin-left:8px;">自定义</el-tag>
            </div>
            <div style="display:flex; gap:8px;">
              <el-button v-if="category.is_custom" size="small" @click="renameCategory(category)">编辑</el-button>
              <el-button v-if="category.is_custom" size="small" type="danger" plain @click="removeCategory(category)">删除</el-button>
            </div>
          </div>
          <div class="topic-tags">
            <el-tag v-for="topic in category.topics" :key="topic.id" size="small" :type="topic.is_custom ? 'warning' : 'info'" closable :disable-transitions="false" @close="removeTopic(topic)">
              {{ topic.name }}
            </el-tag>
          </div>
          <div class="topic-add-row">
            <el-input v-model="topicDrafts[category.id]" placeholder="新增子议题" />
            <el-button type="primary" @click="addTopic(category)">新增</el-button>
          </div>
        </div>
      </div>
      <el-divider />
      <div class="topic-add-row">
        <el-input v-model="newCategoryName" placeholder="新增自定义类目" />
        <el-button type="primary" @click="addCategory">新增类目</el-button>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  approveOpinion,
  createOpinion,
  createOpinionsBatch,
  createOpinionMaterial,
  createOpinionTopic,
  createOpinionTopicCategory,
  deleteOpinion,
  deleteOpinionTopic,
  deleteOpinionTopicCategory,
  extractOpinions,
  getOpinionAuditLogs,
  getOpinionMaterials,
  getOpinions,
  getOpinionTopics,
  getPerson,
  updateOpinion,
  updateOpinionTopicCategory,
  verifyOpinionSource,
} from '@/api'

const route = useRoute()
const router = useRouter()
const personId = Number(route.params.id)
const personName = ref('')
const generating = ref(false)
const opinions = ref<any[]>([])
const drafts = ref<any[]>([])
const topicCategories = ref<any[]>([])
const materials = ref<any[]>([])
const auditLogs = ref<any[]>([])
const activeMaterialId = ref<number | null>(null)
const showTopicDialog = ref(false)
const newCategoryName = ref('')
const topicDrafts = reactive<Record<number, string>>({})
const materialForm = reactive({
  title: '',
  material_type: '演讲文本',
  raw_text: '',
})

const activeMaterialText = computed(() => {
  if (activeMaterialId.value) {
    const material = materials.value.find(item => item.id === activeMaterialId.value)
    return material?.raw_text || ''
  }
  return materialForm.raw_text
})

async function load() {
  const [pRes, oRes, tRes, mRes, aRes] = await Promise.all([
    getPerson(personId),
    getOpinions(personId),
    getOpinionTopics(),
    getOpinionMaterials(personId),
    getOpinionAuditLogs(personId),
  ])
  personName.value = pRes.data.name
  opinions.value = oRes.data.map((o: any) => ({ ...o, _editing: false }))
  topicCategories.value = tRes.data
  materials.value = mRes.data
  auditLogs.value = aRes.data
  if (materials.value.length && !activeMaterialId.value) {
    activeMaterialId.value = materials.value[0].id
  }
}

async function generateOpinions() {
  generating.value = true
  try {
    const res = await extractOpinions(personName.value, activeMaterialText.value, topicCategories.value)
    drafts.value = (res.data.opinions || []).map((o: any) => {
      const category = topicCategories.value.find((item: any) => item.name === o.category_name) || topicCategories.value.find((item: any) => item.name === '自定义议题类')
      const topic = category?.topics?.find((item: any) => item.name === o.topic_name || item.name === o.topic)
      return {
        ...o,
        material_id: activeMaterialId.value,
        topic_category_id: category?.id,
        topic_id: topic?.id,
        key_quote: o.quote_candidates?.[0] || '',
        quote_candidates: o.quote_candidates || [],
        source_url: '',
        source_platform: '',
        source_published_at: '',
        reviewer_notes: '',
      }
    })
    ElMessage.success(`生成 ${drafts.value.length} 条观点草稿，请补全来源信息并人工确认`)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '生成失败')
  } finally {
    generating.value = false
  }
}

async function saveMaterial() {
  const res = await createOpinionMaterial({
    person_id: personId,
    ...materialForm,
  })
  materials.value.unshift(res.data)
  activeMaterialId.value = res.data.id
  materialForm.title = ''
  materialForm.raw_text = ''
  await loadAuditLogs()
  ElMessage.success('素材已保存')
}

async function saveDraft(i: number) {
  const d = drafts.value[i]
  if (!canSubmitOpinion(d)) return ElMessage.warning('请补全来源链接、发布平台、发布时间，并填写摘要')
  const res = await createOpinion({
    person_id: personId,
    material_id: d.material_id,
    topic_category_id: d.topic_category_id,
    topic_id: d.topic_id,
    topic: d.topic,
    summary: d.summary,
    key_quote: d.key_quote,
    quote_candidates: d.quote_candidates,
    source_url: d.source_url,
    source_platform: d.source_platform,
    source_published_at: d.source_published_at,
    reviewer_notes: d.reviewer_notes,
  })
  opinions.value.unshift({ ...res.data, _editing: false })
  drafts.value.splice(i, 1)
  await loadAuditLogs()
  ElMessage.success('已保存')
}

async function saveAllDrafts() {
  const valid = drafts.value.filter(canSubmitOpinion)
  if (!valid.length) return ElMessage.warning('请先补全来源信息')
  const items = valid.map(d => ({
    person_id: personId,
    material_id: d.material_id,
    topic_category_id: d.topic_category_id,
    topic_id: d.topic_id,
    topic: d.topic,
    summary: d.summary,
    key_quote: d.key_quote,
    quote_candidates: d.quote_candidates,
    source_url: d.source_url,
    source_platform: d.source_platform,
    source_published_at: d.source_published_at,
    reviewer_notes: d.reviewer_notes,
  }))
  const res = await createOpinionsBatch(items)
  opinions.value.unshift(...res.data.map((o: any) => ({ ...o, _editing: false })))
  drafts.value = drafts.value.filter(d => !canSubmitOpinion(d))
  await loadAuditLogs()
  ElMessage.success(`已保存 ${res.data.length} 条`)
}

async function saveEdit(op: any) {
  if (!canSubmitOpinion(op)) return ElMessage.warning('来源链接、发布平台、发布时间不能为空')
  const res = await updateOpinion(op.id, {
    topic: op.topic,
    summary: op.summary,
    key_quote: op.key_quote,
    source_url: op.source_url,
    source_platform: op.source_platform,
    source_published_at: op.source_published_at,
    reviewer_notes: op.reviewer_notes,
  })
  Object.assign(op, res.data, { _editing: false })
  await loadAuditLogs()
  ElMessage.success('已保存')
}

async function verifySource(op: any) {
  await verifyOpinionSource(op.id, { reviewer_notes: op.reviewer_notes || '已完成来源核查' })
  op.review_status = 'source_verified'
  await loadAuditLogs()
  ElMessage.success('已完成来源核查')
}

async function approve(op: any) {
  if (!canSubmitOpinion(op)) return ElMessage.warning('来源字段未补全，无法审定')
  await approveOpinion(op.id, { reviewer_notes: op.reviewer_notes || '已完成人工审定' })
  op.review_status = 'approved'
  await loadAuditLogs()
  ElMessage.success('已完成人工审定')
}

async function doDelete(op: any) {
  await deleteOpinion(op.id)
  opinions.value = opinions.value.filter(o => o.id !== op.id)
  await loadAuditLogs()
  ElMessage.success('已删除')
}

function canSubmitOpinion(op: any) {
  return !!(op.summary?.trim() && op.source_url?.trim() && op.source_platform?.trim() && op.source_published_at?.trim())
}

function draftTopicOptions(categoryId?: number) {
  return topicCategories.value.find((category: any) => category.id === categoryId)?.topics || []
}

function onDraftCategoryChange(draft: any) {
  draft.topic_id = undefined
  draft.topic = ''
}

function syncDraftTopicName(draft: any) {
  const topic = draftTopicOptions(draft.topic_category_id).find((item: any) => item.id === draft.topic_id)
  if (topic) draft.topic = topic.name
}

function topicCategoryName(categoryId?: number) {
  return topicCategories.value.find((category: any) => category.id === categoryId)?.name || '未分类'
}

function statusLabel(status: string) {
  if (status === 'approved') return '已审定'
  if (status === 'source_verified') return '已核查来源'
  return 'AI草稿'
}

function statusTagType(status: string) {
  if (status === 'approved') return 'success'
  if (status === 'source_verified') return 'warning'
  return 'info'
}

function auditActionLabel(action: string) {
  const map: Record<string, string> = {
    create_material: '新增原始素材',
    create_opinion: '新增观点',
    batch_create_opinion: '批量新增观点',
    update_opinion: '编辑观点',
    delete_opinion: '删除观点',
    verify_source: '来源核查',
    approve_opinion: '人工审定',
  }
  return map[action] || action
}

async function loadAuditLogs() {
  const res = await getOpinionAuditLogs(personId)
  auditLogs.value = res.data
}

async function addCategory() {
  if (!newCategoryName.value.trim()) return
  await createOpinionTopicCategory({ name: newCategoryName.value })
  newCategoryName.value = ''
  await loadTopics()
  ElMessage.success('已新增类目')
}

async function renameCategory(category: any) {
  const { value } = await ElMessageBox.prompt('请输入新的类目名称', '编辑类目', {
    inputValue: category.name,
    confirmButtonText: '保存',
    cancelButtonText: '取消',
  })
  await updateOpinionTopicCategory(category.id, { name: value })
  await loadTopics()
  ElMessage.success('已更新类目')
}

async function removeCategory(category: any) {
  await ElMessageBox.confirm(`确认删除类目「${category.name}」？`, '删除确认', { type: 'warning' })
  await deleteOpinionTopicCategory(category.id)
  await loadTopics()
  ElMessage.success('已删除类目')
}

async function addTopic(category: any) {
  const name = (topicDrafts[category.id] || '').trim()
  if (!name) return
  await createOpinionTopic({ category_id: category.id, name })
  topicDrafts[category.id] = ''
  await loadTopics()
  ElMessage.success('已新增子议题')
}

async function removeTopic(topic: any) {
  await deleteOpinionTopic(topic.id)
  await loadTopics()
  ElMessage.success('已删除子议题')
}

async function loadTopics() {
  const res = await getOpinionTopics()
  topicCategories.value = res.data
}

onMounted(load)
</script>

<style scoped>
.page-header { margin-bottom: 4px; }
.card-title { display: flex; align-items: center; gap: 6px; font-weight: 600; }
.panel-header { display:flex; justify-content:space-between; align-items:center; }
.material-actions { display:flex; gap:8px; }
.material-list { margin-bottom: 10px; }
.section-subtitle { margin-bottom: 10px; font-size: 13px; color: #606266; }
.topic-tree { display:flex; flex-direction:column; gap:12px; }
.topic-category-title { margin-bottom: 6px; font-weight: 600; color: #303133; }
.topic-tags { display:flex; gap:6px; flex-wrap:wrap; }
.draft-item { border: 1px dashed #faad14; border-radius: 6px; padding: 12px; margin-top: 12px; background: #fffbe6; }
.draft-header { display: flex; align-items: center; gap: 8px; }
.draft-form { margin-top: 10px; }
.draft-buttons { display:flex; gap:8px; }
.quote-candidates { display:flex; flex-direction:column; align-items:flex-start; gap:8px; }
.opinion-item { border: 1px solid #e8e8e8; border-radius: 6px; padding: 12px; margin-bottom: 10px; }
.opinion-header { display: flex; align-items: center; justify-content: space-between; }
.opinion-readonly { margin-top: 10px; }
.opinion-summary { font-size: 13px; color:#333; line-height:1.8; }
.source-grid { margin-top: 10px; display:grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap:8px; font-size:12px; color:#606266; }
.source-link { color:#409EFF; }
.review-notes { margin-top: 8px; font-size: 12px; color:#909399; }
.audit-action { font-weight: 600; color: #303133; }
.audit-detail { margin-top: 4px; color: #606266; }
.topic-manage { display:flex; flex-direction:column; gap:14px; }
.topic-manage-item { border:1px solid #ebeef5; border-radius:8px; padding:12px; }
.topic-manage-header { display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; }
.topic-add-row { display:flex; gap:8px; margin-top:10px; }
</style>
