import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'
import AutoImport from 'unplugin-auto-import/vite'
import Components from 'unplugin-vue-components/vite'
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers'

export default defineConfig({
  plugins: [
    vue(),
    AutoImport({
      resolvers: [ElementPlusResolver()],
    }),
    Components({
      resolvers: [ElementPlusResolver()],
    }),
  ],
  css: {
    preprocessorOptions: {
      scss: {
        api: 'modern-compiler',
      },
    },
  },
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src')
    }
  },
  server: {
    host: '0.0.0.0',
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true
      },
      '/uploads': {
        target: 'http://localhost:8000',
        changeOrigin: true
      }
    }
  },
  build: {
    chunkSizeWarningLimit: 600,
    rollupOptions: {
      output: {
        manualChunks: {
          'vendor-vue': ['vue', 'vue-router', 'pinia'],
          'vendor-element': ['element-plus', '@element-plus/icons-vue'],
          'vendor-three': ['three'],
          'vendor-echarts': ['echarts', 'vue-echarts'],
          'vendor-logicflow': ['@logicflow/core', '@logicflow/extension', '@logicflow/vue-node-registry'],
          'vendor-codemirror': ['vue-codemirror', '@codemirror/autocomplete', '@codemirror/lang-java', '@codemirror/lang-javascript', '@codemirror/lang-python', '@codemirror/theme-one-dark', '@codemirror/view'],
          'vendor-konva': ['konva', 'vue-konva'],
        }
      }
    }
  }
})
