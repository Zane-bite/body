<template>
  <div>
    <el-page-header content="模块四：人物画像与报告生成" :icon="null" class="page-header" />

    <el-card shadow="never" style="margin-top:16px;">
      <div class="hero">
        <div>
          <div class="hero-title">AI画像提炼、关系网络展示、模板化报告生成与审核导出</div>
          <div class="hero-sub">从人物标签到关系图、从报告模板到逐段审核，统一在模块四工作台内完成。</div>
        </div>
      </div>
    </el-card>

    <el-card shadow="never" style="margin-top:16px;">
      <el-form :inline="true" :model="filters">
        <el-form-item label="关键词">
          <el-input v-model="filters.search" clearable placeholder="姓名/党派/职务" style="width:240px" />
        </el-form-item>
        <el-form-item label="党派">
          <el-input v-model="filters.party" clearable placeholder="如：共和党" style="width:180px" />
        </el-form-item>
        <el-form-item label="职务">
          <el-input v-model="filters.position_type" clearable placeholder="如：州长" style="width:180px" />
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
        <el-table-column prop="tags" label="画像标签" min-width="220" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.tags || '—' }}
          </template>
        </el-table-column>
        <el-table-column prop="status" label="人物状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'confirmed' ? 'success' : 'info'" size="small">
              {{ row.status === 'confirmed' ? '已确认' : '草稿' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button type="primary" link @click="router.push(`/report/${row.id}`)">
              进入模块四工作台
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
  color: #1a2744;
}
.hero-sub {
  margin-top: 8px;
  color: #606266;
  line-height: 1.7;
}
</style>
