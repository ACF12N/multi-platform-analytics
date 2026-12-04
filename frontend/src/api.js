/** 后端 API 封装：REST + SSE 流式。 */

const JSON_HEADERS = { 'Content-Type': 'application/json' };

async function parseDetail(res) {
  const body = await res.json().catch(() => null);
  if (body && body.detail != null) {
    return typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail);
  }
  if (body && body.msg) return body.msg;
  return `请求失败（HTTP ${res.status}）`;
}

async function handle(res) {
  if (!res.ok) throw new Error(await parseDetail(res));
  return res.json();
}

export async function fetchSuggestions() {
  const body = await handle(await fetch('/suggestions'));
  return body.data || [];
}

/** 运行元信息：当前配置的大模型 agent。 */
export async function fetchMeta() {
  const body = await handle(await fetch('/meta'));
  return body.data || {};
}

/** 导出查询结果为 CSV 并触发浏览器下载，返回文件名。 */
export async function exportCsv(sql, title) {
  const res = await fetch('/export/csv', {
    method: 'POST',
    headers: JSON_HEADERS,
    body: JSON.stringify({ sql, title }),
  });
  if (!res.ok) throw new Error(await parseDetail(res));
  const blob = await res.blob();
  const m = /filename\*=UTF-8''([^;]+)/i.exec(res.headers.get('content-disposition') || '');
  const filename = m ? decodeURIComponent(m[1]) : '报表.csv';
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
  return filename;
}

/** CSV 订单数据导入（multipart）。 */
export async function importOrders(file) {
  const form = new FormData();
  form.append('file', file);
  return handle(await fetch('/import/orders', { method: 'POST', body: form }));
}

export async function fetchSessions() {
  const body = await handle(await fetch('/sessions'));
  return body.data || [];
}

export async function createSession() {
  const body = await handle(await fetch('/sessions', { method: 'POST' }));
  return body.data;
}

export async function deleteSession(sessionId) {
  await handle(await fetch(`/sessions/${sessionId}`, { method: 'DELETE' }));
}

export async function fetchMessages(sessionId) {
  const body = await handle(await fetch(`/sessions/${sessionId}/messages`));
  return body.data || [];
}

/**
 * SSE 流式问答：POST + Fetch 流解析（EventSource 不支持 POST）。
 * onEvent(event, data)：token{text} / chart{charts} / error{msg} / done{...}
 */
export async function streamChat(sessionId, question, onEvent) {
  const res = await fetch(`/sessions/${sessionId}/chat`, {
    method: 'POST',
    headers: JSON_HEADERS,
    body: JSON.stringify({ question }),
  });
  if (!res.ok) throw new Error(await parseDetail(res));

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buf = '';
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    let idx;
    while ((idx = buf.indexOf('\n\n')) !== -1) {
      const block = buf.slice(0, idx);
      buf = buf.slice(idx + 2);
      let event = 'message';
      let data = '';
      for (const line of block.split('\n')) {
        if (line.startsWith('event: ')) event = line.slice(7).trim();
        else if (line.startsWith('data: ')) data += line.slice(6);
      }
      if (!data) continue;
      try {
        onEvent(event, JSON.parse(data));
      } catch {
        onEvent(event, { raw: data });
      }
    }
  }
}

// ===== 数据管理（数仓只读直查，不经过大模型）=====
export async function fetchTables() {
  const body = await handle(await fetch('/tables'));
  return body.data;
}

export async function fetchTableOverview(name) {
  const body = await handle(await fetch(`/tables/${encodeURIComponent(name)}`));
  return body.data;
}

export async function fetchTableRows(name, page, pageSize) {
  const body = await handle(
    await fetch(`/tables/${encodeURIComponent(name)}/rows?page=${page}&page_size=${pageSize}`)
  );
  return body.data;
}
