<template>
  <div>
    <el-page-header content="模块三：政策主张与观点分析" :icon="null" class="page-header" />

    <el-card shadow="never" style="margin-top:16px;">
      <div class="hero">
        <div>
          <div class="hero-title">人工上传素材，AI 生成结构化草稿，人工核查后发布</div>
          <div class="hero-sub">覆盖议题分类、立场摘要、关键引用候选、来源核查、人工审定与操作留痕全流程</div>
        </div>
      </div>
    </el-card>

    <el-card shadow="never" style="margin-top:16px;">
      <el-form :inline="true" :model="filters">
        <el-form-item label="关键词">
          <el-input v-model="filters.search" clearable placeholder="姓名/党派/职务" style="width:240px" />
        </el-form-item>
        <el-form-item label="党派">
          <el-input v-model="filters.party" clearable placeholder="如：民主党" style="width:180px" />
        </el-form-item>
        <el-form-item label="职务">
          <el-input v-model="filters.position_type" clearable placeholder="如：参议员" style="width:180px" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadPersons">查询人物</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table :data="persons" v-loading="loading" stripe style="margin-top:12px;">
        <el-table-column prop="name" label="姓名" min-width="140" />
        <el-table-column prop="current_position" label="当前职务" min-width="180" show-overflow-tooltip />
        <el-table-column prop="party" label="党派" min-width="120" />
        <el-table-column prop="nationality" label="国籍" width="100" />
        <el-table-column prop="status" label="人物状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'confirmed' ? 'success' : 'info'" size="small">
              {{ row.status === 'confirmed' ? '已确认' : '草稿' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button type="primary" link @click="router.push(`/opinions/${row.id}`)">
              进入分析工作台
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { listPersons } from '@/api'

const router = useRouter()
const loading = ref(false)
const persons = ref<any[]>([])
const filters = reactive({
  search: '',
  party: '',
  position_type: '',
})

async function loadPersons() {
  loading.value = true
  try {
    const res = await listPersons({ ...filters, page: 1, page_size: 100, sort_by: 'created_at', sort_order: 'desc' })
    persons.value = res.data.items
  } catch {
    ElMessage.error('人物列表加载失败')
  } finally {
    loading.value = false
  }
}

function resetFilters() {
  Object.assign(filters, { search: '', party: '', position_type: '' })
  loadPersons()
}

onMounted(loadPersons)
</script>

<style scoped>
.page-header { margin-bottom: 4px; }
.hero {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}
.hero-title {
  font-size: 18px;
  font-weight: 600;
  color: #0C2340;
}
.hero-sub {
  margin-top: 8px;
  color: #606266;
  line-height: 1.7;
}
</style>
