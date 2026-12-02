"""OpenAI 兼容对外接口：POST /v1/chat/completions、GET /v1/models。

外部程序用 base_url + api_key + model 即可接入本系统的自然语言问数能力，
请求/响应格式与 OpenAI Chat Completions 一致；charts / sql / session_id 为扩展字段。
OPENAPI_KEY 未配置 = 开放访问；配置后要求 Authorization: Bearer <key>。
"""
from __future__ import annotations

import json
import logging
import time
import uuid
from typing import Optional

from fastapi import APIRouter, Header
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from app import dao
from app.agent import service
from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter(tags=["OpenAI 兼容接口"])

_SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}


def _err(status: int, message: str, type_: str, code: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"error": {"message": message, "type": type_, "code": code}},
    )


def _check_key(authorization: Optional[str]) -> Optional[JSONResponse]:
    """OPENAPI_KEY 未配置=开放访问；配置了则要求 Bearer 令牌匹配。"""
    expected = (settings.OPENAPI_KEY or "").strip()
    if not expected:
        return None
    token = ""
    if authorization and authorization.startswith("Bearer "):
        token = authorization[7:].strip()
    if token != expected:
        return _err(401, "无效的 api_key", "invalid_request_error", "invalid_api_key")
    return None


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BaseModel):
    model: Optional[str] = None          # 接受但不路由：始终用服务端配置的模型
    messages: list[ChatMessage] = Field(default_factory=list)
    stream: bool = False
    temperature: Optional[float] = None  # 接受但忽略（服务端固定 0.2）


def _extract_question(body: ChatCompletionRequest):
    user_msgs = [m for m in body.messages if (m.role or "").lower() == "user"]
    if not user_msgs:
        return _err(400, "messages 至少需要一条 role=user 的消息", "invalid_request_error", "invalid_messages")
    question = (user_msgs[-1].content or "").strip()
    if not question:
        return _err(400, "问题内容为空", "invalid_request_error", "empty_question")
    if len(question) > 500:
        return _err(400, "问题过长（最多 500 字）", "invalid_request_error", "question_too_long")
    return question


def _est_tokens(text: str) -> int:
    """粗略估算 token 数（中文约 2 字 1 token），仅作参考。"""
    return max(1, len(text) // 2)


def _completion_body(question: str, content: str, charts: list, done: dict, session_id: str) -> dict:
    return {
        "id": f"chatcmpl-{uuid.uuid4().hex}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": settings.LLM_MODEL,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": _est_tokens(question),
            "completion_tokens": _est_tokens(content),
            "total_tokens": _est_tokens(question) + _est_tokens(content),
        },
        # ---- 扩展字段（OpenAI 客户端会忽略） ----
        "charts": charts,
        "sql": done.get("sql"),
        "session_id": session_id,
    }


@router.post("/v1/chat/completions", summary="对话补全（OpenAI 兼容）")
async def chat_completions(
    body: ChatCompletionRequest,
    authorization: Optional[str] = Header(default=None),
):
    denied = _check_key(authorization)
    if denied is not None:
        return denied
    question = _extract_question(body)
    if isinstance(question, JSONResponse):
        return question

    # 每次请求新建会话（落库可在前端 UI 中回看 API 调用记录）
    session = await run_in_threadpool(dao.create_session, 1)
    session_id = session["session_id"]
    await run_in_threadpool(dao.add_message, session_id, "user", question, None)
    await run_in_threadpool(dao.maybe_set_title, session_id, question)

    if body.stream:
        return StreamingResponse(
            _stream(session_id, question),
            media_type="text/event-stream",
            headers=_SSE_HEADERS,
        )

    content, charts, done, err = "", [], {}, None
    try:
        async for ev in service.chat_stream(1, session_id, question):
            et = ev.get("event")
            if et == "token":
                content += ev["data"].get("text", "")
            elif et == "chart":
                charts.extend(ev["data"].get("charts") or [])
            elif et == "done":
                done = ev.get("data") or {}
            elif et == "error":
                err = ev["data"].get("msg", "服务内部错误")
                break
    except Exception as e:  # noqa: BLE001
        logger.exception("OpenAI 兼容接口问答异常 session=%s", session_id)
        err = f"AI 服务暂时不可用（{type(e).__name__}）"
    if err:
        return _err(500, err, "server_error", "internal_error")

    return _completion_body(question, content, charts, done, session_id)


def _chunk(delta: dict, finish: Optional[str] = None, extra: Optional[dict] = None) -> str:
    data = {
        "id": f"chatcmpl-{uuid.uuid4().hex}",
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": settings.LLM_MODEL,
        "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
    }
    if extra:
        data.update(extra)
    # 注意：必须是真实换行转义（文件里是 \n 两个字符），事件块以空行结尾
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


async def _stream(session_id: str, question: str):
    yield _chunk({"role": "assistant"})
    content, charts, done, err = "", [], {}, None
    try:
        async for ev in service.chat_stream(1, session_id, question):
            et = ev.get("event")
            if et == "token":
                text = ev["data"].get("text", "")
                content += text
                yield _chunk({"content": text})
            elif et == "chart":
                charts.extend(ev["data"].get("charts") or [])
            elif et == "done":
                done = ev.get("data") or {}
            elif et == "error":
                err = ev["data"].get("msg", "服务内部错误")
                break
    except Exception as e:  # noqa: BLE001
        logger.exception("OpenAI 兼容接口流式问答异常 session=%s", session_id)
        err = f"AI 服务暂时不可用（{type(e).__name__}）"

    if err:
        payload = {"error": {"message": err, "type": "server_error", "code": "internal_error"}}
        yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
    else:
        yield _chunk(
            {},
            finish="stop",
            extra={"charts": charts, "sql": done.get("sql"), "session_id": session_id},
        )
    yield "data: [DONE]\n\n"


@router.get("/v1/models", summary="模型列表（OpenAI 兼容）")
async def list_models(authorization: Optional[str] = Header(default=None)):
    denied = _check_key(authorization)
    if denied is not None:
        return denied
    return {
        "object": "list",
        "data": [
            {
                "id": settings.LLM_MODEL,
                "object": "model",
                "created": 0,
                "owned_by": "deepseek",
            }
        ],
    }
