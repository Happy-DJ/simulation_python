<template>
  <el-dialog
    :model-value="visible"
    @update:model-value="$emit('update:visible', $event)"
    title="代码编辑器"
    width="800px"
    class="code-editor-dialog"
    :close-on-click-modal="false"
    destroy-on-close
  >
    <template #header>
      <div class="editor-header">
        <span class="editor-title">
          代码编辑 - {{ editorTitle }}
        </span>
        <el-select
          :model-value="language"
          @update:model-value="$emit('update:language', $event)"
          size="small"
          class="language-select"
        >
          <el-option v-for="opt in languageOptions" :key="opt.value" :label="opt.label" :value="opt.value" />
        </el-select>
      </div>
    </template>

    <div class="code-editor-wrapper">
      <codemirror
        :model-value="code"
        @update:model-value="$emit('update:code', $event)"
        placeholder="在此输入逻辑代码..."
        :style="{ height: '500px', fontSize: '14px', backgroundColor: 'var(--panel-bg-color)' }"
        :autofocus="true"
        :indent-with-tab="true"
        :tab-size="4"
        :extensions="extensions"
      />
    </div>

    <template #footer>
      <el-button @click="$emit('update:visible', false)">取消</el-button>
      <el-button type="primary" @click="$emit('save')">保存</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Codemirror } from 'vue-codemirror'
import { java } from '@codemirror/lang-java'
import { python } from '@codemirror/lang-python'
import { javascript } from '@codemirror/lang-javascript'
import { oneDark } from '@codemirror/theme-one-dark'
import { autocompletion, completionKeymap, closeBrackets, closeBracketsKeymap, completeAnyWord, completeFromList } from '@codemirror/autocomplete'
import { keymap } from '@codemirror/view'

const props = defineProps<{
  visible: boolean
  code: string
  language: string
  hook: { type: string; index: number } | null
  target: 'hook' | 'prop' | 'method'
  hookList: Array<{ key: string; label: string }>
}>()

const emit = defineEmits<{
  (e: 'update:visible', val: boolean): void
  (e: 'update:code', val: string): void
  (e: 'update:language', val: string): void
  (e: 'save'): void
}>()

const editorTitle = computed(() => {
  if (props.target === 'hook' && props.hook) {
    const found = props.hookList.find(h => h.key === props.hook?.type)
    return found?.label ?? ''
  }
  if (props.target === 'method') return '方法编辑'
  if (props.target === 'prop') return '属性编辑'
  return ''
})

const languageOptions = [
  { label: 'Java', value: 'java' },
  { label: 'Python', value: 'python' },
  { label: 'JavaScript', value: 'javascript' }
]

const javaKeywords = [
  'abstract', 'assert', 'boolean', 'break', 'byte', 'case', 'catch', 'char', 'class', 'const',
  'continue', 'default', 'do', 'double', 'else', 'enum', 'extends', 'final', 'finally', 'float',
  'for', 'goto', 'if', 'implements', 'import', 'instanceof', 'int', 'interface', 'long', 'native',
  'new', 'package', 'private', 'protected', 'public', 'return', 'short', 'static', 'strictfp',
  'super', 'switch', 'synchronized', 'this', 'throw', 'throws', 'transient', 'try', 'void',
  'volatile', 'while'
]

const javascriptKeywords = [
  'await', 'break', 'case', 'catch', 'class', 'const', 'continue', 'debugger', 'default', 'delete',
  'do', 'else', 'export', 'extends', 'finally', 'for', 'function', 'if', 'import', 'in',
  'instanceof', 'let', 'new', 'return', 'super', 'switch', 'this', 'throw', 'try', 'typeof',
  'var', 'void', 'while', 'with', 'yield'
]

const extensions = computed(() => {
  const completionSources = [completeAnyWord]
  if (props.language === 'java') {
    completionSources.unshift(completeFromList(javaKeywords))
  } else if (props.language === 'javascript') {
    completionSources.unshift(completeFromList(javascriptKeywords))
  }

  const exts = [
    oneDark,
    autocompletion({
      activateOnTyping: true,
      override: completionSources
    }),
    closeBrackets(),
    keymap.of([...closeBracketsKeymap, ...completionKeymap])
  ]
  if (props.language === 'java') exts.push(java())
  else if (props.language === 'python') exts.push(python())
  else if (props.language === 'javascript') exts.push(javascript())
  return exts
})
</script>

<style scoped lang="scss">
.code-editor-dialog :deep(.el-dialog__body) {
  padding: 16px;
}

.editor-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.editor-title {
  font-size: 16px;
  font-weight: 600;
}

.language-select {
  width: 120px;
}

.code-editor-wrapper {
  border: 1px solid var(--border-color);
  border-radius: 4px;
  overflow: hidden;
}
</style>
