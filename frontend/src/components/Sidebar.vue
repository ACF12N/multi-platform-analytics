<script setup>
import { ref } from 'vue';
import { store, newSession, selectSession, removeSession, showToast } from '../store';
import { importOrders } from '../api';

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

// ---------- CSV 订单导入 ----------
const fileInput = ref(null);
function pickFile() {
  fileInput.value?.click();
}

async function onFileChange(e) {
  const file = e.target.files && e.target.files[0];
  e.target.value = ''; // 允许重复选择同一文件
  if (!file) return;
  try {
    const body = await importOrders(file);
    const d = (body && body.data) || {};
    if (d.failed && !d.imported) {
      showToast(`导入失败：${d.total} 行全部校验不通过（如 ${(d.errors && d.errors[0] && d.errors[0].reason) || '格式错误'}）`);
    } else {
      showToast(`导入完成：新增 ${d.imported} 行，重复 ${d.duplicate} 行，失败 ${d.failed} 行`);
    }
  } catch (err) {
    showToast(`导入失败：${err.message}`);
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
    <button class="btn-new btn-import" title="上传 CSV 订单数据到数仓" @click="pickFile">⇪ 导入订单 CSV</button>
    <input
      ref="fileInput"
      type="file"
      accept=".csv,text/csv"
      style="display: none"
      @change="onFileChange"
    />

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

<style scoped>
.btn-import {
  margin-top: 6px;
  font-weight: 400;
  opacity: 0.82;
  border-style: dashed;
}
.btn-import:hover {
  opacity: 1;
}
</style>
