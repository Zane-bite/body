<template>
  <div>
    <el-page-header @back="router.back()" content="多人横向对比" class="page-header" />

    <el-card shadow="never" style="margin-top:16px;" v-loading="loading">
      <el-empty v-if="!persons.length" description="请从「检索筛选」页面选择多条记录后进入对比">
        <el-button type="primary" @click="router.push('/search')">
          <el-icon><Search /></el-icon> 前往检索页面
        </el-button>
      </el-empty>

      <div v-else>
        <div class="compare-toolbar">
          <div class="compare-meta">
            <span style="color:#666; font-size:14px;">对比 {{ persons.length }} 位人物</span>
            <el-tag v-for="p in persons" :key="p.id" closable @close="removePerson(p.id)">{{ p.name }}</el-tag>
          </div>
          <div class="compare-controls">
            <el-select v-model="selectedFieldKeys" multiple collapse-tags collapse-tags-tooltip placeholder="选择对比字段" style="width:340px">
              <el-option v-for="item in compareFields" :key="item.key" :label="item.label" :value="item.key" />
            </el-select>
            <el-button @click="resetCompareFields">恢复默认字段</el-button>
          </div>
        </div>

        <el-table :data="compareRows" border stripe style="width:100%">
          <el-table-column prop="field" label="字段" width="140" fixed>
            <template #default="{ row }">
              <strong>{{ row.field }}</strong>
            </template>
          </el-table-column>
          <el-table-column
            v-for="p in persons"
            :key="p.id"
            :label="p.name"
            min-width="180"
          >
            <template #default="{ row }">
              <div :style="{ background: highlightDiff(row, p.id) ? '#fff3cd' : '' }" style="padding:4px; border-radius:4px;">
                {{ row.values[p.id] || '—' }}
              </div>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { comparePersons } from '@/api'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const persons = ref<any[]>([])
const defaultFieldKeys = ['name', 'gender', 'age', 'nationality', 'party', 'current_position', 'first_elected_year', 'reelection_count', 'incumbent_status', 'education_degree', 'education_institution', 'completeness_rate']
const selectedFieldKeys = ref<string[]>([...defaultFieldKeys])

const compareFields = [
  { key: 'name', label: '姓名' },
  { key: 'name_en', label: '英文名' },
  { key: 'gender', label: '性别' },
  { key: 'age', label: '年龄' },
  { key: 'birth_date', label: '出生日期' },
  { key: 'birth_place', label: '出生地' },
  { key: 'nationality', label: '国籍' },
  { key: 'ethnicity', label: '族裔' },
  { key: 'current_position', label: '当前职务' },
  { key: 'party', label: '党派' },
  { key: 'constituency', label: '选区/州' },
  { key: 'chamber', label: '所属院/机构' },
  { key: 'committee_seats', label: '委员会席位' },
  { key: 'first_elected_year', label: '首次当选年份' },
  { key: 'reelection_count', label: '连任次数' },
  { key: 'incumbent_status', label: '任职状态' },
  { key: 'education_degree', label: '最高学历' },
  { key: 'education_institution', label: '毕业院校' },
  { key: 'education', label: '教育背景' },
  { key: 'organizations', label: '任职机构' },
  { key: 'spouse', label: '配偶' },
  { key: 'allies', label: '盟友' },
  { key: 'opponents', label: '对手' },
  { key: 'completeness_rate', label: '完整率' },
  { key: 'status', label: '入库状态' },
]

const compareRows = computed(() =>
  compareFields
    .filter(f => selectedFieldKeys.value.includes(f.key))
    .map(f => ({
      field: f.label,
      key: f.key,
      values: Object.fromEntries(persons.value.map(p => [p.id, displayValue(f.key, p[f.key])]))
    }))
)

function highlightDiff(row: any, pid: number): boolean {
  const vals = Object.values(row.values).filter(Boolean)
  if (vals.length < 2) return false
  const unique = new Set(vals)
  return unique.size > 1 && !!row.values[pid]
}

function removePerson(id: number) {
  persons.value = persons.value.filter(p => p.id !== id)
}

function displayValue(key: string, value: any) {
  if (key === 'incumbent_status') {
    if (value === 'incumbent') return '现任'
    if (value === 'former') return '前任'
  }
  if (key === 'status') {
    return value === 'confirmed' ? '已确认' : '草稿'
  }
  if (key === 'completeness_rate' && value !== undefined && value !== null) {
    return `${value}%`
  }
  return value || '—'
}

function resetCompareFields() {
  selectedFieldKeys.value = [...defaultFieldKeys]
}

onMounted(async () => {
  const ids = route.query.ids as string
  if (!ids) return
  loading.value = true
  try {
    const idList = ids.split(',').filter(Boolean)
    if (idList.length < 2 || idList.length > 10) {
      ElMessage.warning('请在 2 到 10 人之间进行对比')
      router.push('/search')
      return
    }
    const res = await comparePersons(idList.join(','))
    persons.value = res.data
  } catch { ElMessage.error('加载失败') }
  finally { loading.value = false }
})
</script>

<style scoped>
.page-header { margin-bottom: 4px; }
.compare-toolbar {
  margin-bottom: 16px;
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  flex-wrap: wrap;
}
.compare-meta {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
}
.compare-controls {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
}
</style>
