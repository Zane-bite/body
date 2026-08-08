<template>
  <div>
    <el-page-header content="模块一：资料录入与AI结构化提取" :icon="null" class="page-header" />

    <el-tabs v-model="activeTab" class="input-tabs">
      <el-tab-pane name="text">
        <template #label><el-icon><DocumentAdd /></el-icon>&nbsp;文本 / URL</template>
      </el-tab-pane>
      <el-tab-pane name="pdf">
        <template #label><el-icon><Document /></el-icon>&nbsp;PDF 上传</template>
      </el-tab-pane>
      <el-tab-pane name="batch">
        <template #label><el-icon><FolderAdd /></el-icon>&nbsp;批量导入</template>
      </el-tab-pane>
    </el-tabs>

    <!-- ── Single-record mode (text / pdf tabs) ─────────────── -->
    <el-row v-if="activeTab !== 'batch'" :gutter="20">

      <!-- Left: input panel -->
      <el-col :span="10">
        <!-- Text / URL tab -->
        <el-card v-if="activeTab === 'text'" shadow="never">
          <template #header>
            <span class="card-title"><el-icon><DocumentAdd /></el-icon> 原始资料输入</span>
          </template>
          <el-form label-position="top">
            <el-form-item>
              <el-radio-group v-model="inputMode" size="small">
                <el-radio-button value="paste">粘贴文本</el-radio-button>
                <el-radio-button value="url">输入 URL</el-radio-button>
              </el-radio-group>
            </el-form-item>

            <template v-if="inputMode === 'url'">
              <el-alert type="info" :closable="false" style="margin-bottom:12px">
                支持 Wikipedia 词条（自动识别正文）及其他新闻/官方网页
              </el-alert>
              <el-form-item label="Wikipedia 或网页 URL">
                <el-input v-model="urlInput" placeholder="https://zh.wikipedia.org/wiki/..." clearable>
                  <template #prefix><el-icon><Link /></el-icon></template>
                </el-input>
              </el-form-item>
              <el-button type="primary" size="large" :loading="extracting"
                :disabled="!urlInput.trim()" @click="doExtractFromUrl" style="width:100%">
                <el-icon><Aim /></el-icon>
                {{ extracting ? '抓取并提取中…' : '抓取页面并 AI 提取' }}
              </el-button>
            </template>

            <template v-else>
              <el-form-item label="来源 URL（用于溯源）">
                <el-input v-model="sourceUrl" placeholder="https://..." clearable />
              </el-form-item>
              <el-form-item label="原始文本（Wikipedia / 新闻 / 官方简历）">
                <el-input v-model="rawText" type="textarea" :rows="14" resize="none"
                  placeholder="将人物资料粘贴至此，支持 Wikipedia 词条、新闻简历、官方声明等…" />
              </el-form-item>
              <el-button type="primary" size="large" :loading="extracting"
                :disabled="!rawText.trim()" @click="doExtract" style="width:100%">
                <el-icon><MagicStick /></el-icon>
                {{ extracting ? 'AI 提取中…' : 'AI 自动提取字段' }}
              </el-button>
            </template>
          </el-form>
        </el-card>

        <!-- PDF upload tab -->
        <el-card v-else-if="activeTab === 'pdf'" shadow="never">
          <template #header>
            <span class="card-title"><el-icon><Document /></el-icon> PDF 简历上传</span>
          </template>
          <el-upload drag :auto-upload="false" accept=".pdf" :limit="1"
            :on-change="handlePdfChange" :on-remove="() => (pdfFile = null)">
            <el-icon style="font-size:48px;color:#c0c4cc;margin-bottom:8px"><UploadFilled /></el-icon>
            <div class="el-upload__text">拖拽 PDF 至此，或 <em>点击选择</em></div>
            <template #tip>
              <div class="el-upload__tip" style="text-align:center">仅支持文字版 PDF（非扫描图片件）</div>
            </template>
          </el-upload>
          <el-alert v-if="pdfFile" type="success" :closable="false" style="margin-top:12px">
            已选择：{{ pdfFile.name }}
          </el-alert>
          <el-form label-position="top" style="margin-top:16px">
            <el-form-item label="来源 URL（可选）">
              <el-input v-model="sourceUrl" placeholder="https://..." clearable />
            </el-form-item>
          </el-form>
          <el-button type="primary" size="large" :loading="extracting"
            :disabled="!pdfFile" @click="doExtractFromPdf" style="width:100%;margin-top:4px">
            <el-icon><MagicStick /></el-icon>
            {{ extracting ? 'AI 提取中…' : 'AI 自动提取字段' }}
          </el-button>
        </el-card>
      </el-col>

      <!-- Right: review panel -->
      <el-col :span="14">

        <!-- Skeleton while extracting -->
        <el-card v-if="extracting" shadow="never">
          <el-skeleton animated :rows="18" />
        </el-card>

        <!-- Review cards -->
        <div v-else-if="reviewReady" class="review-panel">

          <!-- ① Progress header -->
          <div class="review-header">
            <div class="rh-left">
              <el-icon><Edit /></el-icon>
              <span>人工复核</span>
            </div>
            <div class="rh-stats">
              <span class="stat-ok">✓ {{ verifiedCount }} 已确认</span>
              <span v-if="pendingCount" class="stat-warn">⚠ {{ pendingCount }} 待核查</span>
              <span class="stat-dim">/ {{ totalFieldCount }} 字段</span>
            </div>
          </div>

          <!-- ② Global source URL bar -->
          <div class="global-src-bar">
            <el-input v-model="globalSourceUrl" size="small"
              placeholder="记录来源 URL（必填）— 填写后可同步到各字段">
              <template #prepend><el-icon><Link /></el-icon> 全局来源</template>
              <template #append>
                <el-button size="small" @click="propagateGlobalSource">→ 同步到所有字段</el-button>
              </template>
            </el-input>
          </div>

          <!-- ③ Field groups -->
          <template v-for="group in fieldGroups" :key="group.title">
            <div class="group-title">{{ group.title }}</div>
            <div class="review-grid">
              <div
                v-for="f in group.fields" :key="f.key"
                class="field-card"
                :class="[cardClass(f.key), { 'field-full': f.full }]"
              >
                <!-- Card header -->
                <div class="fc-head">
                  <span class="fc-label">{{ f.label }}</span>
                  <el-tag :type="badgeType(f.key)" size="small" effect="dark" class="fc-badge">
                    {{ badgeText(f.key) }}
                  </el-tag>
                  <el-button v-if="!fs(f.key).noData" text size="small" type="info"
                    class="fc-nodata-btn" @click="setNoData(f.key, true)">
                    无资料
                  </el-button>
                  <el-button v-else text size="small" type="warning"
                    class="fc-nodata-btn" @click="setNoData(f.key, false)">
                    ↩ 取消
                  </el-button>
                </div>

                <!-- Value input -->
                <el-input
                  v-if="!f.textarea"
                  v-model="fs(f.key).value"
                  :disabled="fs(f.key).noData"
                  :placeholder="fs(f.key).noData ? '— 无资料 —' : `输入 ${f.label}`"
                  @input="onValueInput(f.key)"
                  clearable
                />
                <el-input
                  v-else
                  v-model="fs(f.key).value"
                  type="textarea"
                  :rows="f.rows || 2"
                  :disabled="fs(f.key).noData"
                  @input="onValueInput(f.key)"
                />

                <!-- Low-confidence confirm button -->
                <el-button
                  v-if="fs(f.key).confidence === 'low' && !fs(f.key).reviewed && !fs(f.key).noData"
                  type="warning" size="small" style="width:100%;margin-top:2px"
                  @click="confirmField(f.key)"
                >
                  <el-icon><CircleCheck /></el-icon>&nbsp;我已核查，值正确
                </el-button>

                <!-- Per-field source URL -->
                <div class="fc-source">
                  <el-input
                    v-model="fs(f.key).sourceUrl"
                    size="small"
                    :placeholder="needsSrc(f.key) ? '⚠ 请填写该字段来源 URL' : '来源 URL（可选，可继承全局）'"
                    :class="{ 'src-warn': needsSrc(f.key) && !fs(f.key).sourceUrl.trim() }"
                  >
                    <template #prefix>
                      <el-icon style="color:#c0c4cc;font-size:11px"><Link /></el-icon>
                    </template>
                    <template #suffix>
                      <el-tooltip content="继承全局来源 URL" placement="top">
                        <el-button link size="small" @click="inheritSrc(f.key)">↓</el-button>
                      </el-tooltip>
                    </template>
                  </el-input>
                </div>
              </div>
            </div>
          </template>

          <!-- ④ Footer: notes + errors + actions -->
          <div class="review-footer">
            <el-form label-position="top">
              <el-form-item label="操作员备注（可选）">
                <el-input v-model="reviewNotes" type="textarea" :rows="2" placeholder="审核备注…" />
              </el-form-item>
            </el-form>

            <el-alert v-if="reviewErrors.length" type="error" :closable="false" style="margin-bottom:12px">
              <ul class="error-list">
                <li v-for="e in reviewErrors" :key="e">{{ e }}</li>
              </ul>
            </el-alert>

            <div style="display:flex;gap:12px">
              <el-button type="success" size="large" @click="saveDraft" :loading="saving" style="flex:1">
                <el-icon><DocumentChecked /></el-icon> 保存草稿
              </el-button>
              <el-button type="primary" size="large" @click="saveAndConfirm" :loading="saving" style="flex:1">
                <el-icon><Select /></el-icon> 确认入库
              </el-button>
            </div>
          </div>
        </div>

        <el-empty v-else description="输入资料后点击提取按钮" :image-size="120" style="margin-top:60px" />
      </el-col>
    </el-row>

    <!-- ── Batch mode ─────────────────────────────────────────── -->
    <el-row v-else :gutter="20">
      <el-col :span="9">
        <el-card shadow="never">
          <template #header>
            <span class="card-title"><el-icon><FolderAdd /></el-icon> 批量文件上传</span>
          </template>

          <el-upload drag :auto-upload="false" accept=".csv,.txt" :limit="1"
            :on-change="handleBatchChange" :on-remove="() => { batchFile = null; batchResults.splice(0) }">
            <el-icon style="font-size:48px;color:#c0c4cc;margin-bottom:8px"><UploadFilled /></el-icon>
            <div class="el-upload__text">拖拽 CSV / TXT 至此，或 <em>点击选择</em></div>
            <template #tip>
              <div class="el-upload__tip" style="text-align:center">最多处理 50 条，编码建议 UTF-8</div>
            </template>
          </el-upload>

          <el-divider>格式说明</el-divider>

          <el-collapse>
            <el-collapse-item name="csv-direct">
              <template #title><span class="fmt-title">CSV — 结构化直接导入（无需AI）</span></template>
              <div class="fmt-body">
                <p>第一行为字段名，可用列：</p>
                <p class="field-list">name · name_en · birth_date · nationality · current_position · party · source_url …</p>
                <pre class="code-block">name,nationality,current_position
