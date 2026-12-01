<script setup>
import { ref, computed, watch, nextTick, onMounted, onUnmounted } from 'vue';
import MessageItem from './MessageItem.vue';
import { store, sendQuestion } from '../store';

const input = ref('');
const listEl = ref(null);

const currentTitle = computed(() => {
  const s = store.sessions.find((x) => x.session_id === store.currentId);
  return s ? s.title || '新会话' : '新会话';
});

const chartsCount = computed(() =>
  store.messages.reduce((n, m) => n + ((m.charts && m.charts.length) || 0), 0)
);

function scrollToBottom() {
  nextTick(() => {
    if (listEl.value) listEl.value.scrollTop = listEl.value.scrollHeight;
  });
}

// 会话切换、新消息、图表渲染、窗口尺寸变化时都滚到底
watch(() => store.currentId, scrollToBottom);
watch(() => store.messages.length, scrollToBottom);
watch(chartsCount, scrollToBottom);
// done 事件后导出按钮（sql 字段）才出现，发送结束时再滚一次
watch(
  () => store.sending,
  (v) => {
    if (!v) scrollToBottom();
  }
);
watch(
  () => {
    const last = store.messages[store.messages.length - 1];
    return last ? last.content.length : 0;
  },
  scrollToBottom
);

function onWindowResize() {
  scrollToBottom();
}
onMounted(() => window.addEventListener('resize', onWindowResize));
onUnmounted(() => window.removeEventListener('resize', onWindowResize));

async function onSend() {
  const text = input.value;
  if (!text.trim() || store.sending) return;
  input.value = '';
  await sendQuestion(text);
}

function onKeydown(e) {
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    onSend();
  }
}

function useSuggestion(s) {
  input.value = s;
  onSend();
}
</script>

<template>
  <main class="chat">
    <header class="chat-head">
      <div class="chat-title">{{ currentTitle }}</div>
      <div class="head-right">
        <span class="head-meta">76,925 行 · 8 表</span>
        <span class="chat-badge">MySQL 5.7 · SQL 只读守卫</span>
      </div>
    </header>

    <div ref="listEl" class="msg-list">
      <div v-if="store.loadingMessages" class="state-tip">加载历史消息…</div>

      <div v-else-if="!store.messages.length" class="empty">
        <div class="empty-title">问一句，看四平台经营数据</div>
        <div class="empty-sub">
          系统基于自然语言生成 SQL，结果来自真实数仓（2025-01 ~ 2026-11，7.7 万行）
        </div>
        <div class="suggestions">
          <button
            v-for="s in store.suggestions"
            :key="s"
            class="chip"
            @click="useSuggestion(s)"
          >
            {{ s }}
          </button>
        </div>
      </div>

      <template v-else>
        <MessageItem
          v-for="(m, i) in store.messages"
          :key="m.message_id || i"
          :msg="m"
        />
      </template>
    </div>

    <footer class="composer">
      <div class="composer-shell">
        <textarea
          v-model="input"
          rows="2"
          placeholder="问一句四平台经营数据，例如：各平台 GMV 对比如何？"
          @keydown="onKeydown"
        ></textarea>
        <div class="composer-row">
          <span class="composer-hint">Enter 发送 · Shift+Enter 换行</span>
          <span class="engine-chip">NL2SQL · DeepSeek</span>
          <button
            class="btn-send"
            :disabled="store.sending || !input.trim()"
            title="发送"
            @click="onSend"
          >
            {{ store.sending ? '⋯' : '↑' }}
          </button>
        </div>
      </div>
      <div class="status-line">
        <span>多平台电商交易数据集 · 76,925 行 · 8 表 · 2025-01 ~ 2026-11</span>
        <span>本地部署 · FastAPI + Vue 3</span>
      </div>
    </footer>
  </main>
</template>
