<template>
  <div class="auth-page">
    <el-card class="auth-card" shadow="hover">
      <div class="auth-header">
        <div class="auth-title">账号登录</div>
        <div class="auth-subtitle">支持基础账号密码注册与登录</div>
      </div>

      <el-tabs v-model="activeTab" stretch>
        <el-tab-pane label="登录" name="login" />
        <el-tab-pane label="注册" name="register" />
      </el-tabs>

      <el-form label-position="top" @submit.prevent>
        <el-form-item label="用户名">
          <el-input v-model="form.username" placeholder="请输入用户名" clearable />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="form.password" type="password" show-password placeholder="请输入密码" />
        </el-form-item>
        <el-form-item v-if="activeTab === 'register'" label="确认密码">
          <el-input v-model="form.confirmPassword" type="password" show-password placeholder="请再次输入密码" />
        </el-form-item>

        <el-button type="primary" :loading="submitting" style="width: 100%" @click="handleSubmit">
          {{ activeTab === 'login' ? '登录并进入首页' : '注册并进入首页' }}
        </el-button>
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { loginUser, registerUser } from '@/api'
import { setAuth } from '@/auth'

const router = useRouter()
const activeTab = ref<'login' | 'register'>('login')
const submitting = ref(false)
const form = reactive({
  username: '',
  password: '',
  confirmPassword: '',
})

function validateForm() {
  if (form.username.trim().length < 3) {
    ElMessage.warning('用户名至少需要 3 个字符')
    return false
  }
  if (form.password.trim().length < 6) {
    ElMessage.warning('密码至少需要 6 个字符')
    return false
  }
  if (activeTab.value === 'register' && form.password !== form.confirmPassword) {
    ElMessage.warning('两次输入的密码不一致')
    return false
  }
  return true
}

async function handleSubmit() {
  if (!validateForm()) return
  submitting.value = true
  try {
    const payload = {
      username: form.username.trim(),
      password: form.password.trim(),
    }
    const res = activeTab.value === 'login'
      ? await loginUser(payload)
      : await registerUser(payload)
    setAuth(res.data.token, res.data.user)
    ElMessage.success(activeTab.value === 'login' ? '登录成功' : '注册成功')
    router.push('/library')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || (activeTab.value === 'login' ? '登录失败' : '注册失败'))
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.auth-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #F1EEE6;
  padding: 24px;
}
.auth-card {
  width: 100%;
  max-width: 420px;
  border-radius: 16px;
}
.auth-header {
  margin-bottom: 16px;
  text-align: center;
}
.auth-title {
  font-size: 24px;
  font-weight: 700;
  color: #0C2340;
}
.auth-subtitle {
  margin-top: 8px;
  font-size: 13px;
  color: #7a8499;
}
</style>