张三,中国,国务院总理</pre>
              </div>
            </el-collapse-item>
            <el-collapse-item name="csv-ai">
              <template #title><span class="fmt-title">CSV — 含 text 列（AI 提取）</span></template>
              <div class="fmt-body">
                <p>含 <code>text</code> 列，每行原文由 AI 自动结构化：</p>
                <pre class="code-block">text,source_url
"张三，男，1960年生于…",https://…</pre>
              </div>
            </el-collapse-item>
            <el-collapse-item name="txt-blocks">
              <template #title><span class="fmt-title">TXT — 多段文本（AI 提取）</span></template>
              <div class="fmt-body">
                <p>记录间用 <code>---</code> 分隔（或三个空行）：</p>
                <pre class="code-block">张三，1960年生，现任…
---
李四，1955年生，曾任…</pre>
              </div>
            </el-collapse-item>
          </el-collapse>

          <div style="display:flex;gap:8px;margin-top:16px">
            <el-button style="flex:1" @click="downloadCsvTemplate">
              <el-icon><Download /></el-icon> 下载模板
            </el-button>
            <el-button type="primary" style="flex:2" :loading="batchProcessing"
              :disabled="!batchFile" @click="doBatchImport">
              <el-icon><Operation /></el-icon>
              {{ batchProcessing ? `处理中 ${batchDone}/${batchTotal}…` : '开始批量处理' }}
            </el-button>
          </div>
        </el-card>
      </el-col>

      <el-col :span="15">
        <el-card v-if="batchResults.length > 0" shadow="never">
          <template #header>
            <div style="display:flex;justify-content:space-between;align-items:center">
              <span class="card-title">
                <el-icon><Tickets /></el-icon> 批量结果
                <el-tag type="success" size="small" style="margin-left:8px">{{ batchSuccessCount }} 条成功</el-tag>
                <el-tag v-if="batchErrorCount" type="danger" size="small" style="margin-left:4px">{{ batchErrorCount }} 条失败</el-tag>
              </span>
              <el-button type="success" size="small" :loading="saving" @click="saveAllDrafts">
                <el-icon><DocumentChecked /></el-icon> 全部保存草稿
              </el-button>
            </div>
          </template>
          <el-table :data="batchResults" stripe border size="small">
            <el-table-column type="index" width="42" />
            <el-table-column label="状态" width="66">
              <template #default="{ row }">
                <el-tag :type="row.status === 'success' ? 'success' : 'danger'" size="small">
                  {{ row.status === 'success' ? '成功' : '失败' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="姓名" width="90">
              <template #default="{ row }">{{ row.extracted?.name || '—' }}</template>
            </el-table-column>
            <el-table-column label="国籍" width="80">
              <template #default="{ row }">{{ row.extracted?.nationality || '' }}</template>
            </el-table-column>
            <el-table-column label="职务 / 错误">
              <template #default="{ row }">
                <span v-if="row.status === 'error'" style="color:#f56c6c;font-size:12px">{{ row.error }}</span>
                <span v-else>{{ row.extracted?.current_position || '' }}</span>
              </template>
            </el-table-column>
            <el-table-column label="置信度" width="75">
              <template #default="{ row }">
                <el-tag v-if="row.confidence_issues?.length" type="warning" size="small">
                  {{ row.confidence_issues.length }} 项低
                </el-tag>
                <span v-else-if="row.status === 'success'" style="color:#67c23a">✓</span>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="82">
              <template #default="{ row }">
                <el-button v-if="row.status === 'success' && !row.saved"
                  type="primary" link size="small" @click="saveSingleDraft(row)">
                  保存草稿
                </el-button>
                <el-tag v-else-if="row.saved" type="info" size="small">已保存</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
        <el-empty v-else description="选择文件后点击「开始批量处理」" :image-size="120" style="margin-top:60px" />
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useRouter } from 'vue-router'
import { extractPerson, extractFromUrl, extractFromPdf, createPerson, confirmPerson } from '@/api'

const router = useRouter()

// ─── Tab ─────────────────────────────────────────────────────
const activeTab = ref<'text' | 'pdf' | 'batch'>('text')
watch(activeTab, resetAll)

// ─── Input panel state ────────────────────────────────────────
const inputMode = ref<'paste' | 'url'>('paste')
const rawText = ref('')
const sourceUrl = ref('')
const urlInput = ref('')
const pdfFile = ref<File | null>(null)
const extracting = ref(false)
const saving = ref(false)

// ─── Review state ─────────────────────────────────────────────
interface FieldState {
  value: string
  sourceUrl: string
  confidence: 'high' | 'low' | 'empty'
  reviewed: boolean   // operator confirmed a low-confidence field
  noData: boolean     // operator marked "无资料"
}

const fieldStates = reactive<Record<string, FieldState>>({})
const globalSourceUrl = ref('')
const reviewNotes = ref('')
const reviewReady = ref(false)
const reviewErrors = ref<string[]>([])

// ─── Field definitions ────────────────────────────────────────
const fieldGroups = [
  {
    title: '基本信息',
    fields: [
      { key: 'name', label: '姓名（中文）' },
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
      { key: 'incumbent_status', label: '任职状态（现任/前任）' },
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
      { key: 'education_institution', label: '就读院校（最高学历）' },
      { key: 'education_degree', label: '最高学位' },
      { key: 'education_major', label: '专业/研究方向' },
      { key: 'education_year', label: '毕业年份' },
      { key: 'education', label: '教育背景（完整描述）', textarea: true, rows: 3, full: true },
    ],
  },
  {
    title: '职业履历',
    fields: [
      { key: 'pre_political_career', label: '从政前职业经历', textarea: true, rows: 2, full: true },
      { key: 'organizations', label: '曾任职机构/组织', textarea: true, rows: 2, full: true },
      { key: 'career_history', label: '完整从政履历（时间顺序）', textarea: true, rows: 4, full: true },
    ],
  },
  {
    title: '社会关系与标签',
    fields: [
      { key: 'spouse', label: '配偶' },
      { key: 'children', label: '子女' },
      { key: 'allies', label: '重要盟友（逗号分隔）' },
      { key: 'opponents', label: '主要对手（逗号分隔）' },
      { key: 'tags', label: '关键标签（逗号分隔）', full: true },
    ],
  },
] as const

type FieldDef = { key: string; label: string; textarea?: boolean; rows?: number; full?: boolean }
const allFields = computed<FieldDef[]>(() => fieldGroups.flatMap(g => g.fields as unknown as FieldDef[]))

// ─── Review computed ──────────────────────────────────────────
const totalFieldCount = computed(() => allFields.value.length)

const verifiedCount = computed(() =>
  allFields.value.filter(f => {
    const s = fieldStates[f.key]
    if (!s) return false
    return s.noData || s.confidence === 'high' || s.reviewed || (s.confidence === 'empty' && s.value.trim())
  }).length
)

const pendingCount = computed(() =>
  allFields.value.filter(f => {
    const s = fieldStates[f.key]
    return s?.confidence === 'low' && !s.reviewed && !s.noData
  }).length
)

// ─── Field state helpers ──────────────────────────────────────
/** Safe accessor — returns a fallback if state not yet initialized */
function fs(key: string): FieldState {
  return fieldStates[key] ?? { value: '', sourceUrl: '', confidence: 'empty', reviewed: false, noData: false }
}

function cardClass(key: string): string {
  const s = fieldStates[key]
  if (!s) return 'state-empty'
  if (s.noData) return 'state-no-data'
  if (s.confidence === 'low' && !s.reviewed) return 'state-low'
  if (s.confidence === 'low' && s.reviewed) return 'state-verified'
  if (s.confidence === 'high') return 'state-high'
  if (s.value.trim()) return 'state-manual'
  return 'state-empty'
}

function badgeType(key: string): '' | 'success' | 'warning' | 'info' | 'danger' {
  const s = fieldStates[key]
  if (!s || (!s.value && s.confidence === 'empty' && !s.noData)) return 'info'
  if (s.noData) return 'info'
  if (s.confidence === 'low' && !s.reviewed) return 'warning'
  return 'success'
}

function badgeText(key: string): string {
  const s = fieldStates[key]
  if (!s || (!s.value && s.confidence === 'empty' && !s.noData)) return '未提取'
  if (s.noData) return '无资料'
  if (s.confidence === 'low' && !s.reviewed) return '⚠ 待核查'
  if (s.confidence === 'low' && s.reviewed) return '✓ 已核查'
  if (s.confidence === 'high') return '✓ 高置信度'
  if (s.value.trim()) return '✓ 已填写'
  return '未提取'
}

/** Whether this field REQUIRES a source URL before confirming */
function needsSrc(key: string): boolean {
  const s = fieldStates[key]
  if (!s) return false
  return (s.confidence === 'low' && s.reviewed && !s.noData) ||
    (s.confidence === 'empty' && s.value.trim() !== '' && !s.noData)
}

function confirmField(key: string) {
  if (fieldStates[key]) fieldStates[key].reviewed = true
}

function setNoData(key: string, val: boolean) {
  if (!fieldStates[key]) return
  fieldStates[key].noData = val
  if (val) fieldStates[key].reviewed = true
}

function onValueInput(key: string) {
  const s = fieldStates[key]
  if (!s) return
  // Auto-confirm when operator edits a low-confidence field
  if (s.confidence === 'low' && s.value.trim()) s.reviewed = true
}

function inheritSrc(key: string) {
  if (fieldStates[key]) fieldStates[key].sourceUrl = globalSourceUrl.value
}

function propagateGlobalSource() {
  for (const f of allFields.value) {
    if (fieldStates[f.key]) fieldStates[f.key].sourceUrl = globalSourceUrl.value
  }
  ElMessage.success('已同步到所有字段')
}

// ─── Init / reset ─────────────────────────────────────────────
function initReviewState(aiData: Record<string, any>, confidenceIssues: string[], srcUrl: string) {
  globalSourceUrl.value = srcUrl
  reviewNotes.value = ''
  reviewErrors.value = []

  for (const f of allFields.value) {
    const raw = aiData[f.key]
    const strVal = raw === null || raw === undefined ? '' : String(raw).trim()
    const isEmpty = strVal === '' || strVal === 'null'
    const isLow = confidenceIssues.includes(f.key)

    fieldStates[f.key] = {
      value: isEmpty ? '' : strVal,
      sourceUrl: srcUrl,
      confidence: isEmpty ? 'empty' : (isLow ? 'low' : 'high'),
      reviewed: !isLow,  // auto-reviewed only for high-confidence
      noData: false,
    }
  }
  reviewReady.value = true
}

function resetAll() {
  reviewReady.value = false
  reviewErrors.value = []
  globalSourceUrl.value = ''
  reviewNotes.value = ''
  for (const key of Object.keys(fieldStates)) delete fieldStates[key]
}

// ─── Apply AI extraction result ───────────────────────────────
function applyExtracted(data: any, srcUrl?: string) {
  const ci: string[] = data.confidence_issues || []
  initReviewState(data.extracted || {}, ci, srcUrl || '')
  if (ci.length) {
    ElMessage.warning(`提取完成，${ci.length} 个低置信度字段已标黄，请点击「我已核查」逐一确认`)
  } else {
    ElMessage.success('提取完成，请快速确认各字段后入库')
  }
}

// ─── Extraction triggers ──────────────────────────────────────
async function doExtract() {
  if (!rawText.value.trim()) return
  extracting.value = true
  resetAll()
  try {
    const res = await extractPerson(rawText.value, sourceUrl.value)
    applyExtracted(res.data, sourceUrl.value)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '提取失败，请检查后端服务或 AI 配置')
  } finally {
    extracting.value = false
  }
}

