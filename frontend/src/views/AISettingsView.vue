<template>
  <div>
    <el-page-header content="AI 接口设置" :icon="null" class="page-header" />

    <el-row :gutter="20" style="margin-top: 16px;">
      <el-col :span="16">
        <el-card shadow="never">
          <template #header>
            <div class="panel-header">
              <span class="panel-title">用户自助配置模型</span>
              <el-tag :type="statusTagType" size="small">{{ statusLabel }}</el-tag>
            </div>
          </template>

          <el-alert
            type="info"
            :closable="false"
            title="保存后，模块一资料提取、模块三观点分析、模块四画像与报告都会统一调用当前所选模型。"
            style="margin-bottom: 16px;"
          />

          <el-form label-position="top">
            <el-form-item label="服务商">
              <el-select v-model="form.provider" style="width: 100%" @change="onProviderChange">
                <el-option
                  v-for="item in providerOptions"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </el-form-item>

            <el-form-item label="模型名称">
              <el-select
                v-if="currentProvider?.models?.length"
                v-model="form.model_name"
                filterable
                allow-create
                default-first-option
                style="width: 100%"
                placeholder="选择或输入模型名称"
              >
                <el-option
                  v-for="item in currentProvider.models"
                  :key="item"
                  :label="item"
                  :value="item"
                />
              </el-select>
              <el-input
                v-else
                v-model="form.model_name"
                placeholder="请输入模型名称，例如 deepseek-chat / gpt-4o-mini"
              />
            </el-form-item>

            <el-form-item label="API Key">
              <el-input
                v-model="form.api_key"
                type="password"
                show-password
                placeholder="请输入可直接调用所选模型的 API Key"
              />
            </el-form-item>

            <el-form-item label="Base URL">
              <el-input
                v-model="form.base_url"
                :disabled="!needsCustomBaseUrl && !!currentProvider?.default_base_url"
                :placeholder="baseUrlPlaceholder"
              />
              <div class="hint-text">
                {{ needsCustomBaseUrl ? '当前服务商必须填写兼容接口地址。' : '官方服务商会自动使用默认地址，也可查看默认值。' }}
              </div>
            </el-form-item>

            <div class="action-row">
              <el-button :loading="testing" @click="handleTest">测试连通性</el-button>
              <el-button type="primary" :loading="saving" @click="handleSave">保存并启用</el-button>
              <el-button @click="loadConfig">刷新当前配置</el-button>
            </div>
          </el-form>
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card shadow="never">
          <template #header>
            <span class="panel-title">当前状态</span>
          </template>

          <div class="meta-list">
            <div><strong>配置来源：</strong>{{ sourceLabel }}</div>
            <div><strong>当前服务商：</strong>{{ currentConfig.provider || '未设置' }}</div>
            <div><strong>当前模型：</strong>{{ currentConfig.model_name || '未设置' }}</div>
            <div><strong>Base URL：</strong>{{ currentConfig.base_url || '未设置' }}</div>
            <div><strong>API Key：</strong>{{ currentConfig.api_key_masked || '未设置' }}</div>
          </div>

          <el-divider />

          <div class="hint-block">
            <div class="hint-title">建议用法</div>
            <div>DeepSeek：选择 `DeepSeek 官方`，模型可用 `deepseek-chat` 或 `deepseek-reasoner`。</div>
            <div>OpenAI：选择 `OpenAI 官方`，模型可用 `gpt-4o-mini` 等。</div>
            <div>兼容接口：选择 `OpenAI 兼容接口`，同时填写你自己的 `Base URL`。</div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { getAiSettings, testAiSettings, testCurrentAiSettings, updateAiSettings } from '@/api'

type ProviderOption = {
  value: string
  label: string
  default_base_url: string
  requires_base_url: boolean
  models: string[]
}

