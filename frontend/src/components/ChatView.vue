<script setup>
import { ref, computed, watch, nextTick } from 'vue';
import MessageItem from './MessageItem.vue';
import { store, sendQuestion } from '../store';

const input = ref('');
const listEl = ref(null);

const currentTitle = computed(() => {
  const s = store.sessions.find((x) => x.session_id === store.currentId);
  return s ? s.title || '新会话' : '新会话';
});

function scrollToBottom() {
  nextTick(() => {
    if (listEl.value) listEl.value.scrollTop = listEl.value.scrollHeight;
  });
}

// 会话切换与新消息时滚到底；流式期间跟随内容增长
watch(() => store.currentId, scrollToBottom);
watch(() => store.messages.length, scrollToBottom);
watch(
  () => {
    const last = store.messages[store.messages.length - 1];
    return last ? last.content.length : 0;
  },
  scrollToBottom
);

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
      <div class="chat-badge">MySQL 5.7 · SQL 只读守卫</div>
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
      <textarea
        v-model="input"
        rows="2"
        placeholder="输入经营分析问题，例如：四平台GMV与退款率对比 / 抖音的直播时段分布有什么特点？（Enter 发送，Shift+Enter 换行）"
        @keydown="onKeydown"
      ></textarea>
      <button
        class="btn-send"
        :disabled="store.sending || !input.trim()"
        @click="onSend"
      >
        {{ store.sending ? '生成中…' : '发送' }}
      </button>
    </footer>
  </main>
</template>
