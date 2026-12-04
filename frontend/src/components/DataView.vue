<script setup>
import { ref, computed, onMounted } from 'vue';
import { showToast } from '../store';
import { fetchTables, fetchTableOverview, fetchTableRows } from '../api';

const PAGE_SIZE = 50;

const tables = ref([]);
const loading = ref(false);
const selected = ref(null); // 表名，null = 表清单
const overview = ref(null); // {comment, total_rows, columns}
const rowsData = ref(null); // {total, page, page_size, columns, rows}
const page = ref(1);
const rowsLoading = ref(false);

const totalRows = computed(() => tables.value.reduce((n, t) => n + t.row_count, 0));
const totalPages = computed(() =>
  rowsData.value ? Math.max(1, Math.ceil(rowsData.value.total / PAGE_SIZE)) : 1
);

async function loadTables() {
  loading.value = true;
  try {
    const d = await fetchTables();
    tables.value = (d && d.tables) || [];
  } catch (e) {
    showToast(`表清单加载失败：${e.message}`);
  } finally {
    loading.value = false;
  }
}

async function openTable(name) {
  selected.value = name;
  overview.value = null;
  rowsData.value = null;
  page.value = 1;
  loading.value = true;
  try {
    const [ov, rw] = await Promise.all([
      fetchTableOverview(name),
      fetchTableRows(name, 1, PAGE_SIZE),
    ]);
    overview.value = ov;
    rowsData.value = rw;
  } catch (e) {
    showToast(`表详情加载失败：${e.message}`);
    selected.value = null;
  } finally {
    loading.value = false;
  }
}

async function gotoPage(p) {
  if (!selected.value || p < 1 || p > totalPages.value || rowsLoading.value) return;
  rowsLoading.value = true;
  page.value = p;
  try {
    rowsData.value = await fetchTableRows(selected.value, p, PAGE_SIZE);
  } catch (e) {
    showToast(`分页加载失败：${e.message}`);
  } finally {
    rowsLoading.value = false;
  }
}

function fmt(v) {
  if (v === null || v === undefined) return '—';
  if (typeof v === 'number') {
    return Number.isInteger(v)
      ? v.toLocaleString('en-US')
      : v.toLocaleString('en-US', { maximumFractionDigits: 2 });
  }
  const s = String(v);
  if (/^\d{4}-\d{2}-\d{2}T/.test(s)) return s.replace('T', ' ').slice(0, 19);
  return s;
}

onMounted(loadTables);
</script>

<template>
  <main class="dview">
    <header class="chat-head dv-head">
      <div class="dv-head-left">
        <button v-if="selected" class="dv-back" @click="selected = null">← 返回</button>
        <div class="chat-title">{{ selected || '数据管理' }}</div>
        <span v-if="selected && overview" class="head-meta">{{ overview.total_rows.toLocaleString() }} 行</span>
        <span v-else-if="tables.length" class="head-meta">{{ tables.length }} 张表 · {{ totalRows.toLocaleString() }} 行</span>
      </div>
      <span class="chat-badge"><i class="dv-dot"></i>MySQL 5.7 · 只读直查</span>
    </header>

    <div class="dv-body">
      <!-- 表清单 -->
      <template v-if="!selected">
        <div v-if="loading" class="dv-tip">加载中…</div>
        <template v-else>
          <table class="dv-table dv-list">
            <thead>
              <tr><th>表名</th><th>说明</th><th class="num">行数</th></tr>
            </thead>
            <tbody>
              <tr v-for="t in tables" :key="t.name" @click="openTable(t.name)">
                <td class="mono">{{ t.name }}</td>
                <td class="cmt">{{ t.comment || '—' }}</td>
                <td class="num strong">{{ t.row_count.toLocaleString() }}</td>
              </tr>
            </tbody>
          </table>
          <div class="dv-note">
            直连数仓只读账号，逐表精确 COUNT —— 本页不经大模型生成 SQL，用于数据核对与分页预览。
          </div>
        </template>
      </template>

      <!-- 表详情：字段概况 + 分页预览 -->
      <template v-else>
        <div v-if="loading" class="dv-tip">加载中…</div>
        <template v-else>
          <section class="dv-sec">
            <h3>字段与概况 <span v-if="overview" class="sec-sub">{{ overview.comment || '无表注释' }}</span></h3>
            <table v-if="overview" class="dv-table">
              <thead>
                <tr>
                  <th class="num">#</th><th>字段</th><th>类型</th><th>键</th>
                  <th class="num">空值</th><th>时间范围</th><th>说明</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(c, i) in overview.columns" :key="c.name">
                  <td class="num dim">{{ i + 1 }}</td>
                  <td class="mono">{{ c.name }}</td>
                  <td class="mono small">{{ c.type }}</td>
                  <td>
                    <span v-if="c.key" class="dv-key" :class="c.key.toLowerCase()">{{ c.key }}</span>
                    <span v-else class="dim">—</span>
                  </td>
                  <td class="num">{{ c.null_count.toLocaleString() }}</td>
                  <td class="small">{{ c.min != null ? `${fmt(c.min)} ~ ${fmt(c.max)}` : '—' }}</td>
                  <td class="cmt small">{{ c.comment || '—' }}</td>
                </tr>
              </tbody>
            </table>
          </section>

          <section v-if="rowsData" class="dv-sec">
            <h3>
              数据预览
              <span class="sec-sub">共 {{ rowsData.total.toLocaleString() }} 行 · 按主键升序</span>
              <span class="dv-pager">
                <button class="dv-pg" :disabled="page <= 1 || rowsLoading" @click="gotoPage(page - 1)">上一页</button>
                <span class="dv-pg-info">{{ page }} / {{ totalPages }}</span>
                <button class="dv-pg" :disabled="page >= totalPages || rowsLoading" @click="gotoPage(page + 1)">下一页</button>
              </span>
            </h3>
            <div class="dv-scroll">
              <table class="dv-table dv-data">
                <thead>
                  <tr><th v-for="cn in rowsData.columns" :key="cn" class="mono">{{ cn }}</th></tr>
                </thead>
                <tbody>
                  <tr v-for="(r, ri) in rowsData.rows" :key="ri">
                    <td v-for="cn in rowsData.columns" :key="cn" class="mono cell">{{ fmt(r[cn]) }}</td>
                  </tr>
                  <tr v-if="!rowsData.rows.length">
                    <td :colspan="rowsData.columns.length" class="dv-empty">本页无数据</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </section>
        </template>
      </template>
    </div>
  </main>
