<template>
  <el-container style="height: 100vh;">
    <el-aside :width="isCollapsed ? '64px' : '220px'" class="sidebar">
      <div class="logo">
        <el-icon size="22"><DataAnalysis /></el-icon>
        <span v-show="!isCollapsed">人物资料库</span>
      </div>
      <el-menu
        :default-active="activeMenu"
        :collapse="isCollapsed"
        router
        background-color="#1a2744"
        text-color="#c0cce0"
        active-text-color="#ffffff"
      >
        <el-menu-item index="/extract">
          <el-icon><EditPen /></el-icon>
          <span>模块一·录入与提取</span>
        </el-menu-item>
        <el-menu-item index="/search">
          <el-icon><Search /></el-icon>
          <span>模块二·检索筛选</span>
        </el-menu-item>
        <el-menu-item index="/opinions-center">
          <el-icon><ChatDotRound /></el-icon>
          <span>政策主张与观点分析</span>
        </el-menu-item>
        <el-menu-item index="/report-center">
          <el-icon><Document /></el-icon>
          <span>人物画像与报告生成</span>
        </el-menu-item>
        <el-menu-item index="/compare">
          <el-icon><ScaleToOriginal /></el-icon>
          <span>多人对比</span>
        </el-menu-item>
      </el-menu>
      <div class="sidebar-footer">
        <el-button link class="collapse-trigger" @click="isCollapsed = !isCollapsed">
          <el-icon><Fold v-if="!isCollapsed" /><Expand v-else /></el-icon>
          <span v-show="!isCollapsed">{{ isCollapsed ? '' : '收起侧栏' }}</span>
        </el-button>
        <div v-show="!isCollapsed" class="footer-tip">
          <el-icon><InfoFilled /></el-icon>
          AI生成草稿，人工最终确认
        </div>
      </div>
    </el-aside>

    <el-container>
      <el-header class="header">
        <div class="header-title">大模型辅助人物资料库系统</div>
        <div class="header-sub">AI Draft · Human Review</div>
      </el-header>
      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const activeMenu = computed(() => '/' + route.path.split('/')[1])
const isCollapsed = ref(false)
</script>

<style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: 'PingFang SC', 'Microsoft YaHei', sans-serif; background: #f4f6fb; }

.sidebar {
  background: #1a2744;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  transition: width 0.2s ease;
}
.logo {
  padding: 20px 16px;
  color: #fff;
  font-size: 16px;
  font-weight: bold;
  display: flex;
  align-items: center;
  gap: 8px;
  border-bottom: 1px solid #2d3e60;
}
.el-menu { border-right: none; flex: 1; }
.el-menu-item { height: 52px; line-height: 52px; }
.el-menu-item.is-active { background: #2d5aa0 !important; border-left: 3px solid #409EFF; }
.sidebar-footer {
  padding: 12px 16px;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
  border-top: 1px solid #2d3e60;
}
.collapse-trigger {
  color: #c0cce0;
  padding: 0;
}
.footer-tip {
  font-size: 11px;
  color: #667799;
  display: flex;
  align-items: center;
  gap: 4px;
}

.header {
  background: #fff;
  box-shadow: 0 1px 4px rgba(0,0,0,0.08);
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 0 24px;
  height: 56px;
}
.header-title { font-size: 18px; font-weight: 600; color: #1a2744; }
.header-sub { font-size: 12px; color: #999; margin-top: 1px; }
.main-content { padding: 20px; overflow-y: auto; }
</style>
