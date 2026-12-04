/** 全局状态：会话列表 / 当前消息流 / 推荐问题。 */
import { reactive } from 'vue';
import * as api from './api';

export const store = reactive({
  sessions: [],
  suggestions: [],
  meta: { model: '', base_url: '' },
  currentId: null,
  messages: [], // {message_id?, role, content, charts: [spec], error?}
  loadingMessages: false,
  sending: false,
  view: 'chat', // 'chat' 对话 | 'data' 数据管理
  toast: '', // 顶部错误提示
});

let toastTimer = null;
export function showToast(msg) {
  store.toast = msg;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (store.toast = ''), 4000);
}

export async function loadSessions() {
  try {
    store.sessions = await api.fetchSessions();
  } catch (e) {
    showToast(`会话列表加载失败：${e.message}`);
  }
}

export async function loadSuggestions() {
  try {
    store.suggestions = await api.fetchSuggestions();
  } catch {
    store.suggestions = [];
  }
}

export async function loadMeta() {
  try {
    store.meta = (await api.fetchMeta()) || {};
  } catch {
    /* 静默降级：chip 显示兜底文案 */
  }
}

function toView(m) {
  return {
    message_id: m.message_id,
    role: m.role,
    content: m.content || '',
    charts: Array.isArray(m.chart_spec) ? m.chart_spec : [],
    sql: m.sql || null,
  };
}

export async function selectSession(sessionId) {
  if (store.sending) return;
  store.currentId = sessionId;
  store.messages = [];
  if (!sessionId) return;
  store.loadingMessages = true;
  try {
    store.messages = (await api.fetchMessages(sessionId)).map(toView);
  } catch (e) {
    showToast(`历史消息加载失败：${e.message}`);
  } finally {
    store.loadingMessages = false;
  }
}

export async function newSession() {
  if (store.sending) return null;
  try {
    const s = await api.createSession();
    store.sessions.unshift(s);
    store.currentId = s.session_id;
    store.messages = [];
    return s;
  } catch (e) {
    showToast(`新建会话失败：${e.message}`);
    return null;
  }
}

export async function removeSession(sessionId) {
  try {
    await api.deleteSession(sessionId);
    store.sessions = store.sessions.filter((s) => s.session_id !== sessionId);
    if (store.currentId === sessionId) await selectSession(null);
  } catch (e) {
    showToast(`删除失败：${e.message}`);
  }
}

/** 发送问题：乐观追加用户消息 + 助手占位，随后 SSE 流式填充。 */
export async function sendQuestion(text) {
  const question = (text || '').trim();
  if (!question || store.sending) return;
  if (!store.currentId) {
    const ok = await newSession();
    if (!ok) return;
  }

  store.messages.push({ role: 'user', content: question, charts: [] });
  const assistant = reactive({ role: 'assistant', content: '', charts: [], error: '' });
  store.messages.push(assistant);
  store.sending = true;

  try {
    await api.streamChat(store.currentId, question, (event, data) => {
      if (event === 'token') assistant.content += data.text || '';
      else if (event === 'chart') assistant.charts = data.charts || [];
      else if (event === 'error') assistant.error = data.msg || 'AI 服务异常';
      else if (event === 'done') {
        assistant.message_id = data.message_id;
        assistant.sql = data.sql || null;
      }
    });
    if (!assistant.content && !assistant.error) {
      assistant.error = '服务未返回内容，请重试';
    }
  } catch (e) {
    assistant.error = assistant.error || e.message;
  } finally {
    store.sending = false;
    // 刷新会话标题与排序（首条消息后端会生成标题）
    loadSessions();
  }
}
