<template>
  <router-view v-if="hideShell" :key="route.fullPath" />
  <el-container v-else direction="vertical" style="height: 100vh;">
    <el-header class="header">
      <div class="header-brand">
        <span class="header-title">人物研究资料库</span>
        <span class="header-sub">INSTITUTE OF IR STUDIES</span>
      </div>
      <div class="header-right">
        <span class="welcome-text">当前用户：{{ authState.user?.username || '未登录' }}</span>
        <el-button size="small" class="logout-btn" @click="logout">退出登录</el-button>
      </div>
    </el-header>

    <el-container class="body-container">
      <el-aside :width="isCollapsed ? '64px' : '200px'" class="sidebar">
        <div v-show="!isCollapsed" class="sidebar-label">研究工作台</div>
        <el-menu
          :default-active="activeMenu"
          :collapse="isCollapsed"
          router
          class="sidebar-menu"
        >
          <el-menu-item index="/library">
            <el-icon><User /></el-icon>
            <span>人物库</span>
          </el-menu-item>
          <el-menu-item index="/extract">
            <el-icon><EditPen /></el-icon>
            <span>录入与提取</span>
          </el-menu-item>
          <el-menu-item index="/search">
            <el-icon><Search /></el-icon>
            <span>人物库检索</span>
          </el-menu-item>
          <el-menu-item index="/network">
            <el-icon><Share /></el-icon>
            <span>关系网络</span>
          </el-menu-item>
          <el-menu-item index="/opinions-center">
            <el-icon><ChatDotRound /></el-icon>
            <span>观点分析</span>
          </el-menu-item>
          <el-menu-item index="/report-center">
            <el-icon><Document /></el-icon>
            <span>研究报告</span>
          </el-menu-item>
          <el-menu-item index="/compare">
            <el-icon><ScaleToOriginal /></el-icon>
            <span>多人对比</span>
          </el-menu-item>
          <el-menu-item index="/ai-settings">
            <el-icon><Setting /></el-icon>
            <span>AI 接口设置</span>
          </el-menu-item>
        </el-menu>
        <div class="sidebar-footer">
          <el-button link class="collapse-trigger" @click="isCollapsed = !isCollapsed">
            <el-icon><Fold v-if="!isCollapsed" /><Expand v-else /></el-icon>
            <span v-show="!isCollapsed">收起侧栏</span>
          </el-button>
          <div v-show="!isCollapsed" class="footer-tip">
            <el-icon><InfoFilled /></el-icon>
            AI生成草稿，人工最终确认
          </div>
        </div>
      </el-aside>

      <el-main class="main-content">
        <router-view :key="route.fullPath" />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { authState, clearAuth } from '@/auth'

const route = useRoute()
const router = useRouter()
const activeMenu = computed(() => '/' + route.path.split('/')[1])
const isCollapsed = ref(false)
const hideShell = computed(() => !!route.meta.hideShell)

function logout() {
  clearAuth()
  router.push('/login')
}
</script>

<style>
* { box-sizing: border-box; margin: 0; padding: 0; }

.header {
  background: var(--tt-navy);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 0 24px;
  height: 56px;
  flex-shrink: 0;
}
.header-brand { display: flex; align-items: baseline; gap: 12px; }
.header-title {
  font-family: var(--tt-font-serif);
  font-size: 18px;
  color: #F5F3EC;
  letter-spacing: 2px;
}
.header-sub {
  font-size: 11px;
  color: #8FA6C4;
  letter-spacing: 2px;
}
.header-right { display: flex; align-items: center; gap: 12px; }
.welcome-text { font-size: 13px; color: #B8C7DC; }
.logout-btn {
  background: transparent;
  border-color: #3D5A80;
  color: #B8C7DC;
}
.logout-btn:hover {
  background: #1D4E89;
  border-color: #1D4E89;
  color: #F5F3EC;
}

.body-container { min-height: 0; }

.sidebar {
  background: var(--tt-warm-gray);
  border-right: 0.5px solid var(--tt-border-dark);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  transition: width 0.2s ease;
}
.sidebar-label {
  font-size: 11px;
  color: var(--tt-ink-muted);
  letter-spacing: 1px;
  padding: 16px 16px 8px;
}
.sidebar-menu {
  border-right: none;
  flex: 1;
  background: transparent;
  --el-menu-bg-color: transparent;
  --el-menu-text-color: var(--tt-ink-soft);
  --el-menu-active-color: var(--tt-navy);
  --el-menu-hover-bg-color: #E9E5D9;
}
.sidebar-menu .el-menu-item { height: 44px; line-height: 44px; border-left: 3px solid transparent; }
.sidebar-menu .el-menu-item.is-active {
  background: var(--tt-navy-tint);
  border-left: 3px solid var(--tt-navy);
  color: var(--tt-navy);
  font-weight: 500;
}
.sidebar-footer {
  padding: 12px 16px;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
  border-top: 0.5px solid var(--tt-border-dark);
}
.collapse-trigger { color: var(--tt-ink-soft); padding: 0; }
.footer-tip {
  font-size: 11px;
  color: var(--tt-ink-muted);
  display: flex;
  align-items: center;
  gap: 4px;
}

.main-content {
  padding: 20px 24px;
  overflow-y: auto;
  background: var(--tt-paper);
}

@media (max-width: 700px) {
  .header {
    height: 52px;
    padding: 0 14px;
  }
  .header-title {
    font-size: 16px;
    letter-spacing: 1px;
  }
  .header-sub,
  .welcome-text {
    display: none;
  }
  .sidebar {
    display: none;
  }
  .main-content {
    padding: 14px;
  }
}
</style>
