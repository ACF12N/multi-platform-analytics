# 多平台电商智能数据分析系统 · API 接入文档

> 版本 V1.0 · 2026-12 · 与 OpenAI Chat Completions 协议兼容

## 一、接入参数

| PARAM | VALUE |
| --- | --- |
| base_url (OpenAI) | 本机：`http://127.0.0.1:8000/v1` ；公网：`https://human-store-alberta-vertical.trycloudflare.com/v1` |
| api_key | `.env` 未配置 `OPENAPI_KEY` 时填任意非空字符串；配置后必须与服务端一致（`Authorization: Bearer <key>`） |
| model | 填任意字符串（不参与路由），以响应 `model` 字段为准；当前服务端为 `deepseek-chat` |

## 二、快速开始

### 1. 查看可用模型

```bash
curl http://127.0.0.1:8000/v1/models
```

```json
{"object":"list","data":[{"id":"deepseek-chat","object":"model","created":0,"owned_by":"deepseek"}]}
```

### 2. 非流式对话补全

```bash
curl -X POST http://127.0.0.1:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-chat","messages":[{"role":"user","content":"GMV最高的平台是哪个"}]}'
```

真实响应（节选）：

```json
{
  "id": "chatcmpl-364def76040e41d9a578e689dd42b65a",
  "object": "chat.completion",
  "created": 1796208098,
  "model": "deepseek-chat",
  "choices": [{
    "index": 0,
    "message": {"role": "assistant", "content": "**GMV 最高的平台是京东，GMV 为 4,321,890.17 元**（已支付口径…）"},
    "finish_reason": "stop"
  }],
  "usage": {"prompt_tokens": 11, "completion_tokens": 145, "total_tokens": 156},
  "charts": [{"type": "bar", "title": "…", "x_field": "…", "y_fields": ["…"], "y_names": ["…"], "data": ["…"]}],
  "sql": "SELECT …",
  "session_id": "5f0e…"
}
```

### 3. 流式对话补全（SSE）

```bash
curl -N -X POST http://127.0.0.1:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"618当天GMV多少"}],"stream":true}'
```

输出为 OpenAI 风格 SSE 帧（`data: {...}` 逐行、空行分隔，末尾 `data: [DONE]`）：

```
data: {"id":"chatcmpl-…","object":"chat.completion.chunk","created":…,"model":"deepseek-chat","choices":[{"index":0,"delta":{"role":"assistant"},"finish_reason":null}]}

data: {"id":"chatcmpl-…","object":"chat.completion.chunk","created":…,"model":"deepseek-chat","choices":[{"index":0,"delta":{"content":"618 当天…"},"finish_reason":null}]}

…

data: {"id":"chatcmpl-…","object":"chat.completion.chunk",…,"choices":[{"index":0,"delta":{},"finish_reason":"stop"}],"charts":[…],"sql":"SELECT …","session_id":"…"}

data: [DONE]
```

## 三、接口清单

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/v1/chat/completions` | 对话补全（`stream=true` 走 SSE） |
| GET | `/v1/models` | 模型列表 |

### POST /v1/chat/completions 请求体

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| messages | array | 是 | 至少一条 `role=user`；取最后一条 user 消息作为问题 |
| messages[].content | string | 是 | 问题正文，**≤ 500 字** |
| stream | bool | 否 | 默认 false |
| model | string | 否 | 忽略（服务端固定用 `.env` 的模型） |
| temperature | number | 否 | 忽略（服务端固定 0.2） |

### 响应扩展字段（OpenAI 客户端会忽略，标准字段之外）

| 字段 | 说明 |
| --- | --- |
| charts | 图表规格数组（type: bar/line/pie/table + data），可直接喂给 ECharts 类渲染器 |
| sql | 本次实际执行的只读 SQL（未执行时为 null） |
| session_id | 本次调用生成的会话 id，会落库、可在前端 UI 会话列表回看 |

## 四、错误码

错误响应统一为 OpenAI 风格：`{"error": {"message": "...", "type": "...", "code": "..."}}`

| HTTP | code | 触发条件 |
| --- | --- | --- |
| 401 | `invalid_api_key` | 配置了 `OPENAPI_KEY` 但 Bearer 令牌不匹配 |
| 400 | `invalid_messages` | 没有 `role=user` 的消息 |
| 400 | `empty_question` | 问题为空白 |
| 400 | `question_too_long` | 问题超过 500 字 |
| 500 | `internal_error` | 模型/数据库侧异常（message 含类型名） |

## 五、调用须知

1. **只读安全**：SQL 经三道防线（提示词约束 → 语法守卫黑名单 + 行数/超时限制 → 数据库只读账号），写操作一律拒绝；
2. **口径**：GMV = 已支付订单（状态 1/2/3/5）`payment_amount` 之和，数据周期 2025-01-01 ~ 2026-11-10；
3. **会话落库**：每次调用新建会话（标题=问题前 20 字），调用记录可在前端 UI 里查看、删除；
4. **公网链接**为内网穿透临时隧道，本机关机即断线，长期使用请部署到有公网 IP 的服务器。
