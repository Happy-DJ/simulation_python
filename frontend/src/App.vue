<template>
  <el-config-provider :locale="zhCn">
    <div class="app-container">
      <el-container>
        <el-header class="app-header">
          <div class="logo">
            <img src="@/assets/images/logo/logo.png" alt="logo" class="logo-img" />
            <span>数字孪生二代平台</span>
          </div>
          <el-menu :default-active="activeMenu" mode="horizontal" :ellipsis="false" router class="main-menu">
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
            <el-menu-item index="/model-management">
              <el-icon><Box /></el-icon>
              <span>模型管理</span>
            </el-menu-item>
          </el-menu>
          <div class="header-actions">
            <el-switch v-model="isDark" inline-prompt :active-icon="Moon" :inactive-icon="Sunny" @change="toggleTheme" class="theme-switch" />
          </div>
        </el-header>
        <el-main class="app-main">
          <router-view />
        </el-main>
      </el-container>
    </div>
  </el-config-provider>
  <!-- <AgentUIAnnotation ref="annotationRef" theme="auto" output-level="standard" @annotation-create="handleCreate" @copy="handleCopy" />
  <button @click="activate">Start Annotating</button>
  <button @click="copyOutput()">Copy Output</button> -->
</template>

<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import zhCn from 'element-plus/dist/locale/zh-cn.mjs'
import { Picture, Connection, VideoPlay, Moon, Sunny, Grid, Box } from '@element-plus/icons-vue'

// import { AgentUIAnnotation, useAgentUIAnnotation } from 'agent-ui-annotation/vue'
// import type { Annotation } from 'agent-ui-annotation/vue'
// import { initI18n } from 'agent-ui-annotation'

// const { ref: annotationRef, activate, copyOutput } = useAgentUIAnnotation()

// initI18n({ locale: 'zh-CN' })

const route = useRoute()
const activeMenu = computed(() => route.path)
const isDark = ref(true)
const THEME_KEY = 'theme'

// const handleCreate = (annotation: Annotation) => {
//   console.log('Created:', annotation)
// }

// const handleCopy = (markdown: string) => {
//   console.log('Copied:', markdown)
// }

const applyTheme = (val: boolean) => {
  const html = document.documentElement
  if (val) {
    html.classList.add('dark-theme')
    html.classList.add('dark')
  } else {
    html.classList.remove('dark-theme')
    html.classList.remove('dark')
  }
}

const toggleTheme = (val: boolean) => {
  isDark.value = val
  applyTheme(val)
  localStorage.setItem(THEME_KEY, val ? 'dark' : 'light')
}

onMounted(() => {
  const saved = localStorage.getItem(THEME_KEY)
  if (saved) {
    isDark.value = saved === 'dark'
  }
  applyTheme(isDark.value)
})
</script>

<style lang="scss">
/* ============================================
   CORE LAYOUT STYLES (Non-scoped for CSS variable access)
   ============================================ */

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
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  position: relative;
}

.app-main {
  padding: 0;
  height: calc(100vh - var(--header-height));
  overflow: hidden;
  position: relative;
}

/* Dark theme specific header enhancements */
:global(.dark-theme) .app-header {
  background: linear-gradient(180deg, rgba(8, 15, 28, 0.98) 0%, rgba(5, 10, 21, 0.95) 100%);
  border-bottom: 1px solid rgba(23, 112, 229, 0.15);
  box-shadow:
    0 4px 30px rgba(0, 0, 0, 0.5),
    0 1px 0 rgba(23, 112, 229, 0.1);

  &::before {
    content: '';
    position: absolute;
    bottom: 0;
    left: 0;
    right: 0;
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(23, 112, 229, 0.3), transparent);
  }

  &::after {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(23, 112, 229, 0.15), transparent);
  }
}

/* Scanline animation overlay for dark theme */
:global(.dark-theme) .app-container::before {
  content: '';
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: repeating-linear-gradient(to bottom, transparent 0px, transparent 2px, rgba(23, 112, 229, 0.008) 2px, rgba(23, 112, 229, 0.008) 4px);
  pointer-events: none;
  z-index: 9999;
  animation: scanline-move 8s linear infinite;
}

@keyframes scanline-move {
  0% {
    background-position: 0 0;
  }
  100% {
    background-position: 0 100px;
  }
}

/* Pulse glow animation for logo icon */
@keyframes pulse-glow {
  0%,
  100% {
    filter: drop-shadow(0 0 8px var(--primary-color));
  }
  50% {
    filter: drop-shadow(0 0 15px var(--primary-color)) drop-shadow(0 0 25px rgba(23, 112, 229, 0.5));
  }
}
</style>

<style lang="scss" scoped>
/* ============================================
   COMPONENT-SPECIFIC STYLES (Scoped)
   ============================================ */

.app-header {
  .logo {
    display: flex;
    align-items: center;
    font-size: 18px;
    font-weight: 700;
    color: var(--primary-color);
    margin-right: 48px;
    text-shadow: var(--cyber-glow-text);
    letter-spacing: 2px;
    font-family: 'Orbitron', 'Space Grotesk', sans-serif;
    cursor: pointer;
    transition: all 0.3s ease;
    position: relative;

    &:hover {
      text-shadow:
        0 0 15px rgba(23, 112, 229, 1),
        0 0 30px rgba(23, 112, 229, 0.6);
    }

    .logo-img {
      height: 32px;
      width: auto;
      margin-right: 12px;
    }
  }

  .main-menu {
    border-bottom: none;
    flex: 1;
    background: transparent;

    :deep(.el-menu-item) {
      color: var(--text-color-secondary);
      font-weight: 500;
      font-size: 14px;
      letter-spacing: 0.5px;
      transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
      position: relative;
      padding: 0 20px;
      height: var(--header-height);
      line-height: var(--header-height);

      &::before {
        content: '';
        position: absolute;
        bottom: 0;
        left: 50%;
        width: 0;
        height: 2px;
        background: var(--primary-color);
        transition: all 0.3s ease;
        transform: translateX(-50%);
        box-shadow: 0 0 10px var(--primary-color);
      }

      &:hover {
        color: var(--primary-color);
        background: transparent;
        text-shadow: 0 0 10px rgba(23, 112, 229, 0.5);

        &::before {
          width: 60%;
        }
      }

      &.is-active {
        color: var(--primary-color);
        background: transparent;
        text-shadow: 0 0 12px rgba(23, 112, 229, 0.6);

        &::before {
          width: 100%;
          height: 2px;
        }
      }

      .el-icon {
        margin-right: 6px;
        font-size: 16px;
      }
    }
  }

  .header-actions {
    display: flex;
    align-items: center;
    gap: 12px;

    .theme-switch {
      margin-left: 16px;
    }

    :deep(.el-switch) {
      --el-switch-on-color: var(--primary-color);
      --el-switch-off-color: rgba(100, 116, 139, 0.5);

      .el-switch__core {
        border: 1px solid rgba(23, 112, 229, 0.3);
        background: rgba(10, 20, 40, 0.6);

        .el-switch__action {
          background: var(--text-color);
        }
      }

      &.is-checked .el-switch__core {
        border-color: var(--primary-color);
        box-shadow: 0 0 10px rgba(23, 112, 229, 0.3);
      }
    }
  }
}
</style>
