<script setup>
import { computed, ref } from 'vue';
import { marked } from 'marked';
import DOMPurify from 'dompurify';
import ChartBlock from './ChartBlock.vue';
import { exportCsv } from '../api';
import { showToast } from '../store';

const props = defineProps({
  msg: { type: Object, required: true },
});

marked.setOptions({ breaks: true });

const isAssistant = computed(() => props.msg.role === 'assistant');
const thinking = computed(
  () => isAssistant.value && !props.msg.content && !props.msg.error
);
const html = computed(() =>
  DOMPurify.sanitize(marked.parse(props.msg.content || ''))
);
const canExport = computed(() => isAssistant.value && !!props.msg.sql && !props.msg.error && !thinking.value);

const exporting = ref(false);
async function onExport() {
  if (exporting.value) return;
  exporting.value = true;
  try {
    const name = await exportCsv(props.msg.sql, '分析结果');
    showToast(`已导出 ${name}`);
  } catch (e) {
    showToast(`导出失败：${e.message}`);
  } finally {
    exporting.value = false;
  }
}
</script>

<template>
  <div class="msg" :class="msg.role">
    <div class="avatar" :class="msg.role">
      {{ msg.role === 'user' ? '我' : 'AI' }}
    </div>
    <div class="bubble">
      <template v-if="msg.role === 'user'">
        <span class="user-text">{{ msg.content }}</span>
      </template>
      <template v-else>
        <div v-if="thinking" class="dots"><span></span><span></span><span></span></div>
        <div v-else class="md" v-html="html"></div>
        <div v-if="msg.error" class="msg-error">⚠ {{ msg.error }}</div>
        <ChartBlock v-for="(c, i) in msg.charts" :key="i" :spec="c" />
        <button
          v-if="canExport"
          class="btn-export"
          :disabled="exporting"
          title="把本次查询结果导出为 CSV（Excel 可直接打开）"
          @click="onExport"
        >⬇ 导出结果 CSV</button>
      </template>
    </div>
  </div>
</template>

<style scoped>
.btn-export {
  margin-top: 8px;
  font-size: 12px;
  padding: 4px 10px;
  border: 1px solid #d0d7de;
  border-radius: 6px;
  background: #fff;
  color: #24292f;
  cursor: pointer;
}
.btn-export:hover:not(:disabled) {
  background: #f6f8fa;
}
.btn-export:disabled {
  opacity: 0.6;
  cursor: default;
}
</style>
