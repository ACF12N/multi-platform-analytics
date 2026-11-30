<script setup>
import { store, newSession, selectSession, removeSession } from '../store';

function formatTime(s) {
  if (!s) return '';
  const t = String(s).replace('T', ' ');
  return t.slice(5, 16);
}

async function onCreate() {
  await newSession();
}

function onDelete(e, sessionId) {
  e.stopPropagation();
  if (window.confirm('确定删除该会话及其全部消息？')) {
    removeSession(sessionId);
  }
}
</script>

<template>
  <aside class="sidebar">
    <div class="brand">
      <div class="brand-title">多平台电商智能数据分析</div>
      <div class="brand-sub">NL2SQL · 智能问数</div>
    </div>

    <button class="btn-new" @click="onCreate">＋ 新建会话</button>

    <nav class="session-list">
      <div
        v-for="s in store.sessions"
        :key="s.session_id"
        class="session-item"
        :class="{ active: s.session_id === store.currentId }"
        @click="selectSession(s.session_id)"
      >
        <div class="session-title">{{ s.title || '新会话' }}</div>
        <div class="session-meta">
          <span class="session-time">{{ formatTime(s.updated_at) }}</span>
          <button class="btn-del" title="删除会话" @click="onDelete($event, s.session_id)">×</button>
        </div>
      </div>
      <div v-if="!store.sessions.length" class="session-empty">暂无会话</div>
    </nav>

    <div class="sidebar-foot">淘宝 / 京东 / 拼多多 / 抖音</div>
  </aside>
</template>