const loading = ref(false)
const saving = ref(false)
const testing = ref(false)
const providerOptions = ref<ProviderOption[]>([])
const currentConfig = reactive({
  provider: '',
  model_name: '',
  base_url: '',
  api_key_masked: '',
  source: 'none',
  api_key_configured: false,
})

const form = reactive({
  provider: 'deepseek',
  model_name: 'deepseek-chat',
  api_key: '',
  base_url: '',
})

const currentProvider = computed(() =>
  providerOptions.value.find(item => item.value === form.provider)
)

const needsCustomBaseUrl = computed(() => !!currentProvider.value?.requires_base_url)

const baseUrlPlaceholder = computed(() => {
  if (needsCustomBaseUrl.value) return '请输入兼容接口地址，例如 https://your-endpoint.example.com/v1'
  return currentProvider.value?.default_base_url || '系统将自动选择默认地址'
})

const statusTagType = computed(() => currentConfig.api_key_configured && currentConfig.model_name ? 'success' : 'warning')
const statusLabel = computed(() => currentConfig.api_key_configured && currentConfig.model_name ? '已启用' : '未配置')

const sourceLabel = computed(() => {
  if (currentConfig.source === 'database') return '页面保存配置'
  if (currentConfig.source === 'environment') return '环境变量回退'
  return '尚未配置'
})

function applyConfig(data: any) {
  providerOptions.value = data.provider_options || []
  currentConfig.provider = data.provider || ''
  currentConfig.model_name = data.model_name || ''
  currentConfig.base_url = data.base_url || ''
  currentConfig.api_key_masked = data.api_key_masked || ''
  currentConfig.source = data.source || 'none'
  currentConfig.api_key_configured = !!data.api_key_configured

  form.provider = data.provider || 'deepseek'
  form.model_name = data.model_name || currentProvider.value?.models?.[0] || 'deepseek-chat'
  form.base_url = data.base_url || ''
  form.api_key = ''
}

function onProviderChange(provider: string) {
  const option = providerOptions.value.find(item => item.value === provider)
  if (!option) return
  if (option.models.length && !option.models.includes(form.model_name)) {
    form.model_name = option.models[0]
  }
  form.base_url = option.requires_base_url ? form.base_url : (option.default_base_url || '')
}

async function loadConfig() {
  loading.value = true
  try {
    const res = await getAiSettings()
    applyConfig(res.data)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || 'AI 配置加载失败')
  } finally {
    loading.value = false
  }
}

function buildPayload() {
  return {
    provider: form.provider,
    model_name: form.model_name.trim(),
    api_key: form.api_key.trim(),
    base_url: form.base_url.trim(),
  }
}

async function handleTest() {
  testing.value = true
  try {
    const useCurrentConfig =
      !form.api_key.trim() &&
      currentConfig.api_key_configured &&
      form.provider === currentConfig.provider &&
      form.model_name.trim() === currentConfig.model_name &&
      form.base_url.trim() === currentConfig.base_url
    const res = useCurrentConfig
      ? await testCurrentAiSettings()
      : await testAiSettings(buildPayload())
    ElMessage.success(`测试成功，模型返回：${res.data.reply_preview || 'OK'}`)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '模型测试失败')
  } finally {
    testing.value = false
  }
}

async function handleSave() {
  saving.value = true
  try {
    const res = await updateAiSettings(buildPayload())
    applyConfig(res.data)
    ElMessage.success('AI 配置已保存并启用')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || 'AI 配置保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(loadConfig)
</script>

<style scoped>
.page-header { margin-bottom: 4px; }
.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.panel-title {
  font-size: 16px;
  font-weight: 600;
  color: #0C2340;
}
.action-row {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}
.meta-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  color: #606266;
  line-height: 1.7;
}
.hint-text {
  margin-top: 6px;
  font-size: 12px;
  color: #909399;
}
.hint-block {
  display: flex;
  flex-direction: column;
  gap: 8px;
  color: #606266;
  line-height: 1.7;
}
.hint-title {
  font-weight: 600;
  color: #303133;
}
</style>
