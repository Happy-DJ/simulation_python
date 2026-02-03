<template>
  <div class="offline-simulation-list">
    <el-input
      v-model="searchQuery"
      placeholder="搜索离线仿真..."
      prefix-icon="Search"
      class="search-input"
      clearable
      @input="handleSearch"
    />

    <div v-infinite-scroll="loadMore" class="list-container" :infinite-scroll-disabled="!hasMore || loading">
      <!-- Skeleton loading -->
      <template v-if="loading && items.length === 0">
        <div v-for="i in 5" :key="i" class="list-item skeleton-item">
          <el-skeleton animated :throttle="200">
            <template #template>
              <div class="item-info">
                <el-skeleton-item variant="text" class="skeleton-name" />
                <div class="skeleton-meta">
                  <el-skeleton-item variant="text" class="skeleton-meta-item" />
                  <el-skeleton-item variant="text" class="skeleton-meta-item" />
                  <el-skeleton-item variant="text" class="skeleton-meta-item" />
                </div>
              </div>
              <el-skeleton-item variant="circle" class="skeleton-btn" />
            </template>
          </el-skeleton>
        </div>
      </template>

      <!-- Empty state -->
      <div v-else-if="!loading && items.length === 0" class="empty-state">
        <el-empty description="暂无离线仿真数据" />
      </div>

      <!-- List items -->
      <template v-else>
        <div
          v-for="item in items"
          :key="item.id"
          class="list-item"
          @click="handleSelect(item)"
        >
          <div class="item-info">
            <div class="item-name">{{ item.name }}</div>
            <div class="item-meta">
              <span class="meta-tag">
                <el-icon><Film /></el-icon>
                {{ item.frameCount }} 帧
              </span>
              <span class="meta-tag">
                <el-icon><Clock /></el-icon>
                {{ formatDuration(item.duration) }}
              </span>
              <span class="meta-tag">
                <el-icon><Calendar /></el-icon>
                {{ formatDate(item.createdAt) }}
              </span>
            </div>
          </div>
          <el-popconfirm
            title="确认删除该离线仿真?"
            confirm-button-text="确认"
            cancel-button-text="取消"
            @confirm="handleDelete(item.id)"
          >
            <template #reference>
              <el-button
                type="danger"
                size="small"
                :icon="Delete"
                circle
                @click.stop
              />
            </template>
          </el-popconfirm>
        </div>
      </template>

      <!-- Loading more -->
      <div v-if="loading && items.length > 0" class="loading-more">
        <el-icon class="is-loading"><Loading /></el-icon>
        加载中...
      </div>

      <!-- No more -->
      <div v-if="!hasMore && items.length > 0" class="no-more">
        没有更多了
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useOfflineSimulationStore } from '@/stores/offlineSimulation'
import { ElMessage } from 'element-plus'
import { Delete, Film, Clock, Calendar, Loading } from '@element-plus/icons-vue'
import type { OfflineSimulationItem } from '@/types'

const emit = defineEmits<{
  select: [item: OfflineSimulationItem]
}>()

const store = useOfflineSimulationStore()
const searchQuery = ref('')
let searchTimer: ReturnType<typeof setTimeout> | null = null

const items = computed(() => store.items)
const loading = computed(() => store.loading)
const hasMore = computed(() => store.hasMore)

onMounted(() => {
  store.resetList()
  store.fetchList()
})

function handleSearch() {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    store.resetList()
    store.fetchList(searchQuery.value)
  }, 300)
}

function loadMore() {
  if (!loading.value && hasMore.value) {
    const nextPage = store.page + 1
    store.fetchList(searchQuery.value, nextPage)
  }
}

function handleSelect(item: OfflineSimulationItem) {
  emit('select', item)
}

async function handleDelete(id: string) {
  try {
    await store.deleteSimulation(id)
  } catch {
    ElMessage.error('删除失败')
  }
}

function formatDuration(seconds: number): string {
  if (seconds < 60) return `${seconds}s`
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  if (hours > 0) {
    return `${hours}h ${minutes}m`
  }
  return `${minutes}m`
}

function formatDate(dateStr: string): string {
  return new Date(dateStr).toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}
</script>

<style scoped lang="scss">
.offline-simulation-list {
  height: 100%;
  display: flex;
  flex-direction: column;
  padding: 12px;
  background: var(--el-bg-color);

  .search-input {
    flex-shrink: 0;
    margin-bottom: 12px;
  }

  .list-container {
    flex: 1;
    overflow-y: auto;
    
    &::-webkit-scrollbar {
      width: 6px;
    }
    
    &::-webkit-scrollbar-thumb {
      background: var(--el-border-color);
      border-radius: 3px;
    }
  }

  .list-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 14px 12px;
    border-radius: 8px;
    cursor: pointer;
    transition: all 0.2s ease;
    border: 1px solid transparent;

    &:hover {
      background: var(--el-fill-color-light);
      border-color: var(--el-border-color-light);
    }

    &:not(:last-child) {
      margin-bottom: 8px;
    }

    .item-info {
      flex: 1;
      min-width: 0;

      .item-name {
        font-weight: 500;
        font-size: 14px;
        color: var(--el-text-color-primary);
        margin-bottom: 6px;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }

      .item-meta {
        display: flex;
        flex-wrap: wrap;
        gap: 12px;
        font-size: 12px;
        color: var(--el-text-color-secondary);

        .meta-tag {
          display: flex;
          align-items: center;
          gap: 4px;

          .el-icon {
            font-size: 12px;
          }
        }
      }
    }
  }

  // Skeleton styles
  .skeleton-item {
    cursor: default;
    
    &:hover {
      background: transparent;
      border-color: transparent;
    }

    .item-info {
      .skeleton-name {
        width: 40%;
        height: 16px;
        margin-bottom: 8px;
      }

      .skeleton-meta {
        display: flex;
        gap: 16px;

        .skeleton-meta-item {
          width: 60px;
          height: 12px;
        }
      }
    }

    .skeleton-btn {
      width: 28px;
      height: 28px;
    }
  }

  .empty-state {
    display: flex;
    justify-content: center;
    align-items: center;
    height: 200px;
  }

  .loading-more,
  .no-more {
    text-align: center;
    padding: 16px;
    color: var(--el-text-color-secondary);
    font-size: 12px;

    .el-icon {
      margin-right: 4px;
    }
  }
}
</style>