async function doExtractFromUrl() {
  if (!urlInput.value.trim()) return
  extracting.value = true
  resetAll()
  try {
    const res = await extractFromUrl(urlInput.value)
    applyExtracted(res.data, urlInput.value)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '抓取失败，请检查 URL 或网络连接')
  } finally {
    extracting.value = false
  }
}

function handlePdfChange(uploadFile: any) {
  pdfFile.value = uploadFile.raw as File
}

async function doExtractFromPdf() {
  if (!pdfFile.value) return
  extracting.value = true
  resetAll()
  try {
    const res = await extractFromPdf(pdfFile.value)
    applyExtracted(res.data, sourceUrl.value)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || 'PDF 提取失败')
  } finally {
    extracting.value = false
  }
}

// ─── Review validation & build submission ─────────────────────
function validate(): boolean {
  const errors: string[] = []

  if (!globalSourceUrl.value.trim()) {
    errors.push('全局来源 URL 不能为空')
  }
  for (const f of allFields.value) {
    const s = fieldStates[f.key]
    if (!s) continue
    if (s.confidence === 'low' && !s.reviewed && !s.noData) {
      errors.push(`「${f.label}」置信度低，请点击"我已核查"确认或标注"无资料"`)
    }
    if (needsSrc(f.key) && !s.sourceUrl.trim()) {
      errors.push(`「${f.label}」已确认/填写，需填写该字段来源 URL`)
    }
  }

  reviewErrors.value = errors
  return errors.length === 0
}