</template>

<style scoped>
.dview {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  background: var(--bg, #fff);
}
.dv-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 24px;
}
.dv-head-left {
  display: flex;
  align-items: baseline;
  gap: 10px;
  min-width: 0;
}
.dv-back {
  border: 1px solid var(--line, #e8e8ea);
  background: #fff;
  border-radius: 999px;
  padding: 3px 12px;
  font-size: 12.5px;
  color: var(--ink, #1f2328);
  cursor: pointer;
}
.dv-back:hover {
  background: var(--hover, #eceef0);
}
.dv-dot {
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #16a34a;
  margin-right: 6px;
  vertical-align: 1px;
}
.dv-body {
  flex: 1;
  overflow: auto;
  padding: 18px 26px 30px;
}
.dv-tip {
  text-align: center;
  color: #9ca3af;
  padding: 48px 0;
  font-size: 13px;
}
.dv-note {
  margin-top: 14px;
  font-size: 12.5px;
  color: #9ca3af;
}

.dv-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}
.dv-table th,
.dv-table td {
  border-bottom: 1px solid var(--line, #e8e8ea);
  padding: 9px 12px;
  text-align: left;
  vertical-align: top;
}
.dv-table thead th {
  position: sticky;
  top: 0;
  background: #f7f7f8;
  color: #4b5563;
  font-weight: 600;
  font-size: 12.5px;
  z-index: 1;
}
.dv-table tbody tr:hover {
  background: var(--hover, #eceef0);
}
.dv-list tbody tr {
  cursor: pointer;
}
.dv-table .num {
  text-align: right;
  font-variant-numeric: tabular-nums;
}
.dv-table .strong {
  font-weight: 600;
}
.mono {
  font-family: Consolas, 'Courier New', ui-monospace, monospace;
  font-size: 12.5px;
}
.small {
  font-size: 12px;
}
.dim {
  color: #9ca3af;
}
.cmt {
  color: #6b7280;
}

.dv-sec {
  margin-bottom: 26px;
}
.dv-sec h3 {
  font-size: 14.5px;
  font-weight: 600;
  margin-bottom: 10px;
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.sec-sub {
  font-size: 12px;
  color: #9ca3af;
  font-weight: 400;
}
.dv-key {
  display: inline-block;
  font-size: 11px;
  padding: 1px 7px;
  border-radius: 999px;
  font-family: Consolas, monospace;
}
.dv-key.pri {
  background: #fef3c7;
  color: #92400e;
}
.dv-key.uni {
  background: #dcfce7;
  color: #166534;
}
.dv-key.mul {
  background: #dbeafe;
  color: #1e40af;
}

.dv-pager {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 400;
}
.dv-pg {
  border: 1px solid var(--line, #e8e8ea);
  background: #fff;
  border-radius: 8px;
  padding: 3px 12px;
  font-size: 12.5px;
  cursor: pointer;
  color: var(--ink, #1f2328);
}
.dv-pg:hover:not(:disabled) {
  background: var(--hover, #eceef0);
}
.dv-pg:disabled {
  opacity: 0.45;
  cursor: default;
}
.dv-pg-info {
  font-size: 12.5px;
  color: #6b7280;
  font-variant-numeric: tabular-nums;
}

.dv-scroll {
  overflow-x: auto;
  border: 1px solid var(--line, #e8e8ea);
  border-radius: 10px;
}
.dv-data {
  min-width: max-content;
}
.dv-data tbody td.cell {
  white-space: nowrap;
}
.dv-data tbody tr {
  cursor: default;
}
.dv-empty {
  text-align: center;
  color: #9ca3af;
  padding: 22px 0;
  cursor: default;
}
</style>
