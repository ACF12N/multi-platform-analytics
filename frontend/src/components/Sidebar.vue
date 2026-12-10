<script setup>
import { ref } from 'vue';
import { store, newSession, selectSession, removeSession, showToast } from '../store';
import { importOrders } from '../api';

function timeAgo(s) {
  if (!s) return '';
  const t = new Date(String(s).replace(' ', 'T')).getTime();
  if (!t) return '';
  const diff = Date.now() - t;
  const min = Math.floor(diff / 60000);
  if (min < 1) return '刚刚';
  if (min < 60) return `${min}分钟前`;
  const hr = Math.floor(min / 60);
  if (hr < 24) return `${hr}小时前`;
  const day = Math.floor(hr / 24);
  if (day < 30) return `${day}天前`;
  const d = new Date(t);
  return `${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

async function onCreate() {
  await newSession();
}

// 新建会话时回到对话视图
function startChat() {
  store.view = 'chat';
  onCreate();
}

// 数据管理 / 对话 视图切换
function toggleView() {
  store.view = store.view === 'data' ? 'chat' : 'data';
}

// 点击会话：回到对话视图并加载
function pickSession(id) {
  store.view = 'chat';
  selectSession(id);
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
    const fixed = (d.cleaning && d.cleaning.repaired && d.cleaning.repaired.length) || 0;
    const fixedNote = fixed ? `，清洗修复 ${fixed} 行` : '';
    if (d.failed && !d.imported) {
      showToast(`导入失败：${d.total} 行全部校验不通过（如 ${(d.errors && d.errors[0] && d.errors[0].reason) || '格式错误'}）${fixedNote}`);
    } else {
      showToast(`导入完成：新增 ${d.imported} 行，重复 ${d.duplicate} 行，失败 ${d.failed} 行${fixedNote}`);
    }
  } catch (err) {
    showToast(`导入失败：${err.message}`);
  }
}
</script>

<template>
  <aside class="sidebar">
    <div class="brand">
      <div class="brand-row">
        <span class="brand-title">多平台电商智能数据分析</span>
      </div>
    </div>

    <button class="btn-new" @click="startChat">＋ 新建会话</button>
    <button class="btn-import" title="上传 CSV 订单数据到数仓" @click="pickFile">⇪ 导入订单 CSV</button>
    <button
      class="btn-import btn-dview"
      :title="store.view === 'data' ? '返回对话' : '表清单 / 字段结构 / 分页预览（不经大模型）'"
      @click="toggleView"
    >{{ store.view === 'data' ? '← 返回对话' : '▤ 数据管理' }}</button>
    <input
      ref="fileInput"
      type="file"
      accept=".csv,text/csv"
      style="display: none"
      @change="onFileChange"
    />

    <div class="nav-label">会话 · {{ store.sessions.length }}</div>
    <nav class="session-list">
      <div
        v-for="s in store.sessions"
        :key="s.session_id"
        class="session-item"
        :class="{ active: s.session_id === store.currentId }"
        @click="pickSession(s.session_id)"
      >
        <div class="session-title">{{ s.title || '新会话' }}</div>
        <div class="session-meta">
          <span class="session-time">{{ timeAgo(s.updated_at) }}</span>
          <button class="btn-del" title="删除会话" @click="onDelete($event, s.session_id)">×</button>
        </div>
      </div>
      <div v-if="!store.sessions.length" class="session-empty">暂无会话</div>
    </nav>

    <div class="sidebar-foot">
      <div class="user-chip">
        <div>
          <div class="user-name">周云峰</div>
          <div class="user-role">20231048085 · 智23.8</div>
        </div>
      </div>
      <span class="foot-badge">本地</span>
    </div>
  </aside>
</template>

<style scoped>
.btn-dview {
  margin-top: 6px;
}
</style>