function buildData(): Record<string, any> {
  const data: Record<string, any> = {}
  for (const f of allFields.value) {
    const s = fieldStates[f.key]
    const rawValue = s?.noData ? '' : (s?.value ?? '')
    if (['age', 'first_elected_year', 'reelection_count'].includes(f.key)) {
      const text = String(rawValue).trim()
      data[f.key] = text ? Number(text) : null
    } else {
      data[f.key] = rawValue
    }
  }
  data.source_url = globalSourceUrl.value
  data.notes = reviewNotes.value
  return data
}

// ─── Save ─────────────────────────────────────────────────────
async function saveDraft() {
  const data = buildData()
  if (!data.name?.trim()) return ElMessage.warning('姓名不能为空')
  saving.value = true
  try {
    const res = await createPerson({ ...data, status: 'draft' })
    ElMessage.success('草稿已保存')
    router.push(`/persons/${res.data.id}`)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}

async function saveAndConfirm() {
  if (!validate()) {
    ElMessage.error(`请先解决 ${reviewErrors.value.length} 个核查问题`)
    return
  }
  const data = buildData()
  if (!data.name?.trim()) return ElMessage.warning('姓名不能为空')
  saving.value = true
  try {
    const res = await createPerson({ ...data, status: 'draft' })
    await confirmPerson(res.data.id)
    ElMessage.success('已确认入库')
    router.push(`/persons/${res.data.id}`)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}

// ─── Batch mode ───────────────────────────────────────────────
const batchFile = ref<File | null>(null)
const batchResults = reactive<any[]>([])
const batchProcessing = ref(false)
const batchDone = ref(0)
const batchTotal = ref(0)

const batchSuccessCount = computed(() => batchResults.filter(r => r.status === 'success').length)
const batchErrorCount = computed(() => batchResults.filter(r => r.status === 'error').length)

function handleBatchChange(uploadFile: any) {
  batchFile.value = uploadFile.raw as File
  batchResults.splice(0)
}

function parseCsvRow(line: string): string[] {
  const result: string[] = []
  let cur = '', inQ = false
  for (const ch of line) {
    if (ch === '"') inQ = !inQ
    else if (ch === ',' && !inQ) { result.push(cur); cur = '' }
    else cur += ch
  }
  result.push(cur)
  return result
}

function parseCsv(text: string): Record<string, string>[] {
  const lines = text.split(/\r?\n/).filter(l => l.trim())
  if (lines.length < 2) return []
  const headers = parseCsvRow(lines[0]).map(h => h.trim())
  return lines.slice(1).map(line => {
    const vals = parseCsvRow(line)
    return Object.fromEntries(headers.map((h, i) => [h, (vals[i] || '').trim()]))
  }).filter(row => Object.values(row).some(v => v))
}

const VALID_FIELDS = new Set([
  'name', 'name_en', 'birth_date', 'age', 'birth_place', 'gender', 'nationality', 'ethnicity',
  'current_position', 'past_positions', 'party', 'constituency', 'first_elected_year', 'reelection_count', 'incumbent_status', 'term_start', 'term_end',
  'chamber', 'committee_seats', 'education', 'education_institution', 'education_degree',
  'education_major', 'education_year', 'career_history', 'pre_political_career', 'organizations',
  'spouse', 'children', 'allies', 'opponents', 'tags', 'source_url', 'notes',
])

async function doBatchImport() {
  if (!batchFile.value) return
  batchProcessing.value = true
  batchResults.splice(0)
  batchDone.value = 0

  const text = await batchFile.value.text()
  const fname = batchFile.value.name.toLowerCase()

  type Rec = { type: 'structured'; data: Record<string, string> } | { type: 'ai'; data: string; sourceUrl?: string }
  const records: Rec[] = []

  if (fname.endsWith('.csv')) {
    for (const row of parseCsv(text).slice(0, 50)) {
      if (row.text) records.push({ type: 'ai', data: row.text, sourceUrl: row.source_url })
      else records.push({ type: 'structured', data: Object.fromEntries(Object.entries(row).filter(([k, v]) => VALID_FIELDS.has(k) && v)) })
    }
  } else if (fname.endsWith('.txt')) {
    const blocks = text.split(/\n---+\n/).flatMap(b => b.split(/\n{3,}/)).map(b => b.trim()).filter(b => b.length > 20)
    for (const block of blocks.slice(0, 50)) records.push({ type: 'ai', data: block })
  } else {
    ElMessage.error('仅支持 .csv 或 .txt 文件')
    batchProcessing.value = false
    return
  }

  batchTotal.value = records.length
  for (let i = 0; i < records.length; i++) {
    const rec = records[i]
    try {
      if (rec.type === 'structured') {
        const ok = !!rec.data.name
        batchResults.push({ index: i, status: ok ? 'success' : 'error', extracted: ok ? rec.data : null, error: ok ? undefined : '缺少 name 字段', confidence_issues: [], saved: false })
      } else {
        const res = await extractPerson(rec.data, rec.sourceUrl)
        const ext = res.data.extracted || {}
        if (rec.sourceUrl) ext.source_url = rec.sourceUrl
        batchResults.push({ index: i, status: 'success', extracted: ext, confidence_issues: res.data.confidence_issues || [], saved: false })
      }
    } catch (e: any) {
      batchResults.push({ index: i, status: 'error', error: e.response?.data?.detail || String(e), extracted: null, confidence_issues: [], saved: false })
    }
    batchDone.value = i + 1
  }
  batchProcessing.value = false
  ElMessage.success(`批量处理完成：${batchSuccessCount.value} 条成功，${batchErrorCount.value} 条失败`)
}

async function saveSingleDraft(row: any) {
  if (!row.extracted?.name) return ElMessage.warning('姓名为空，无法保存')
  try {
    await createPerson({ ...row.extracted, status: 'draft' })
    row.saved = true
    ElMessage.success(`${row.extracted.name} 草稿已保存`)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  }
}

async function saveAllDrafts() {
  const pending = batchResults.filter(r => r.status === 'success' && !r.saved)
  if (!pending.length) return ElMessage.info('无待保存记录')
  saving.value = true
  let ok = 0
  for (const row of pending) {
    try { await createPerson({ ...row.extracted, status: 'draft' }); row.saved = true; ok++ } catch {}
  }
  saving.value = false
  ElMessage.success(`已保存 ${ok} 条草稿`)
}

function downloadCsvTemplate() {
  const headers = 'name,name_en,birth_date,age,birth_place,gender,nationality,ethnicity,current_position,past_positions,party,constituency,first_elected_year,reelection_count,incumbent_status,term_start,term_end,chamber,committee_seats,education,education_institution,education_degree,education_major,education_year,career_history,pre_political_career,organizations,spouse,children,allies,opponents,tags,source_url,notes'
  const blob = new Blob(['﻿' + headers + '\n'], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url; a.download = '人物批量导入模板.csv'; a.click()
  URL.revokeObjectURL(url)
}
</script>

<style scoped>
.page-header { margin-bottom: 4px }
:deep(.el-tabs__header) { margin-bottom: 12px }
.card-title { display:flex; align-items:center; gap:6px; font-weight:600 }
:deep(.el-upload-dragger) { padding: 24px }

/* ── Review panel ────────────────────────────────────────────── */
.review-panel { display:flex; flex-direction:column; gap:0; }

.review-header {
  display: flex;
  align-items: center;
  background: #0C2340;
  color: #fff;
  padding: 10px 16px;
  border-radius: 8px 8px 0 0;
  gap: 10px;
  font-size: 14px;
  font-weight: 600;
}
.rh-left { display:flex; align-items:center; gap:6px; flex:1; }
.rh-stats { display:flex; gap:14px; font-size:12px; }
.stat-ok  { color:#95d475; font-weight:700; }
.stat-warn { color:#f3d19e; font-weight:700; }
.stat-dim  { color:#7a8fa8; }

.global-src-bar {
  background: #f5f7fa;
  padding: 8px 12px;
  border: 1px solid #e4e7ed;
  border-top: none;
  margin-bottom: 4px;
}

.group-title {
  font-size: 11px;
  font-weight: 700;
  color: #909399;
  letter-spacing: 0.6px;
  text-transform: uppercase;
  padding: 10px 0 5px;
  border-bottom: 1px solid #f0f0f0;
  margin: 4px 0 6px;
}

/* ── Review grid ─────────────────────────────────────────────── */
.review-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  margin-bottom: 4px;
}
.field-full { grid-column: 1 / -1; }

/* ── Field card base ─────────────────────────────────────────── */
.field-card {
  border: 2px solid #e4e7ed;
  border-radius: 8px;
  padding: 9px 10px;
  background: #fafafa;
  display: flex;
  flex-direction: column;
  gap: 7px;
  transition: border-color .15s, background .15s;
}

/* State variants */
.state-high     { border-color: #b3e19d; background: #f0f9eb; }
.state-low      { border-color: #f3d19e; background: #fdf6ec; }
.state-verified { border-color: #b3e19d; background: #f0f9eb; }
.state-manual   { border-color: #a0d911; background: #fcffe6; }
.state-empty    { border-color: #e4e7ed; background: #fafafa; }
.state-no-data  { border-color: #d0d3d9; background: #f5f7fa; opacity: .75; }

/* ── Field card internals ────────────────────────────────────── */
.fc-head {
  display: flex;
  align-items: center;
  gap: 5px;
  min-height: 22px;
}
.fc-label {
  font-size: 12px;
  font-weight: 600;
  color: #303133;
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.fc-badge  { flex-shrink: 0; }
.fc-nodata-btn { flex-shrink: 0; font-size: 11px !important; padding: 0 4px !important; }

.fc-source { margin-top: -1px; }
:deep(.src-warn .el-input__wrapper) {
  border-color: #f56c6c !important;
  box-shadow: 0 0 0 1px #f56c6c inset !important;
}

/* ── Review footer ───────────────────────────────────────────── */
.review-footer {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid #f0f0f0;
}
.error-list { margin: 0; padding-left: 16px; font-size: 13px; }

/* ── Batch / format ──────────────────────────────────────────── */
.fmt-title { font-size:13px; font-weight:500; }
.fmt-body  { font-size:12px; color:#555; line-height:1.8; padding:4px 0; }
.field-list { color:#1D4E89; font-size:11px; word-break:break-all; margin:4px 0; }
.code-block {
  background:#f5f7fa; border:1px solid #e4e7ed; border-radius:4px;
  padding:8px 10px; font-size:11px; margin:6px 0 0; white-space:pre; overflow-x:auto;
}
code { background:#f0f2f5; padding:1px 4px; border-radius:3px; font-size:12px; }
</style>
