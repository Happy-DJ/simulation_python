<template>
  <el-config-provider :locale="zhCn">
    <div class="app-container">
      <el-container>
        <el-header class="app-header">
          <div class="logo">
            <el-icon><Monitor /></el-icon>
            <span>仿真推演平台</span>
          </div>
          <el-menu
            :default-active="activeMenu"
            mode="horizontal"
            :ellipsis="false"
            router
            class="main-menu"
          >
            <el-menu-item index="/image-source">
              <el-icon><Picture /></el-icon>
              <span>图源管理</span>
            </el-menu-item>
            <el-menu-item index="/scenario">
              <el-icon><Connection /></el-icon>
              <span>场景编辑</span>
            </el-menu-item>
            <el-menu-item index="/simulation">
              <el-icon><VideoPlay /></el-icon>
              <span>推演运行</span>
            </el-menu-item>
            <el-menu-item index="/component-management">
              <el-icon><Grid /></el-icon>
              <span>组件管理</span>
            </el-menu-item>
          </el-menu>
          <div class="header-actions">
            <el-switch
              v-model="isDark"
              inline-prompt
              :active-icon="Moon"
              :inactive-icon="Sunny"
              @change="toggleTheme"
              style="margin-left: 16px"
            />
          </div>
        </el-header>
        <el-main class="app-main">
          <router-view />
        </el-main>
      </el-container>
    </div>
  </el-config-provider>
</template>

<script setup lang="ts">
import { computed, ref, onMounted } from "vue"
import { useRoute } from "vue-router"
import zhCn from "element-plus/dist/locale/zh-cn.mjs"
import { Monitor, Picture, Connection, VideoPlay, Moon, Sunny, Grid } from "@element-plus/icons-vue"

const route = useRoute()
const activeMenu = computed(() => route.path)
const isDark = ref(true)
const THEME_KEY = "theme"

const applyTheme = (val: boolean) => {
  const html = document.documentElement
  if (val) {
    html.classList.add("dark-theme")
    html.classList.add("dark")
  } else {
    html.classList.remove("dark-theme")
    html.classList.remove("dark")
  }
}

const toggleTheme = (val: boolean) => {
  isDark.value = val
  applyTheme(val)
  localStorage.setItem(THEME_KEY, val ? "dark" : "light")
}

onMounted(() => {
  const saved = localStorage.getItem(THEME_KEY)
  if (saved) {
    isDark.value = saved === "dark"
  }
  applyTheme(isDark.value)
})
</script>

<style lang="scss" scoped>
.app-container {
  height: 100vh;
  width: 100vw;
  background: transparent;
  color: var(--text-color);
  display: flex;
  flex-direction: column;
}

.app-header {
  display: flex;
  align-items: center;
  background: var(--header-bg);
  border-bottom: 1px solid var(--border-color);
  padding: 0 24px;
  height: var(--header-height);
  transition: all 0.3s ease;
  box-shadow: 0 4px 20px var(--shadow-color);
  z-index: 100;
  backdrop-filter: blur(10px);
  
  .logo {
    display: flex;
    align-items: center;
    font-size: 20px;
    font-weight: 800;
    color: var(--primary-color);
    margin-right: 48px;
    text-shadow: var(--cyber-glow-text);
    letter-spacing: 1.5px;
    
    .el-icon {
      font-size: 24px;
      margin-right: 12px;
      filter: drop-shadow(0 0 5px var(--primary-color));
    }
  }
  
  .main-menu {
    border-bottom: none;
    flex: 1;
    background: transparent;
    
    :deep(.el-menu-item) {
      color: var(--text-color);
      font-weight: 500;
      transition: all 0.3s;
      
      &:hover, &.is-active {
        color: var(--primary-color);
        background: transparent;
        text-shadow: 0 0 8px rgba(0, 255, 255, 0.4);
      }
      &.is-active {
        border-bottom: 2px solid var(--primary-color);
      }
    }
  }

  .header-actions {
    display: flex;
    align-items: center;
  }
}

.app-main {
  padding: 0;
  height: calc(100vh - var(--header-height));
  overflow: hidden;
  position: relative;
}
</style>